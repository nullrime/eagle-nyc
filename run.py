"""Invoke with Blender in background mode. See README.md."""

import bpy, sys, os, time, argparse, hashlib, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from flight import FPS, DURATION, mixdown

GATE_FRAMES = [334, 404, 431, 461, 481, 484]
GATE_PRESETS = {"street": GATE_FRAMES, "city": [35, 190, 265, 334, 461, 540]}


def build_id_sources():
    py = sorted(
        [*ROOT.glob("*.py"), *(ROOT / "vendor").glob("*.py")],
        key=lambda p: p.relative_to(ROOT).as_posix(),
    )
    return [
        *py,
        *sorted((ROOT / "data").glob("*.jpg"), key=lambda p: p.name),
        ROOT / "data" / "lunch.npz",
        *sorted((ROOT / "data").glob("*.gz"), key=lambda p: p.name),
    ]


p = argparse.ArgumentParser()
p.add_argument(
    "mode",
    choices=[
        "check",
        "preview",
        "gate",
        "bench",
        "render",
        "export",
        "scene",
        "verify",
        "animatic",
        "review",
        "rush",
    ],
)
p.add_argument("--quality", choices=["quick", "hd", "4k", "master"], default="hd")
p.add_argument(
    "--device",
    default="auto",
    choices=["auto", "cpu", "metal", "optix", "cuda", "hip", "oneapi"],
)
p.add_argument("--seconds", type=int, choices=[20, DURATION], default=20)
p.add_argument(
    "--hourly",
    type=float,
    default=0,
    help="Optional compute price per hour for a benchmark estimate",
)
p.add_argument("--out", type=Path, default=ROOT / "output")
p.add_argument(
    "--share",
    type=int,
    metavar="SAMPLES",
    help="Render mode: use this many samples per frame and share them with neighbors",
)
p.add_argument(
    "--minutes",
    type=float,
    help="Render mode: like --share, with the sample count chosen to fit this time",
)
p.add_argument("--workers", type=int, default=3, help="Merge processes for sharing")
p.add_argument("--start", type=int, default=1)
p.add_argument("--end", type=int)
p.add_argument("--frames", type=int, nargs="+")
p.add_argument(
    "--preset",
    choices=sorted(GATE_PRESETS),
    default="street",
    help="Frame set for gate mode when --frames is not passed",
)
args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
FRAMES = args.seconds * FPS

if args.end is None:
    args.end = FRAMES
if args.hourly < 0:
    p.error("Hourly price must be nonnegative")


sharing = args.share is not None or args.minutes is not None
if sharing and args.mode != "render":
    p.error("--share and --minutes need render mode")
if args.share is not None and args.minutes is not None:
    p.error("Choose --share or --minutes")
