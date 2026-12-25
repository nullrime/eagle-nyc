# Eagle NYC

A 30-second eagle’s-eye flight from Central Park to Billionaires’ Row. The camera descends over the Pond, climbs past Central Park South and banks west along 57th Street. Blender Cycles renders geometry, feathers, light and motion. Python synthesizes the wind and wingbeats.

![Flight over Central Park toward 57th Street](preview.jpg)

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) and [NYC Open Data](https://data.cityofnewyork.us/d/5zhs-2jue). The OSM database layers in data/osm-* are available under ODbL 1.0. The terrain, facades and vegetation are interpretations. This is a cinematic reconstruction.

## Quick start

Download the repository, unzip it and install [Blender](https://www.blender.org/download/). No additional packages or API keys are needed. From the project folder run these commands on macOS or Linux. Windows users can replace `bash fly.command` with `.\fly.cmd`.

```bash
bash fly.command verify
bash fly.command animatic
bash fly.command preview
bash fly.command bench --quality 4k
```

Check the low-resolution movie in `output/animatic/eagle-nyc.mp4` and the timing report in `output/4k/benchmark.txt` before starting the final render. The following command renders the full sequence and resumes if interrupted.

```bash
bash fly.command render --quality 4k
```

For the highest sample budget use `--quality master` for both the benchmark and render. The MP4 and 16-bit PNG sequence are saved under the chosen preset in `output/`.

## Credits

The mesh and node helpers in vendor/bl.py and camera matrix routine in flight.py are from [Zambrini’s Squirrel View](https://github.com/Zambrini/squirrel-view-opus-5-6/tree/58a137cf65fce8c2e81041c948b04234eba3e2e8). See [vendor/LICENSE](vendor/LICENSE).

## Before spending a night on a render

| Command | What to check |
|---|---|
| `verify` | Tests the camera at half-frame intervals, checks the five landmark elevations and rejects an approach within 2.5 m of a modeled building volume. No rendering. |
| `check` | Five cheap stills at 480 × 270. Check the first view, the park, the approaching towers and the final turn. |
| `animatic` | A 30-second motion proof at 448 × 252 and 6 fps. Check timing, direction, wing occlusion and audio. Expect noise and jerky motion. |
| `preview` | Nine stills at 960 × 540 including the transition into the street canyon. |
| `bench --quality 4k` | Four actual production frames. Check facade detail, denoising and the storage/time estimate. A full run reuses those frames. |
| `scene` | Save an editable Blender scene for inspecting the camera path. |

### Apple Silicon

Use the Apple Silicon build of Blender. Run the following in Terminal from the extracted folder. The explicit Metal selector will stop if no Metal device is available. If you have already watched the motion proof, start with the benchmark.

```bash
bash fly.command animatic --device metal
bash fly.command bench --quality 4k --device metal
cat output/4k/benchmark.txt
```

A 10-hour budget for 900 frames allows 40 seconds per frame including overhead. A mean of 30 seconds per frame leaves roughly 2.5 hours of headroom. Thermal throttling, scene complexity and encoding can change the total. If the estimate is too high, benchmark `hd` before committing. For a sustained run on a plugged-in Mac with the lid open, use the following command only when ready.

```bash
caffeinate -i bash fly.command render --quality 4k --device metal
```

| Preset | Resolution | Adaptive sample cap | Noise threshold |
|---|---|---:|---:|
| hd | 1920 × 1080 | 96 | 0.021 |
| 4k | 3840 × 2160 | 256 | 0.009 |
| master | 3840 × 2160 | 768 | 0.004 |

The preset is a cap. Cycles can stop sampling earlier. For a one-second test of the bank at final frame rate, run `bash fly.command render --quality 4k --start 751 --end 780`. This produces 30 reusable PNGs. The movie is assembled only when all 900 frames are present. To rebuild the MP4 from complete PNGs run `bash fly.command export --quality 4k`.

Each frame is written to a temporary file before being renamed. On resume the renderer checks dimensions and the PNG end marker. The project keeps separate outputs for each preset and rejects mismatched code, data or Blender major/minor versions. Select a different output directory with `--out` for a new build. Keep enough free space for both the frames and MP4.

### Scope and testing

[Map sources, landmark dimensions and accuracy limits](DATA.md) document how the city was built. The eagle viewpoint is an animated camera with articulated wings and a visible bill. It is an artistic interpretation of flight. The motion proof and H.264/AAC export were tested on Linux with Blender 4.3.2 and CPU rendering. Apple Metal and the full 4K run still need local benchmarking.
