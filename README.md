# Eagle NYC

A 20-second eagle’s-eye shot made in Blender Cycles. Start just inside Central Park, descend along Seventh Avenue, cross West 57th Street beside Carnegie Hall and snatch a hot dog from a passerby. The eagle climbs away above the traffic in a single continuous shot.

[Watch the 20-second motion test with audio](https://raw.githubusercontent.com/nullrime/eagle-nyc/main/preview.mp4) · [Download MP4](https://github.com/nullrime/eagle-nyc/raw/refs/heads/main/preview.mp4)

[Watch the grab at 30 fps](https://raw.githubusercontent.com/nullrime/eagle-nyc/main/snatch.mp4) · [Watch the GIF](braking.gif) · [Compare the old and new renders](comparison.jpg)

This 480 × 270 preview uses 215 distinct Cycles frames. Frames 406–505 play at 30 distinct frames per second. The lead-in and recovery use 15, with 6 over the rest of the route. Playback is always 30 fps. The slow-motion effect at the catch is part of the animation. Both moving traffic and the bird follow that timing.

[![Six test frames, from the helicopter to the pickup on Seventh Avenue](preview.jpg)](https://raw.githubusercontent.com/nullrime/eagle-nyc/main/preview.mp4)

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) and [NYC Open Data](https://data.cityofnewyork.us/d/5zhs-2jue). The footprint and elevation data anchor the buildings. The facades, signs, people, helicopter, wet pavement and weather are modeled interpretations. See [data and limitations](DATA.md).

## From the same camera

[Compare the two versions side by side](comparison.jpg). The earlier render is on the left. The right uses the same frames, camera, sample count and resolution. Look at the feather edges and doorway at frame 431, the man looking down at 461 and his eyes above the empty tray at 484.

[![The eagle reaching for the food at frame 481](catch.jpg)](catch.jpg)

The outer feathers have split edges, shafts and individual patterns that flex with the wing. Tapered strands now break up the outline of the ankle. At the curb, the doors, arches, theater posters, damp sidewalk and checkered deli paper replace flat surfaces. The posters and doorway details are fictional.

## Braking over West 57th Street

[Watch at real speed, 3.4 s](https://raw.githubusercontent.com/nullrime/eagle-nyc/main/realtime.mp4) · [Watch with the slow-motion ramp, 5 s](https://raw.githubusercontent.com/nullrime/eagle-nyc/main/slow-motion.mp4)

[![Wings flare and lift clear before the talons reach the food](braking.gif)](https://raw.githubusercontent.com/nullrime/eagle-nyc/main/realtime.mp4)

Both silent clips use the same Blender take. The real-time version selects the closest frame by elapsed flight time at 15 fps. The five-second edit keeps 100 consecutive frames at 30 fps through the grab and 15 sampled frames per second around it. Watch the painted lane lines pass the taxi as the bird slows.

At frame 404 the eagle is passing the yellow cab. By frame 431 both wings are out in front of the camera. The two 960 × 540 frames below show the flare before the playback speed changes.

[![Overtaking the cab and braking toward the curb](braking.jpg)](braking.jpg)

## Just before the first bite

The man watches his food as he lifts it toward his mouth. When he finally sees the eagle, the talons are already closing. The eagle flies off with the hot dog. The empty tray stays in his hand.

[![The snatch on Seventh Avenue](pickup.gif)](theft.jpg)

[Three moments from the motion test](theft.jpg) · [Earlier HD tests and shutter comparison](hd/README.md)

### Through the eagle’s eyes

These 960 × 540 previews show the lift at frame 461 and the empty tray at frame 484. The camera uses motion blur with a shorter exposure for the close pass. Both stills were rendered at 16 samples per pixel and denoised using the albedo and normal passes.

[![The customer raising his lunch and the eagle flying off with it](contact.jpg)](contact.jpg)

The [three full HD stills](hd/README.md) record the previous version, where the man held the tray out. The new shot uses a 0.09-frame shutter around the snatch and returns to 0.385 frames during the climb. To check the revised action without rendering the entire flight, run one of these commands.

```bash
bash fly.command preview --frames 461 481 484 --out first-bite
bash fly.command render --quality hd --frames 461 481 484 --out first-bite
```

### Character and motion

The shirt, face and jeans come from [Sig Piccolo Low Def](https://sketchfab.com/3d-models/sig-piccolo-low-def-0e27fc9592af46f6b82d2ce7255ef1d8) by [De Artis Digitale](https://sketchfab.com/ironivan), adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [source and changes](DATA.md#customer-scan).

The original scan had both hands in pockets. The new elbow and wrist follow the tray using a two-bone arm rig. The lift, late glance, jaw movement and recoil are hand-animated. The pupil and eyelid shading follows the face as it deforms. A ribbed cap and eyeglass frames follow the head. Facial detail is limited by the scan’s single 1024 × 1024 texture. The [earlier character study](customer.jpg) compares the original model and the scan under the same lighting. Background pedestrians still use simplified geometry.

## Try it locally on an Apple Silicon Mac

Install the Apple Silicon build of [Blender](https://www.blender.org/download/). The scripts use Blender’s Python and the data in this repository. No API key, add-on or cloud account is required. The CPU test used Blender 4.3.2 on Linux. Metal performance depends on your Mac.

From the extracted repository folder in Terminal, run the geometry checks first. The second command renders the fast 6 fps version. If you have output from a previous build, choose a new folder with `--out`.

```bash
bash fly.command verify
bash fly.command animatic --device metal --out scan-test
open scan-test/west57/20s/animatic/eagle-nyc.mp4
```

The test checks the route before rendering. It uses 448 × 252, 6 fps and three samples per pixel without motion blur. Frames 436–496 use twelve samples to improve the close pass. Use it to judge framing and timing. For cleaner stills of the crossing and pickup, run the following.

```bash
bash fly.command preview --device metal --frames 334 432 461 466 481 556
```

### Review the grab at 30 fps

Use the following command to render all 100 consecutive frames from 406 through 505, including the flare, grip and first part of the recovery. The review also covers the rest of the 20-second flight, with fewer frames on the approach and climb.

```bash
bash fly.command review --device metal --out west57-test
open west57-test/west57/20s/review/eagle-nyc.mp4
```

This uses 215 separate Cycles renders at 480 × 270. There are four samples per pixel, rising to eight in frames 453–490. Motion blur stays enabled. The edit repeats the more widely spaced frames to keep the 30 fps sound and picture in sync. The full HD preset uses 600 separate renders. The committed previews were rendered on a Linux CPU with Blender 4.3.2 and denoised from linear EXR color, albedo and normal passes using Open Image Denoise. The local preset uses Blender’s built-in denoiser where available. Contrast, compression and noise can differ.

## Estimate the full render before starting it

```bash
bash fly.command bench --device metal
cat output/west57/20s/hd/benchmark.txt
```

This warms up Cycles, then times six actual production frames at the selected quality. It estimates the PNG storage and render time by weighting the stages of the shot. A completed benchmark leaves six reusable frames in the output folder. Setup, MP4 encoding, temperature and other applications can affect the total. The optional flag `--hourly 0.89` multiplies the estimate by an example hourly compute price. It does not rent hardware.

The default is 600 frames at 30 fps. At 10 seconds per frame the render takes about 1 hour 40 minutes. At 30 seconds it takes 5 hours, and at 60 seconds it takes 10 hours. If HD is too slow, benchmark again with `--quality quick`.

| Preset | Resolution | Sample cap |
|---|---|---:|
| quick | 1280 × 720 | 32 |
| hd (default) | 1920 × 1080 | 96 |
| 4k | 3840 × 2160 | 256 |
| master | 3840 × 2160 | 768 |

After checking the stills and the estimate, keep the Mac plugged in and its lid open. Match the benchmark preset when rendering.

```bash
caffeinate -i bash fly.command render --device metal
open output/west57/20s/hd/eagle-nyc.mp4
```

Repeat the render command to resume. Completed PNGs are kept. To test only the grab at production quality, add `--start 466 --end 495`. The MP4 is assembled after all frames are present. To export a complete HD sequence again, run `bash fly.command export`. If you change the code, data or Blender major/minor version, use a fresh output folder such as `--out take2`.

### Render the full shot in about an hour

```bash
caffeinate -i bash fly.command render --minutes 60 --device metal
open output/west57/20s/hd-share/eagle-nyc.mp4
```

Almost all of the render time goes to path samples, which Cycles discards after every frame. This mode renders each frame with fewer samples, then follows every surface through the four frames before and after it and averages the samples that agree. The camera path and object transforms are exact, so nothing is estimated from the picture. `share.py` holds the method.

It times six short renders first, then picks the sample count that fits the budget. Frames 432–530 get 2.5 times as many samples because they move too fast to share much. The log shows the time left. Repeat the command to resume. Use `--share 32` to set the count yourself. The first run downloads OpenCV into `.deps`.

| 1920 × 1080 crop, frame 334 | Error | Flicker |
|---|---:|---:|
| HD preset, up to 96 samples | 10.3 | 4.9 |
| 32 samples, shared | 10.6 | 2.2 |
| 16 samples, shared | 12.7 | 2.8 |
| 10 samples, shared | 14.4 | 3.1 |
| 16 samples alone | 17.7 | 7.1 |

Error is the RMS difference from two 320-sample references. Flicker is the median change between consecutive frames after following the motion. Both are in thousandths of the display range. The flicker test shared three frames on each side instead of four. In the grab close-up at frame 481, 48 samples with sharing score 9.3 against 7.6 for the HD preset. Sharing holds steadier than the HD preset in motion. A paused frame below 32 samples is slightly softer around thin edges. If the HD preset takes 5 hours, expect 60 minutes to allow roughly 10 samples. These tests ran on a Linux CPU. The mode has not been timed on Metal.

## Flight timing

| Screen time | Action |
|---|---|
| 0–3 s | Leave the park and pass a helicopter above Central Park South. |
| 3–13 s | Descend along Seventh Avenue toward the intersection. |
| 13.1 s | Cross West 57th Street. |
| 14.33–16 s | The customer lifts the hot dog 34 cm toward his mouth. |
| 16 s, frame 481 | The eagle takes the food and leaves the paper tray. |
| 17–20 s | Pull up past the cart and climb over the avenue. |

The default path covers approximately 321 m. A cubic spline keeps velocity and acceleration continuous. The camera follows the bird’s head. The descent peaks at about 74.5 km/h. The bird slows from 48.5 km/h at 14 s to 35.5 km/h at contact, then accelerates into the climb. The wings bank with the body while the head tracks the food. They sweep forward and fan the primaries as the required braking force rises, then fold up for clearance.

Playback slows from 14.75 s to 15.25 s, holds at 20% speed through 16.75 s, and returns to real time by 17.25 s. Contact is at 16 s on screen (frame 481). The 20 seconds of screen time represent 18.4 seconds of motion.

The [Alaska Department of Fish and Game](https://www.adfg.alaska.gov/index.cfm?adfg=baldeagle.main) describes a 20–30 mph fishing swoop. That is a comparison for the pickup speed. The flight is choreographed, with no aerodynamic or anatomical simulation of the catch.

### Traffic

The avenue has four moving lanes. Taxis, sedans and crossovers run at 5.75–8.35 m/s (21–30 km/h). Each pair of wheels rotates by the distance traveled divided by the rolling radius of 0.34 m. The car bodies, wheels and camera share the same playback ramp. The cars on the cross streets wait at the lights. These are modeled vehicles on fixed paths. They have no suspension or driver simulation.

`bash fly.command verify` checks the approach, the hand and talons, then evaluates both axles of the nearest moving taxi at every frame from 421 to 541. The test compares wheel travel with road distance and checks that the car follows the scene clock. It also checks the camera against moving car bounds from frames 361–570 and tests the animated wings for intersections near the West 57th Street signal and the cart.

### Scanned pavement

The roadway and sidewalk combine the procedural wet materials with two CC0 [Poly Haven](https://polyhaven.com) scans. Each sidewalk slab samples a different part of the concrete. The asphalt blends two offset samples to hide its 3 m tile. Damp areas follow the relief, and standing water stays flat. See [sources](DATA.md#street-surfaces).

### Pigeons and steam

[![Pigeons breaking away from the curb as the eagle dives](pigeons.gif)](pigeons.gif)

Seventeen pigeons feed beside the lunch line. They scatter from about 14 s of flight, nearest birds first, and most break across the avenue. Eleven more behind the cart are still taking off when the talons close. Each bird has a hinged shoulder and wrist beating at about 8.6 strokes per second, so the slow-motion ramp shows single wingbeats. The first strokes clap in the soundtrack. `flock.py` holds the flight paths and `life.py` builds the birds. The paths are choreographed, with no flocking simulation.

Steam rises from the cart, an orange and white stack on the avenue and three manholes. It uses overlapping soft cards that face the camera, which avoids volume noise at low sample counts. The stack's position is fictional.

`bash fly.command verify` checks the flock at every frame from 400 through 600. It measures the distance to the camera, the scenery and moving cars, and confirms that no bird crosses in front of the food from frame 445 through 505.

### Longer route

For an extended flight through Times Square, add `--seconds 90` to each command. The first 20 seconds follow the same route. The extension brings the total to 2,700 frames in a separate `90s` folder. Its benchmark uses eleven frames.

## Other commands

- `bash fly.command verify` checks both timelines, speeds, modeled support load, landmark elevations, pickup framing and camera clearance from the building volumes. It also checks the customer’s planted feet over 114 frames, checks arm lengths, the lift, grip alignment at frame 481 and separation from the tray and tests the four toes against the hand mesh at every frame from 471 through 491. It renders nothing.
- `bash fly.command gate` runs `verify`, then renders the six realism gate frames at the same 960 × 540, 16-sample preview settings. When all six frames are present and `ffmpeg` is available, it writes a labeled 2×3 `gate-contact.jpg` in the output folder. Override the frames with `--frames` if needed.
- `bash fly.command check` renders inexpensive keyframes. The built scene also samples feather clearance against simplified volumes for the customer’s head and torso.
- `bash fly.command rush` renders a 640 × 360 movie at 30 fps. This takes longer than the animatic.
- `bash fly.command scene` saves an editable Blender scene. Select camera view to inspect the route.
- Linux users can omit `--device metal` to auto-detect a device. Windows users can replace `bash fly.command` with `.\fly.cmd`. To select a particular Blender installation, set `BLENDER` to its executable path.

The mesh and node helpers in vendor/bl.py and camera matrix routine in flight.py come from [Zambrini’s Squirrel View](https://github.com/Zambrini/squirrel-view-opus-5-6/tree/58a137cf65fce8c2e81041c948b04234eba3e2e8). See [vendor/LICENSE](vendor/LICENSE). The earlier comparison model used a cropped CC0 [MakeHuman head mesh](DATA.md#portrait). Python synthesizes the wind, wingbeats, rotor and street sounds.
