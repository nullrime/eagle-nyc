"""Render each frame with few samples, then share samples between neighboring frames.

Cycles spends almost the whole frame on path samples and discards them when the frame ends.
The camera path and every object transform are known, so a pixel in frame 334 can be followed
exactly into frames 330-338. Their noisy samples are averaged before denoising. Surfaces that
bend, were hidden or changed color keep only the samples that still agree.

run.py renders the passes. Separate Blender processes run this file to merge, denoise and grade.
"""

import json, os, subprocess, sys, time
from functools import cached_property
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
DEPS = ROOT / ".deps"
RADIUS = 4
SIGMA = 0.2  # Tolerated change in log color before a neighbor is rejected.
REACH = 1 / 64  # Motion, in image widths, that cuts a neighbor's weight to a third.
# Braking, the grab and the climb move too fast to share much, so they render more samples.
CLOSE, BOOST = range(432, 531), 2.5
CV = "opencv-python-headless==4.10.0.84"


def need_cv2(install=False):
    sys.path.append(str(DEPS))
    try:
        import cv2
    except ImportError:
        if not install:
            raise
        print(f"EAGLE | First run: installing {CV} into {DEPS}", flush=True)
        name = f"python{sys.version_info.major}.{sys.version_info.minor}"
        near = [Path(sys.prefix) / "bin" / name, Path(sys.executable)]
        python = next((p for p in near if p.is_file() and "python" in p.name), None)
        if python is None:
            raise RuntimeError(f"Blender's Python not found. Install {CV} into {DEPS}")
        subprocess.run([python, "-m", "ensurepip"], capture_output=True)
        subprocess.run(
            [python, "-m", "pip", "install", "--no-deps", "--target", DEPS, CV],
            check=True,
        )
        import importlib

        importlib.invalidate_caches()
        import cv2
    return cv2


# Passes on disk


def read_exr(path):
    """Memory-map an uncompressed scanline EXR. Returns {channel: H x W float array}."""
    raw = np.memmap(path, np.uint8, "r")
    head = raw[: 1 << 16].tobytes()
    if head[:4] != b"\x76\x2f\x31\x01":
        raise ValueError(f"Not an EXR: {path}")
    at, attrs = 8, {}
    while head[at] != 0:
        end = head.index(b"\0", at)
        name = head[at:end].decode()
        kind = head.index(b"\0", end + 1)
        size = int.from_bytes(head[kind + 1 : kind + 5], "little")
        attrs[name] = head[kind + 5 : kind + 5 + size]
        at = kind + 5 + size
    at += 1
    if attrs["compression"][0] != 0:
        raise ValueError("Expected an uncompressed EXR")
    x0, y0, x1, y1 = np.frombuffer(attrs["dataWindow"], "<i4")
    w, h = int(x1 - x0 + 1), int(y1 - y0 + 1)
    fields, c, p = [("y", "<i4"), ("size", "<i4")], attrs["channels"], 0
    while c[p] != 0:
        end = c.index(b"\0", p)
        fields.append(
            (c[p:end].decode(), {0: "<u4", 1: "<f2", 2: "<f4"}[c[end + 1]], (w,))
        )
        p = end + 17
    row = np.dtype(fields)
    first = int.from_bytes(raw[at : at + 8].tobytes(), "little")
    if len(raw) < first + h * row.itemsize:
        raise ValueError(f"Truncated EXR: {path}")
    rows = np.frombuffer(raw, row, h, first)
    return {name: rows[name] for name in row.names[2:]}


