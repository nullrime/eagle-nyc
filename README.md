# Eagle NYC

A 20-second eagle’s-eye shot made in Blender Cycles. Start just inside Central Park, descend along Seventh Avenue, cross West 57th Street beside Carnegie Hall and snatch a hot dog from a passerby. The eagle climbs away above the traffic in a single continuous shot.

[Watch the 20-second motion test with audio](https://raw.githubusercontent.com/nullrime/eagle-nyc/main/preview.mp4) · [Download MP4](https://github.com/nullrime/eagle-nyc/raw/refs/heads/main/preview.mp4)

[Watch the grab at 30 fps](https://raw.githubusercontent.com/nullrime/eagle-nyc/main/snatch.mp4) · [Watch the GIF](braking.gif) · [Compare the old and new renders](comparison.jpg)

This 480 × 270 preview uses 215 distinct Cycles frames. Frames 406–505 play at 30 distinct frames per second. The lead-in and recovery use 15, with 6 over the rest of the route. Playback is always 30 fps. The slow-motion effect at the catch is part of the animation. Both moving traffic and the bird follow that timing.

[![Six test frames, from the helicopter to the pickup on Seventh Avenue](preview.jpg)](https://raw.githubusercontent.com/nullrime/eagle-nyc/main/preview.mp4)

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) and [NYC Open Data](https://data.cityofnewyork.us/d/5zhs-2jue). Building positions, outlines and heights are mapped. Many facade colors are too. Window layouts, shopfronts, signs, people, vehicles and weather are modeled interpretations. See [data and limitations](DATA.md).

## Current look

[![The park edge, Seventh Avenue, the pigeons and the grab](stills.jpg)](stills.jpg)

Four 720p test stills with 10 samples per pixel. The final render is sharper. The videos and other pictures on this page show an earlier version.

## Render the film on your Mac

You need an Apple Silicon Mac and about 10 GB of free disk space. No account, API key or add-on is required.

**1. Install Blender.** Get the Apple Silicon version from [blender.org](https://www.blender.org/download/) and drag it into Applications. Blender 4.3 and 5.3 are tested.

**2. Get the project.** Open Terminal and run:

```bash
git clone https://github.com/nullrime/eagle-nyc.git
cd eagle-nyc
git checkout claude/ecstatic-albattani-ttwo2j   # skip this line once the branch is merged
```

If you already have the folder, run `git fetch` and `git checkout claude/ecstatic-albattani-ttwo2j`, then `git pull`.

**3. Check the scene.** This renders nothing and takes about a minute. It should finish without an error.

```bash
bash fly.command verify
```

**4. Time your Mac.** This renders six real frames at final quality and estimates the total.

```bash
caffeinate -i bash fly.command bench --device metal --out output/film
cat output/film/west57/20s/hd/benchmark.txt
open output/film/west57/20s/hd
```

Look through the six pictures before you go on.

**5. Render the film.** Plug the Mac in, keep the lid open and leave it overnight.

```bash
caffeinate -i bash fly.command render --device metal --out output/film
open output/film/west57/20s/hd/eagle-nyc.mp4
```

You can stop with Control-C at any time. Run the same command again and it continues from the last finished frame. The MP4, with sound, is made after frame 600.

### How long it takes

| Time per frame | Full film (600 frames) |
|---:|---:|
| 10 s | 1 h 40 min |
| 30 s | 5 h |
| 60 s | 10 h |
| 90 s | 15 h |

Almost all of this is Cycles tracing light on the GPU. Building the city takes a minute or two at the start. If the estimate is too long, use a smaller preset in both commands, for example `--quality quick`.

| Preset | Resolution | Sample cap |
|---|---|---:|
| `quick` | 1280 × 720 | 32 |
| `hd` (default) | 1920 × 1080 | 96 |
| `4k` | 3840 × 2160 | 256 |
| `master` | 3840 × 2160 | 768 |

### Faster looks

| Command | What you get |
|---|---|
| `bash fly.command preview --device metal --frames 1 290 404 481` | Chosen stills at 960 × 540 |
| `bash fly.command animatic --device metal` | The whole film, small and rough, at 6 fps |
| `bash fly.command review --device metal` | The whole film at 480 × 270, with every frame of the grab |
| `bash fly.command render --device metal --start 466 --end 495 --out output/film` | Only the grab, at final quality |

### If something goes wrong

- **"Install Blender" message:** Blender is not in Applications. Move it there, or run `export BLENDER=/path/to/Blender.app/Contents/MacOS/Blender` first.
- **"Different code or Blender version":** something changed since that folder was started. Use a new folder, such as `--out output/film2`.
- **"Requested GPU unavailable":** check that you installed the Apple Silicon version of Blender, not the Intel one.
- **"Less than 1 GiB free":** clear some space and run the same command again.
- **Frames are done but there is no MP4:** run `bash fly.command export --out output/film`.
- **Windows:** use `.\fly.cmd` in place of `bash fly.command`, and leave out `--device metal` and `caffeinate -i`.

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

The original scan had both hands in pockets. The new elbow and wrist follow the tray using a two-bone arm rig. The lift, late glance, jaw movement and recoil are hand-animated. The pupil and eyelid shading follows the face as it deforms. A ribbed cap and eyeglass frames follow the head. Facial detail is limited by the scan’s single 1024 × 1024 texture. The [earlier character study](customer.jpg) compares the original model and the scan under the same lighting. Background pedestrians share one CC0 [MakeHuman head](DATA.md#portrait) on simplified bodies.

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

### Buildings

Every building stands on its mapped footprint at its mapped height, measured from the street. `facades.py` gives each one a look: a color recorded in OpenStreetMap where there is one, or a palette that suits its construction year. The buildings beside the route are set individually. 200 Central Park South has its cream balconies, for example, and 1700 Broadway its black glass.

About 600 walls along the flight path have modeled windows, with recessed panes, sash, sills, blinds, air conditioners, piers and cornices. Panes sit slightly out of true, so reflections break from one window to the next as they do on a real street. Window counts and spacing are typical of each building type. They are not copied from the real facades.

### Central Park, sky and light

The trees in `foliage.py` have about 26,000 separate leaves each, with light passing through them. `park.py` adds the perimeter wall, benches, lamps and the wooded edge that the city's tree inventory leaves out.

The sky is a photograph of real overcast cloud. It lights the whole scene and appears in every window and puddle.

### Scanned pavement

The roadway and sidewalk combine the procedural wet materials with two CC0 [Poly Haven](https://polyhaven.com) scans. Each sidewalk slab samples a different part of the concrete. The asphalt blends two offset samples to hide its 3 m tile. The avenue is evenly damp, with shallow water in the wheel ruts, utility cuts and sealed cracks. See [sources](DATA.md#street-surfaces).

### Pigeons and steam

[![Pigeons breaking away from the curb as the eagle dives](pigeons.gif)](pigeons.gif)

Seventeen pigeons feed beside the lunch line. They scatter from about 14 s of flight, nearest birds first, and most break across the avenue. Eleven more behind the cart are still taking off when the talons close. Each bird has a hinged shoulder and wrist beating at about 8.6 strokes per second, so the slow-motion ramp shows single wingbeats. The first strokes clap in the soundtrack. `flock.py` holds the flight paths and `life.py` builds the birds. The paths are choreographed, with no flocking simulation.

Steam rises from the cart, an orange and white stack on the avenue and three manholes. It uses overlapping soft cards that face the camera, which avoids volume noise at low sample counts. The stack's position is fictional.

`bash fly.command verify` checks the flock at every frame from 400 through 600. It measures the distance to the camera, the scenery and moving cars, and confirms that no bird crosses in front of the food from frame 445 through 505.

### Longer route

For an extended flight through Times Square, add `--seconds 90` to each command. The first 20 seconds follow the same route. The extension brings the total to 2,700 frames in a separate `90s` folder. Its benchmark uses eleven frames.

## Other commands

- `bash fly.command verify` checks both timelines, facade clearance, speeds, modeled support load, landmark elevations, pickup framing and camera clearance from the building volumes. It also checks the customer’s planted feet over 114 frames, checks arm lengths, the lift, grip alignment at frame 481 and separation from the tray and tests the four toes against the hand mesh at every frame from 471 through 491. It renders nothing.
- `bash fly.command gate` runs `verify`, then renders the six realism gate frames at the same 960 × 540, 16-sample preview settings. When all six frames are present and `ffmpeg` is available, it writes a labeled 2×3 `gate-contact.jpg` in the output folder. Override the frames with `--frames` if needed.
- `bash fly.command check` renders inexpensive keyframes. The built scene also samples feather clearance against simplified volumes for the customer’s head and torso.
- `bash fly.command rush` renders a 640 × 360 movie at 30 fps. This takes longer than the animatic.
- `bash fly.command scene` saves an editable Blender scene. Select camera view to inspect the route.
- Linux users can omit `--device metal` to auto-detect a device. Windows users can replace `bash fly.command` with `.\fly.cmd`. To select a particular Blender installation, set `BLENDER` to its executable path.

The mesh and node helpers in vendor/bl.py and camera matrix routine in flight.py come from [Zambrini’s Squirrel View](https://github.com/Zambrini/squirrel-view-opus-5-6/tree/58a137cf65fce8c2e81041c948b04234eba3e2e8). See [vendor/LICENSE](vendor/LICENSE). The earlier comparison model used a cropped CC0 [MakeHuman head mesh](DATA.md#portrait). Python synthesizes the wind, wingbeats, rotor and street sounds.
