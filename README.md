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