class Frame:
    """Decoded passes of one frame."""

    def __init__(self, work, i):
        self.ch = {
            k.split(".", 1)[1]: v
            for k, v in read_exr(work / f"pass_{i:04d}.exr").items()
        }
        with np.load(work / f"pass_{i:04d}.npz") as f:
            self.vp, self.obj = f["vp"], f["obj"]
            self.soft, self.shape = f["soft"], f["shape"]
            self.samples = int(f["samples"])

    def get(self, name, order="RGB"):
        return np.stack([self.ch[f"{name}.{c}"] for c in order], -1).astype(np.float32)

    def forget(self):
        for name in ("color", "clean", "position", "ids", "mist"):
            self.__dict__.pop(name, None)

    color = cached_property(lambda s: s.get("Noisy Image"))
    clean = cached_property(lambda s: s.get("Combined"))
    albedo = cached_property(lambda s: s.get("Denoising Albedo"))
    normal = cached_property(lambda s: s.get("Denoising Normal", "XYZ"))
    position = cached_property(lambda s: s.get("Position", "XYZ"))
    ids = cached_property(lambda s: np.rint(s.ch["IndexOB.X"]).astype(np.int32))
    mist = cached_property(lambda s: np.array(s.ch["Mist.Z"], np.float32))


def budget(base, i):
    return round(base * (BOOST if i in CLOSE else 1))


def passes(sc):
    """Set up the low-sample pass render."""
    r, c, vl = sc.render, sc.cycles, sc.view_layers[0]
    c.use_adaptive_sampling = False
    c.sampling_pattern = "BLUE_NOISE"
    if not c.use_denoising:
        raise RuntimeError("Sharing needs a Blender build with Open Image Denoise.")
    vl.cycles.denoising_store_passes = True
    vl.use_pass_position = vl.use_pass_object_index = vl.use_pass_mist = True
    r.use_compositing = False
    r.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    r.image_settings.color_depth = "32"
    r.image_settings.exr_codec = "NONE"
    objects = [o for o in sc.objects if o.type in ("MESH", "FONT")]
    for i, o in enumerate(objects, 1):
        o.pass_index = i
    return objects


def shapes(objects, dg):
    """Sampled vertices of every mesh that can bend, to tell when it really does."""
    soft, shape = [], []
    for i, o in enumerate(objects, 1):
        if o.type == "MESH" and (o.data.shape_keys or o.modifiers):
            verts = o.evaluated_get(dg).data.vertices
            if not len(verts):
                continue  # Geometry Nodes scatter, which never moves.
            co = np.empty(3 * len(verts), np.float32)
            verts.foreach_get("co", co)
            soft.append(i)
            pick = np.linspace(0, len(verts) - 1, 256).astype(int)
            shape.append(co.reshape(-1, 3)[pick])
    return np.array(soft, int), np.array(shape, np.float32).reshape(-1, 256, 3)


def save_pass(sc, objects, work, i, samples):
    import bpy

    r = sc.render
    sc.frame_set(i)
    sc.cycles.samples = samples
    sc.cycles.seed = i * 7919  # Neighbors must not repeat the same noise.
    tmp = work / f"pass_{i:04d}.partial.exr"
    r.filepath = str(tmp)
    bpy.ops.render.render(write_still=True)
    cam = sc.camera
    dg = bpy.context.evaluated_depsgraph_get()
    P = np.array(cam.calc_matrix_camera(dg, x=r.resolution_x, y=r.resolution_y))
    V = np.array(cam.matrix_world.inverted())
    obj = np.array([np.eye(4)] + [np.array(o.matrix_world) for o in objects])
    soft, shape = shapes(objects, dg)
    np.savez(
        work / f"pass_{i:04d}.npz",
        vp=P @ V,
        obj=obj,
        soft=soft,
        shape=shape,
        samples=samples,
    )
    os.replace(tmp, work / f"pass_{i:04d}.exr")


# Merge


def project(X, vp, w, h):
    q = X @ vp[:3, :3].T + vp[:3, 3]
    z = X @ vp[3, :3] + vp[3, 3]
    s = np.where(np.abs(z) < 1e-6, 1e-6, z)
    return (q[..., 0] / s * 0.5 + 0.5) * w - 0.5, (0.5 - q[..., 1] / s * 0.5) * h - 0.5, z


