# What the skyline represents

The included layers are compact snapshots. Rendering reads them locally. Footprints, street paths, ponds and tower sections come from mapped data. The scene uses a flat ground plane, a local tangent projection and procedural materials. It cannot establish exact sight lines, property boundaries or real-world flight clearance.

## NYC Open Data

- [Building Footprints](https://data.cityofnewyork.us/d/5zhs-2jue) supplies 13,630 records. The extract covers 40.741 to 40.785 north and 74.000 to 73.952 west. In the build, 28 records lack a positive roof height or are marked for construction. Their BINs are in `excluded.json.gz`. The remaining records yield 13,602 footprint polygons. The renderer converts feet to metres. The scene's ground is flat, so it measures every roof from the street and ignores the recorded ground elevations.
- [Planimetric Hydrography](https://data.cityofnewyork.us/d/pjs3-c3z5) supplies the pond and lake outlines. [Forestry Tree Points](https://data.cityofnewyork.us/d/hn5i-inap) supplies 3,065 tree records marked Full. The park interior has sparse coverage, so additional foliage and tree sizes are procedural.
- The city data files are `nyc-*.json.gz`, `water.json.gz`, `trees.json.gz` and `excluded.json.gz`. See [NYC terms](https://www.nyc.gov/home/terms-of-use.page).

## OpenStreetMap

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The four `osm-*.json.gz` layers are offered under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). They contain 2,078 height-tagged building parts, 2,497 street and path lines and 37 park polygons from the first Midtown extract. The southern supplement provides 921 ways whose first point lies beyond 690 m along the local avenue axis. The extracts overlap. The hero intersection and avenue use dedicated road geometry. Keep attribution with published renders. The exporter adds a credit to the last four seconds.

At render time, `blocks.py` matches a part's mean vertex position to a city footprint and selects the taller candidate in overlaps. Buildings without reliable groups use extruded footprints. This matching can miss setbacks and introduce overlaps. A separate rule keeps the east podium at 432 Park from duplicating the full tower height. For the five landmarks the code caps the inferred base slab at 22 m above ground. The table shows the tallest modeled section above the street.

| Landmark | NYC BIN | Mapped height used |
|---|---|---:|
| Central Park Tower | 1090180 | 472 m |
| 111 West 57th Street | 1023728 | 435 m |
| One57 | 1088565 | 306 m |
| 220 Central Park South | 1090184 | 290 m |
| 432 Park Avenue | 1088817 | 425.5 m |

The window pattern, lighting, structural trim, materials, atmospheric effects, tree species and wing motion are artistic choices. The skyline ends at the extract boundary. Camera checks cover the building volumes and exclude facade trim, tree crowns and moving wings.

## Facade colors

`facades.json.gz` holds a color, a material or both for 856 buildings, keyed by BIN. The values come from OpenStreetMap tags in the [Overture Maps](https://overturemaps.org/) buildings release of 16 December 2026, © OpenStreetMap contributors, Overture Maps Foundation, under the [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Each value is the largest by floor area among the parts inside a footprint. The renderer darkens the colors, because they are picked from sunlit photographs.

The table in `facades.py` sets the construction type of 25 buildings on the route and overrides some of their colors. Those choices come from general knowledge of the buildings, not from a survey. All other buildings get a type and palette from their recorded year.

The same Overture release was used to check the map. For 1,665 buildings with closely matching outlines, the median offset is 0.93 m. Across 1,317 heights the median difference is 0.01 m, and nine in ten are within 14.6 m. The largest differences come from towers and podiums that the two sources divide differently. The mapped centerline of Seventh Avenue is within about half a metre of the one used here between 57th and 55th Streets.

## Sky

[Overcast Soil (Pure Sky)](https://polyhaven.com/a/overcast_soil_puresky) by Sergej Majboroda, sky edits by Jarod Guest, from Poly Haven, [CC0](https://creativecommons.org/publicdomain/zero/1.0/). `overcast_soil_puresky.exr` is the 4K version with the ground half blanked, stored as half-float DWAA. It was not photographed over New York.

## Central Park's edge

The paths, drives, lawns and ponds are mapped. The perimeter wall, benches, lamps and the extra trees along Central Park South are modeled from the park's typical appearance. Their exact positions are inferred.

## Rebuilding the data

Use `python3 prepare.py raw new-data` on an isolated copy. The input folder takes three gzipped Socrata JSON arrays, two plain OSM map extracts and the MakeHuman mesh described below. The following table records the source parameters. Use the field in the second column as the first argument of Socrata's `within_box` with the four coordinates in the last column. The snapshot used a limit of 40,000. Check for truncation when refreshing.

| Input | Dataset and spatial field | North, west, south, east |
|---|---|---|
| nyc.json.gz | 5zhs-2jue / the_geom | 40.785, -74.000, 40.741, -73.952 |
| pjs3-c3z5.gz | pjs3-c3z5 / the_geom | 40.782, -73.986, 40.758, -73.959 |
| trees.gz | hn5i-inap / location | 40.779, -73.985, 40.761, -73.966 |

The file `osmmid` contains [OSM map JSON](https://api.openstreetmap.org/api/0.6/map.json?bbox=-73.986,40.759,-73.968,40.774) in west, south, east, north order. For repeated work use a local extract. Coordinates are transformed to metres from 40.766 N, 73.976 W and rotated to follow Manhattan's street grid. Reloaded source data may differ. Review new counts, BINs and tower estimates before replacing any files or changing tests.

Save the [second OSM map extract](https://api.openstreetmap.org/api/0.6/map.json?bbox=-73.992,40.754,-73.979,40.764) as `osmsouth`.

## Customer scan

[Sig Piccolo Low Def](https://sketchfab.com/3d-models/sig-piccolo-low-def-0e27fc9592af46f6b82d2ce7255ef1d8) by [De Artis Digitale](https://sketchfab.com/ironivan), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [Objaverse](https://huggingface.co/datasets/allenai/objaverse) copy of the GLB records the author, source and license in its asset metadata. The performance is fictional. No endorsement is implied.

- `data/lunch.jpg` is the embedded 1024 × 1024 texture.
- `data/lunch.npz` is the adapted mesh, also distributed under CC BY 4.0. Joined and welded in Blender, reduced to 73,210 triangles, scaled to metres and trimmed at the soles. The left arm was removed below the sleeve and the side of the shirt reshaped and patched for a new pose. The arrays store signed XYZ in tenths of a millimetre, triangle vertex indices and per-corner UVs scaled by 65535.
- The current shot adds animated pupil and lid shading on the scan, modeled eyeglass frames and a ribbed knit cap. The eyes and accessories are artistic additions. The scan files themselves have not changed.
- These files are independent of `prepare.py`. Keep both alongside the city extracts. Include the attribution, license link and modification notice with reused assets or renders. For a video, the description can link here for source details.

## Street surfaces

Two photo-scanned materials from [Poly Haven](https://polyhaven.com/license), released under [CC0](https://creativecommons.org/publicdomain/zero/1.0/). The files are the unmodified 1K JPG color and displacement maps.

- [Asphalt 02](https://polyhaven.com/a/asphalt_02) by Rob Tuytel, 3 m wide, on the roadway: `data/asphalt_02_diff.jpg` and `data/asphalt_02_disp.jpg`.
- [Gravel Concrete 03](https://polyhaven.com/a/gravel_concrete_03) by Charlotte Baglioni, 2.1 m wide, on the sidewalk: `data/gravel_concrete_03_diff.jpg` and `data/gravel_concrete_03_disp.jpg`.

The scans add stains, cracks and relief to the procedural materials, which still set the overall color and wetness. They were not photographed on Seventh Avenue.

## Portrait

Save the [MakeHuman base mesh](https://github.com/makehumancommunity/makehuman/blob/master/makehuman/data/3dobjs/base.obj) as `base.obj` when rebuilding. Its header records its [CC0 release](https://creativecommons.org/publicdomain/zero/1.0/) by Data Collection AB, Joel Palmius and Jonas Hauquier in 2020. The distributed `portrait.json.gz` contains only the head crop. This crop belongs to the earlier procedural character study. The background pedestrians now use it too, with modeled eyes, hair, hats and lip color.

## West 57th Street detail

The lobby doors, fittings, masonry texture, lighting and concert posters are procedural set dressing. The event listings are fictional. The street is based on the mapped route, with no survey of the current facade or storefronts. The timing of the rain and the pattern of damp paving are artistic choices.

## Validation scope

The building test samples the eye every half frame and treats nearby extrusions as solids. The feather test samples key poses beside the customer using two spherical bounds. These tests do not check every vehicle, street fixture, body part or tree. The support load is the norm of the required acceleration after subtracting gravity, divided by standard gravity. The route assumes still air. No wing-force solver, wind field or drag model is used.
