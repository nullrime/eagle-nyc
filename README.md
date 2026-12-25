# Eagle NYC

A 20-second eagle’s-eye shot made in Blender Cycles. Start just inside Central Park, descend along Seventh Avenue, cross West 57th Street beside Carnegie Hall and snatch a hot dog from a passerby. The eagle climbs away above the traffic in a single continuous shot.

[Watch the 20-second motion test with audio](https://raw.githubusercontent.com/nullrime/eagle-nyc/main/preview.mp4) · [Download MP4](https://github.com/nullrime/eagle-nyc/raw/refs/heads/main/preview.mp4)

This 448 × 252 motion test uses 145 distinct Blender frames. The camera approaches at 6 sampled frames per second, switches to 15 for the pickup and returns to 6 for the climb. The MP4 repeats frames for 30 fps playback. Production renders use 600 distinct frames. If the video player fails, [watch the short loop](pickup.gif) or [inspect the two larger frames](contact.jpg).

[![Six test frames, from the helicopter to the pickup on Seventh Avenue](preview.jpg)](https://raw.githubusercontent.com/nullrime/eagle-nyc/main/preview.mp4)

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) and [NYC Open Data](https://data.cityofnewyork.us/d/5zhs-2jue). The footprint and elevation data anchor the buildings. The facades, signs, people, helicopter, wet pavement and weather are modeled interpretations. See [data and limitations](DATA.md).

## The pickup

![The close pass on Seventh Avenue](pickup.gif)

The shirt, face and jeans come from [Sig Piccolo Low Def](https://sketchfab.com/3d-models/sig-piccolo-low-def-0e27fc9592af46f6b82d2ce7255ef1d8) by [De Artis Digitale](https://sketchfab.com/ironivan), adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [source and changes](DATA.md#customer-scan).

Both hands were in pockets in the scan. The Blender script builds a new arm, watch and gripping fingers for the tray. The customer looks up, lifts his brows and leans away. These movements are hand-keyed. Fine facial detail is limited by the scan’s single 1024 × 1024 texture. The background pedestrians still use simplified geometry.

### What changed

The earlier character is on the left. The right shows the scanned customer under the same camera and lights.

![Two versions of the customer in a controlled lighting test](customer.jpg)

### Through the eagle’s eyes

Frames 461 and 481 use the actual flight camera, motion blur and 16 samples per pixel at 960 × 540. The first shows his reaction. The second catches the talon reaching the food two-thirds of a second later. The stills and video have been denoised and sharpened for viewing.

![Two rendered frames showing the approach and the pickup](contact.jpg)

To inspect his face, posture and hand without rendering the flight, run `bash fly.command preview --frames 451 461 466 481 --out pickup`. A separate output folder keeps earlier renders intact.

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

## Flight timing

| Screen time | Action |
|---|---|
| 0–3 s | Leave the park and pass a helicopter above Central Park South. |
| 3–13 s | Descend along Seventh Avenue toward the intersection. |
| 13.1 s | Cross West 57th Street. |
| 16 s, frame 481 | The foot closes on the food while traveling forward. |
| 17–20 s | Pull up past the cart and climb over the avenue. |

The default path covers approximately 321 m. A cubic spline keeps velocity and acceleration continuous. The camera follows the bird’s head. A brief ramp to one-fifth playback speed shows the pickup without stopping the flight. The 20 seconds of screen time represent 18.4 seconds of motion. The descent peaks at about 74.5 km/h and the pickup is about 38.2 km/h. The [Alaska Department of Fish and Game](https://www.adfg.alaska.gov/index.cfm?adfg=baldeagle.main) describes a 20–30 mph fishing swoop. That is a comparison for the pickup speed. The flight is choreographed, with no aerodynamic or anatomical simulation of the catch.

For an extended flight through Times Square, add `--seconds 90` to each command. The first 20 seconds follow the same route. The extension brings the total to 2,700 frames in a separate `90s` folder. Its benchmark uses eleven frames.

## Other commands

- `bash fly.command verify` checks both timelines, speeds, modeled support load, landmark elevations, pickup framing and camera clearance from the building volumes. It also checks the customer’s planted feet over 114 frames, checks grip alignment at frame 481 and tests the four toes against the hand mesh at every frame from 471 through 491. It renders nothing.
- `bash fly.command check` renders inexpensive keyframes. The built scene also samples feather clearance against simplified volumes for the customer’s head and torso.
- `bash fly.command rush` renders a 640 × 360 movie at 30 fps. This takes longer than the animatic.
- `bash fly.command scene` saves an editable Blender scene. Select camera view to inspect the route.
- Linux users can omit `--device metal` to auto-detect a device. Windows users can replace `bash fly.command` with `.\fly.cmd`. To select a particular Blender installation, set `BLENDER` to its executable path.

The mesh and node helpers in vendor/bl.py and camera matrix routine in flight.py come from [Zambrini’s Squirrel View](https://github.com/Zambrini/squirrel-view-opus-5-6/tree/58a137cf65fce8c2e81041c948b04234eba3e2e8). See [vendor/LICENSE](vendor/LICENSE). The earlier comparison model used a cropped CC0 [MakeHuman head mesh](DATA.md#portrait). Python synthesizes the wind, wingbeats, rotor and street sounds.
