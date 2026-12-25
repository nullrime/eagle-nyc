"""Invoke with Blender in background mode. See README.md."""

import bpy, sys, os, time, argparse, json, hashlib, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from flight import FPS, FRAMES, mixdown

p = argparse.ArgumentParser()
p.add_argument(
    "mode",
    choices=[
        "check",
        "preview",
        "bench",
        "render",
        "export",
        "scene",
        "verify",
        "animatic",
    ],
)
p.add_argument("--quality", choices=["hd", "4k", "master"], default="4k")
p.add_argument(
    "--device",
    default="auto",
    choices=["auto", "cpu", "metal", "optix", "cuda", "hip", "oneapi"],
)
p.add_argument("--out", type=Path, default=ROOT / "output")
p.add_argument("--start", type=int, default=1)
p.add_argument("--end", type=int, default=FRAMES)
p.add_argument("--frames", type=int, nargs="+")
args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
if not 1 <= args.start <= args.end <= FRAMES:
    p.error("Invalid range")
if args.frames and not all(1 <= n <= FRAMES for n in args.frames):
    p.error("Bad frame number")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
r = sc.render
r.fps = FPS
r.fps_base = 1
r.resolution_percentage = 100
sc.frame_start = 1
sc.frame_end = FRAMES
spec = {
    "hd": (1920, 96, 0.021),
    "4k": (3840, 256, 0.009),
    "master": (3840, 768, 0.004),
    "preview": (960, 16, 0.061),
    "animatic": (448, 2, 0.3),
    "check": (480, 4, 0.13),
}
preset = args.mode if args.mode in ("preview", "check", "animatic") else args.quality
w, samples, thresh = spec[preset]
r.resolution_x = w
r.resolution_y = w * 9 // 16
out = args.out.resolve() / preset
out.mkdir(parents=True, exist_ok=True)


def log(*a):
    print("EAGLE |", *a, flush=True)


def frame(i):
    return out / f"eagle_{i:04d}.png"


def gpu():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if args.device != "cpu":
        for backend in (
            ["METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"]
            if args.device == "auto"
            else [args.device.upper()]
        ):
            try:
                prefs.compute_device_type = backend
                prefs.get_devices()
                names = [d.name for d in prefs.devices if d.type == backend]
                if not names:
                    continue
                for d in prefs.devices:
                    d.use = d.type == backend
                sc.cycles.device = "GPU"
                log(backend, names)
                return
            except (TypeError, RuntimeError, ValueError):
                continue
        if args.device != "auto":
            raise RuntimeError(
                "Requested GPU unavailable. Choose --device auto or cpu."
            )
    sc.cycles.device = "CPU"
    log("CPU")


def init():
    r.engine = "CYCLES"
    gpu()
    c = sc.cycles
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = thresh
    c.adaptive_min_samples = min(samples, 16 if preset != "master" else 32)
    try:
        c.use_denoising = True
        c.denoiser = "OPENIMAGEDENOISE"
        c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except TypeError:
        c.use_denoising = False
        log("No OIDN on this Blender build. Use official Blender for denoising.")
    c.max_bounces = 1 if preset == "animatic" else 8
    c.diffuse_bounces = 3
    c.glossy_bounces = 4
    c.transmission_bounces = 4
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.sample_clamp_indirect = 7
    r.use_persistent_data = True
    r.use_motion_blur = preset not in ("check", "animatic")
    r.motion_blur_shutter = 0.385
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = (
        "8" if preset in ("check", "preview", "animatic") else "16"
    )
    r.image_settings.compression = 18
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = -0.25
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    import world

    world.build(sc)
    sc.frame_set(1)


def valid(path):
    if not path.is_file() or path.stat().st_size < 256:
        return False
    with path.open("rb") as f:
        header = f.read(24)
        f.seek(-12, 2)
        return (
            header[:8] == b"\x89PNG\r\n\x1a\n"
            and int.from_bytes(header[16:20], "big") == w
            and int.from_bytes(header[20:24], "big") == w * 9 // 16
            and f.read() == b"\0\0\0\0IEND\xaeB\x60\x82"
        )


step = 5 if preset == "animatic" else 1
shots = range(1, FRAMES + 1, step)