if any(v is not None and v <= 0 for v in (args.workers, args.share, args.minutes)):
    p.error("--share, --minutes and --workers must be positive")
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
    "quick": (1280, 32, 0.043),
    "hd": (1920, 96, 0.021),
    "4k": (3840, 256, 0.009),
    "master": (3840, 768, 0.004),
    "review": (480, 8, 0.061),
    "preview": (960, 16, 0.061),
    "gate": (960, 16, 0.061),
    "animatic": (448, 3, 0.3),
    "rush": (640, 12, 0.1),
    "check": (480, 4, 0.13),
}
preset = (
    args.mode
    if args.mode in ("preview", "gate", "check", "animatic", "review", "rush")
    else args.quality
)
w, samples, thresh = spec[preset]
r.resolution_x = w
r.resolution_y = w * 9 // 16
out = args.out.resolve() / "west57" / f"{args.seconds}s" / preset
if sharing:
    out = out.with_name(f"{preset}-share")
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
    c.max_bounces = 2 if preset == "animatic" else 8
    c.diffuse_bounces = 3
    c.glossy_bounces = 4
    c.transmission_bounces = 4
    # Layered steam cards. Too few and overlapping puffs turn black.
    c.transparent_max_bounces = 32
    if preset == "review":
        c.max_bounces = 3
        c.diffuse_bounces = 2
        c.glossy_bounces = 2
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.sample_clamp_indirect = 7
    r.use_persistent_data = True
    r.use_motion_blur = preset not in ("check", "animatic")
    # Shorten the exposure as the camera tracks from his face to the food.
    # Preserve the longer shutter and smooth movement on the rest of the route.
    if r.use_motion_blur:
        for i, duration in [(435, 0.385), (460, 0.10), (490, 0.10), (518, 0.385)]:
            r.motion_blur_shutter = duration
            r.keyframe_insert("motion_blur_shutter", frame=i)
        if sc.animation_data and sc.animation_data.action:
            for fc in sc.animation_data.action.fcurves:
                if fc.data_path == "render.motion_blur_shutter":
                    for kp in fc.keyframe_points:
                        kp.interpolation = "BEZIER"
                        kp.handle_left_type = "AUTO_CLAMPED"
                        kp.handle_right_type = "AUTO_CLAMPED"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = (
        "8"
        if preset in ("check", "preview", "gate", "animatic", "review", "rush")
        else "16"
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
    sc.frame_end = FRAMES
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
if preset == "review":
    from timing import review_frames

    playback = review_frames(args.seconds)
    shots = list(dict.fromkeys(playback))
else:
    shots = playback = range(1, FRAMES + 1, step)


def export():
    r.use_motion_blur = False
    r.fps = FPS // step
    sc.frame_end = len(playback)
    missing = [i for i in shots if not valid(frame(i))]
    if missing:
        raise RuntimeError(
            f"{len(missing)} frames missing or incomplete, starting with {missing[0]}"
        )
    wav = out / "wind.wav"
    mixdown(wav, args.seconds)
    seq = sc.sequence_editor_create()
    strips = seq.strips if hasattr(seq, "strips") else seq.sequences
    clip = strips.new_image("Flight", str(frame(1)), 1, 1)
    for i in playback[1:]:
        clip.elements.append(frame(i).name)
    clip.frame_final_duration = len(playback)
    strips.new_sound("Wind", str(wav), 2, 1)
    credit = strips.new_effect(
        name="Map attribution",
        type="TEXT",
        channel=3,
        frame_start=len(playback) - 4 * r.fps + 1,
        frame_end=len(playback) + 1,
    )
    credit.text = (
        "© OpenStreetMap contributors · openstreetmap.org/copyright · NYC Open Data\n"
        "Adapted scan by De Artis Digitale · CC BY 4.0 · github.com/nullrime/eagle-nyc"
    )
    credit.font_size = max(10, int(w * 0.0135))
    credit.location = (0.5, max(0.055, 17 / r.resolution_y))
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


def gate_contact(ids, name="gate-contact.jpg"):
    ids = list(ids)
    if len(ids) != 6:
        log(f"Skipping {name} ({len(ids)} frames, need 6)")
        return
    if shutil.which("ffmpeg") is None:
        log(f"ffmpeg not on PATH; skipping {name}")
        return
    paths = [frame(i) for i in ids]
    if not all(valid(p) for p in paths):
        log(f"Not all gate frames ready; skipping {name}")
        return
    dest = out / name
    labels = [
        f"[{n}]drawtext=text='{i}':x=24:y=h-th-24:fontsize=42:"
        f"fontcolor=white:borderw=3:bordercolor=black[v{n}]"
        for n, i in enumerate(ids)
    ]
    filt = (
        ";".join(labels)
        + ";[v0][v1][v2]hstack=inputs=3[top];"
        + "[v3][v4][v5]hstack=inputs=3[bot];"
        + "[top][bot]vstack"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        *[a for p in paths for a in ("-i", str(p))],
        "-filter_complex",
        filt,
        "-frames:v",
        "1",
        "-q:v",
        "2",
        str(dest),
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True)
    except (OSError, subprocess.CalledProcessError) as err:
        log(f"Could not build {name}:", err)
        return
    log("Ready", dest)


def main():
    if args.mode in ("verify", "animatic", "review", "rush", "bench", "render", "gate"):
        from verify import check

        check()
    if args.mode == "verify":
        from check_pickup import check as verify_pickup

        verify_pickup()
        return
    ver = hashlib.sha256(
        b"".join(path.read_bytes() for path in build_id_sources())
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
    if args.mode in ("animatic", "review", "rush", "render") and all(
        valid(frame(i)) for i in shots
    ):
        return export()
    init()
    if args.mode == "scene":
        r.filepath = str(out / "manual_")
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "eagle-nyc.blend"))
        return
    long = args.seconds == DURATION
    extra = [1141, 1961, 2171, 2381, 2696] if long else []
    ids = args.frames or {
        "animatic": shots,
        "review": shots,
        "check": [
            1,
            26,
            118,
            298,
            392,
            426,
            448,
            461,
            469,
            478,
            481,
            486,
            499,
            538,
            600,
        ]
        + extra,
        "preview": [1, 26, 141, 336, 392, 438, 453, 463, 477, 481, 490, 540, 600]
        + extra,
        "gate": GATE_PRESETS[args.preset],
        "bench": [26, 156, 334, 432, 481, 556] + extra,
    }.get(args.mode, range(args.start, args.end + 1))
    if args.mode == "bench":
        sc.frame_set(1)
        log("Warming up Cycles")
        r.resolution_percentage = 10
        sc.cycles.samples = 1
        bpy.ops.render.render()
        r.resolution_percentage = 100
        sc.cycles.samples = samples
    if sharing:
        import share

        share.render(
            sc,
            ids,
            FRAMES,
            out,
            frame,
            valid,
            args.share,
            args.minutes,
            args.workers,
            log,
        )
        ids = []
    durations = []
    for i in ids:
        path = frame(i)
        if valid(path) and args.mode != "bench":
            continue
        if shutil.disk_usage(out).free < 1024**3:
            raise RuntimeError("Less than 1 GiB free. Free space and resume.")
        sc.frame_set(i)
        if preset == "animatic":
            sc.cycles.samples = 12 if 436 <= i <= 496 else samples
            sc.cycles.adaptive_min_samples = sc.cycles.samples
        if preset == "review":
            sc.cycles.samples = 8 if 453 <= i <= 490 else 4
            sc.cycles.adaptive_min_samples = sc.cycles.samples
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
        # Seconds covered by each representative frame, plus optional extension.
        weights = (
            ([3, 5, 5, 2, 2, 3] + ([30, 17, 8, 8, 7] if long else []))
            if not args.frames
            else [1] * len(ids)
        )
        mean = lambda a: sum(v * k for v, k in zip(a, weights)) / sum(weights)
        hrs = mean(durations) * FRAMES / 3600
        gb = mean([frame(i).stat().st_size for i in ids]) * FRAMES / 1e9
        result = f"Estimated full run {hrs:.1f} hours, {gb:.1f} GB for PNGs. Measured frame times in seconds: {durations}"
        result += f"\n{FRAMES} frames at {mean(durations):.2f}s per frame weighted. Excludes startup and encoding.\n"
        if args.hourly:
            result += f"Estimated compute charge at {args.hourly}/h: {args.hourly * hrs:.2f} before storage, setup and taxes.\n"
        (out / "benchmark.txt").write_text(result)
        log(result)
    if args.mode == "gate":
        contact = (
            "gate-city-contact.jpg"
            if args.preset == "city" and not args.frames
            else "gate-contact.jpg"
        )
        gate_contact(ids, name=contact)
    if args.mode in ("animatic", "review", "rush", "render") and all(
        valid(frame(i)) for i in shots
    ):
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