def follow(f, o, rel, moved, X0, ids, fixed, normal, top):
    """Where a strip of frame f lands in frame o, and whether the same surface is there."""
    h, w = o.ids.shape
    n = len(ids)
    moving = moved[ids] & ~fixed
    X = X0
    if moving.any():
        X = X0.copy()
        R = rel[ids[moving]]
        X[moving] = np.einsum("nij,nj->ni", R[:, :3, :3], X0[moving]) + R[:, :3, 3]
    u0, v0, _ = project(X0, f.vp, w, h)
    u, v, z = project(X, o.vp, w, h)
    yy, xx = np.mgrid[top : top + n, :w]
    # The position pass is jittered inside the pixel. Its offset cancels here.
    mx = np.clip(xx + u - u0, -9, w + 9).astype(np.float32)
    my = np.clip(yy + v - v0, -9, h + 9).astype(np.float32)
    ok = (z > 0) & (mx >= 0) & (mx <= w - 1) & (my >= 0) & (my <= h - 1) & ~fixed
    todo = np.flatnonzero(ok)
    cx, cy = np.rint(mx.ravel()[todo]).astype(int), np.rint(my.ravel()[todo]).astype(int)
    X, z, normal, ids = X.reshape(-1, 3), z.ravel(), normal.reshape(-1, 3), ids.ravel()
    seen = np.zeros(n * w, bool)
    # Almost every pixel passes on the first look. Only the misses try their neighbors.
    for dx, dy in [(0, 0)] + [
        (a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)
    ]:
        px, py = np.clip(cx + dx, 0, w - 1), np.clip(cy + dy, 0, h - 1)
        gap = o.position[py, px] - X[todo]
        hit = (o.ids[py, px] == ids[todo]) & (
            np.abs(np.einsum("ij,ij->i", gap, normal[todo])) < 0.02 * np.abs(z[todo])
        )
        seen[todo[hit]] = True
        todo, cx, cy = todo[~hit], cx[~hit], cy[~hit]
    pace = np.hypot(u - u0, v - v0) / f.width
    return mx, my, seen.reshape(n, w), pace


def tone(c):
    return np.log1p(8 * np.maximum(c, 0))


def merge(frames, i, strip=48):
    """Average the noisy color of frame i with every neighbor that sees the same surface."""
    import cv2

    f = frames[i]
    h, w = f.ids.shape
    f.width = w
    undo = np.linalg.inv(f.obj)
    own = tone(f.clean)
    normal = cv2.blur(f.normal, (3, 3))
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-6)
    sky = (f.ids == 0) & (np.abs(f.position).sum(-1) < 1e-6)
    C, mist, W = f.color.copy(), f.mist.copy(), np.ones((h, w), np.float32)
    mx, my = np.empty((2, h, w), np.float32)
    seen, change = np.empty((h, w), bool), np.empty((h, w), np.float32)
    pace = np.empty((h, w), np.float32)
    for k, o in frames.items():
        if k == i:
            continue
        rel = o.obj @ undo
        moved = np.abs(rel - np.eye(4)).max((1, 2)) > 1e-7
        # Bending meshes and the sky have no rigid motion to follow.
        bends = np.zeros(len(rel), bool)
        bends[f.soft] = np.abs(o.shape - f.shape).max((1, 2)) > 1e-4
        fixed = sky | bends[f.ids]
        for a in range(0, h, strip):
            s = slice(a, min(h, a + strip))
            mx[s], my[s], seen[s], pace[s] = follow(
                f, o, rel, moved, f.position[s], f.ids[s], fixed[s], normal[s], a
            )
            there = cv2.remap(
                o.clean, mx[s], my[s], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
            )
            change[s] = np.abs(tone(there) - own[s]).mean(-1)
        soft = cv2.blur(change, (3, 3))
        for a in range(0, h, strip):
            s = slice(a, min(h, a + strip))
            # Fast motion brings a different blur and size, so it counts for less.
            wt = seen[s] * np.exp(-((soft[s] / SIGMA) ** 2) - (pace[s] / REACH) ** 2)
            wt *= o.samples / f.samples
            at = lambda im: cv2.remap(
                im, mx[s], my[s], cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE
            )
            W[s] += wt
            C[s] += wt[..., None] * at(o.color)
            mist[s] += wt * at(o.mist)
        o.forget()
    return np.maximum(C / W[..., None], 0), np.clip(mist / W, 0, 1), W