def export():
    r.fps = FPS // step
    sc.frame_end = len(shots)
    missing = [i for i in shots if not valid(frame(i))]
    if missing:
        raise RuntimeError(
            f"{len(missing)} frames missing or incomplete, starting with {missing[0]}"
        )
    wav = out / "wind.wav"
    mixdown(wav)
    seq = sc.sequence_editor_create()
    strips = seq.strips if hasattr(seq, "strips") else seq.sequences
    clip = strips.new_image("Flight", str(frame(1)), 1, 1)
    for i in shots[1:]:
        clip.elements.append(frame(i).name)
    clip.frame_final_duration = len(shots)
    strips.new_sound("Wind", str(wav), 2, 1)
    credit = strips.new_effect(
        name="Map attribution",
        type="TEXT",
        channel=3,
        frame_start=len(shots) - 4 * r.fps + 1,
        frame_end=len(shots) + 1,
    )
    credit.text = "Map data © OpenStreetMap contributors  ·  openstreetmap.org/copyright  ·  NYC Open Data"
    credit.font_size = int(w * 0.0135)
    credit.location = (0.5, 0.045)
    credit.use_shadow = True
    credit.color = (1, 1, 1, 0.95)
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0
    r.use_sequencer = True
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = "PERC_LOSSLESS"
    r.ffmpeg.audio_codec = "AAC"
    r.ffmpeg.audio_bitrate = 256
    r.ffmpeg.audio_mixrate = 48000
    r.filepath = str(out / "eagle-nyc.partial.mp4")
    r.use_file_extension = False
    bpy.ops.render.render(animation=True)
    os.replace(r.filepath, out / "eagle-nyc.mp4")
    log("Ready", out / "eagle-nyc.mp4")


def main():
    if args.mode in ("verify", "animatic", "bench", "render"):
        from verify import check

        check()
    if args.mode == "verify":
        return
    ver = hashlib.sha256(
        b"".join(
            (ROOT / i).read_bytes()
            for i in [
                "world.py",
                "flight.py",
                "vendor/bl.py",
                "run.py",
                "blocks.py",
                *sorted((ROOT / "data").glob("*.gz")),
            ]
        )
        + str(bpy.app.version[:2]).encode()
    ).hexdigest()
    marker = out / "build-id"
    if marker.exists() and marker.read_text() != ver:
        raise RuntimeError(
            "Different code or Blender version. Select a new --out directory."
        )
    if not marker.exists():
        marker.write_text(ver)
    if args.mode == "export":
        return export()
    if args.mode in ("animatic", "render") and all(valid(frame(i)) for i in shots):
        return export()
    init()
    if args.mode == "scene":
        r.filepath = str(out / "manual_")
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "eagle-nyc.blend"))
        return
    ids = args.frames or {
        "animatic": shots,
        "check": [1, 170, 363, 545, 880],
        "preview": [1, 90, 171, 265, 366, 534, 654, 807, 900],
        "bench": [164, 331, 548, 855],
    }.get(args.mode, range(args.start, args.end + 1))
    durations = []
    for i in ids:
        path = frame(i)
        if valid(path) and args.mode != "bench":
            continue
        if shutil.disk_usage(out).free < 1024**3:
            raise RuntimeError("Less than 1 GiB free. Free space and resume.")
        sc.frame_set(i)
        tmp = path.with_suffix(".partial.png")
        r.filepath = str(tmp)
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        if not valid(tmp):
            raise RuntimeError("No valid frame " + str(i))
        os.replace(tmp, path)
        durations.append(time.monotonic() - start)
        log(f"{i}/{FRAMES}   {durations[-1]:.2f}s  {path.name}")
    if args.mode == "bench" and durations:
        hrs = sum(durations) / len(durations) * FRAMES / 3600
        gb = sum(frame(i).stat().st_size for i in ids) / len(ids) * FRAMES / 1e9
        result = f"Estimated full run {hrs:.1f} hours, {gb:.1f} GB for PNGs. Measured frame times in seconds: {durations}"
        (out / "benchmark.txt").write_text(result)
        log(result)
    if args.mode in ("animatic", "render") and all(valid(frame(i)) for i in shots):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        # Reacquire scene and render pointers after clearing heavyweight geometry.
        reset_export()


def reset_export():
    global sc, r
    sc = bpy.context.scene
    r = sc.render
    r.resolution_x = w
    r.resolution_y = w * 9 // 16
    r.resolution_percentage = 100
    r.fps = FPS
    r.fps_base = 1
    sc.frame_start = 1
    sc.frame_end = FRAMES
    export()


main()