# Worker: merge, denoise and grade


def grader(sc, spec):
    """The scene's own compositor and view transform, fed by images."""
    import bpy

    for k, v in spec["view"].items():
        setattr(sc.view_settings, k, v)
    r, s = sc.render, r_settings(sc)
    r.resolution_x, r.resolution_y = spec["size"]
    r.resolution_percentage = 100
    s.file_format, s.color_mode = "PNG", "RGB"
    s.color_depth, s.compression = spec["depth"], spec["compression"]
    images = {}
    for name in ("color", "albedo", "normal", "mist"):
        im = bpy.data.images.new(name, *spec["size"], alpha=False, float_buffer=True)
        im.colorspace_settings.name = "Non-Color"
        images[name] = im
    from world import grade

    grade(sc, images)
    return images


def r_settings(sc):
    return sc.render.image_settings


def worker(work, index, count):
    import bpy

    work = Path(work)
    need_cv2()
    import cv2

    spec = json.loads((work / "spec.json").read_text())
    cv2.setNumThreads(max(1, (os.cpu_count() or 4) // (count + 1)))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    images = grader(sc, spec)
    w, h = spec["size"]
    parent = os.getppid()
    for i in spec["frames"][index::count]:
        near = [k for k in range(i - RADIUS, i + RADIUS + 1) if 1 <= k <= spec["last"]]
        while not all((work / f"pass_{k:04d}.exr").exists() for k in near):
            if os.getppid() != parent:
                return  # The renderer stopped.
            time.sleep(0.2)
        start = time.monotonic()
        frames = {k: Frame(work, k) for k in near}
        color, mist, W = merge(frames, i)
        data = dict(color=color, albedo=frames[i].albedo, normal=frames[i].normal)
        data["mist"] = np.repeat(mist[..., None], 3, -1)
        for name, a in data.items():
            rgba = np.ones((h, w, 4), np.float32)
            rgba[..., :3] = a[::-1]
            images[name].pixels.foreach_set(rgba.ravel())
            images[name].update()
        final = Path(spec["out"]) / f"eagle_{i:04d}.png"
        tmp = final.with_suffix(".partial.png")
        sc.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        os.replace(tmp, final)
        print(
            f"EAGLE | {i} merged {time.monotonic() - start:.2f}s, "
            f"{W.mean() * frames[i].samples:.0f} samples per pixel after sharing",
            flush=True,
        )


# Renderer side


def spawn(work, count):
    import bpy

    call = [str(ROOT / "share.py"), "--", str(work)]
    exe = bpy.app.binary_path
    if exe:
        head = [exe, "--background", "--factory-startup", "--python-exit-code", "1"]
        head.append("--python")
    else:
        head = [sys.executable]  # Blender as a Python module.
    return [
        subprocess.Popen([*head, *call, str(n), str(count)], stdin=subprocess.DEVNULL)
        for n in range(count)
    ]


def choose(sc, objects, work, todo, minutes, log):
    """Time this machine, then return the most samples that fit the budget."""
    probes = {}
    for close in (False, True):
        group = [k for k in todo if (k in CLOSE) == close]
        if not group:
            continue
        spot = group[len(group) // 2]
        save_pass(sc, objects, work, spot, 1)  # Load the scene before timing.
        took = []
        for n in (4, 16):
            start = time.monotonic()
            save_pass(sc, objects, work, spot, n)
            took.append(time.monotonic() - start)
        each = max((took[1] - took[0]) / 12, 1e-4)
        fixed = max(took[0] - 4 * each, 0)
        log(f"Frame {spot}: {fixed:.2f}s fixed + {each:.3f}s per sample")
        probes[close] = fixed, each, len(group)
    for p in work.glob("pass_*.*"):
        p.unlink()
    # Leave a tenth for heat, slower frames and the MP4.
    spare = minutes * 60 * 0.9 - sum(f * n for f, _, n in probes.values())
    rate = sum(e * n * (BOOST if close else 1) for close, (_, e, n) in probes.items())
    fit = int(spare / rate)
    log(f"{minutes:g} minutes allow {fit} samples per frame")
    if fit < 12:
        log("Below 12 samples, expect softer detail than HD. Allow more minutes.")
    return min(64, max(4, fit))


def render(sc, ids, last, out, frame, valid, samples, minutes, workers, log):
    """Render the passes for every missing frame."""
    need_cv2(install=True)
    work = Path(out) / "passes"
    work.mkdir(exist_ok=True)
    for stale in work.glob("pass_*.*"):
        stale.unlink()
    ids = [i for i in ids if not valid(frame(i))]
    if not ids:
        return
    s, view = r_settings(sc), sc.view_settings
    spec = dict(
        frames=ids,
        last=last,
        out=str(out),
        size=[sc.render.resolution_x, sc.render.resolution_y],
        depth=s.color_depth,
        compression=s.compression,
        view={k: getattr(view, k) for k in ("view_transform", "look", "exposure")},
    )
    (work / "spec.json").write_text(json.dumps(spec))
    objects = passes(sc)
    window = lambda i: range(max(1, i - RADIUS), min(last, i + RADIUS) + 1)
    todo = sorted({k for i in ids for k in window(i)})
    # A resumed render keeps its sample count so the shot stays consistent.
    chosen = Path(out) / "samples.txt"
    if chosen.exists():
        samples = int(chosen.read_text())
    elif samples is None:
        samples = choose(sc, objects, work, todo, minutes, log)
    chosen.write_text(str(samples))
    log(
        f"{len(ids)} frames left. {samples} samples each, "
        f"{budget(samples, CLOSE[0])} in frames {CLOSE[0]}-{CLOSE[-1]}"
    )
    team = spawn(work, workers)
    began = time.monotonic()

    def check():
        if any(p.poll() not in (None, 0) for p in team):
            raise RuntimeError("A merge worker failed. See the message above.")

    def tidy():
        """Drop passes that no unfinished frame needs."""
        left = {k for i in ids if not valid(frame(i)) for k in window(i)}
        for p in work.glob("pass_*.*"):
            if "partial" not in p.name and int(p.name[5:9]) not in left:
                p.unlink(missing_ok=True)
        return left

    try:
        for n, k in enumerate(todo, 1):
            while True:
                check()
                left = tidy()
                stored = len(list(work.glob("pass_*.exr")))
                if stored < 2 * RADIUS + 1 + 4 * workers:
                    break
                time.sleep(0.2)
            if k not in left or (work / f"pass_{k:04d}.exr").exists():
                continue
            start = time.monotonic()
            save_pass(sc, objects, work, k, budget(samples, k))
            load = lambda ks: sum(budget(samples, j) for j in ks)
            left = (time.monotonic() - began) * load(todo[n:]) / load(todo[:n])
            log(
                f"{k}/{last} rendered {time.monotonic() - start:.2f}s, "
                f"about {left / 60:.0f} min left"
            )
        while any(p.poll() is None for p in team):
            check()
            time.sleep(0.2)
        check()
    finally:
        for p in team:
            if p.poll() is None:
                p.terminate()
    tidy()
    log(f"Finished in {(time.monotonic() - began) / 60:.1f} min")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    where, index, count = sys.argv[sys.argv.index("--") + 1 :]
    worker(where, int(index), int(count))
