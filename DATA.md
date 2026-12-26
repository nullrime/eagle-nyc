# What the skyline represents

The included layers are compact snapshots. Rendering reads them locally. Footprints, streets, paths, ponds and tower sections come from city surveys. The scene uses a flat ground plane, a local tangent projection and procedural materials. It cannot establish exact sight lines, property boundaries or real-world flight clearance.

Nothing in the picture asks for a credit line. The city data has no use restrictions, and the photographs, textures and the man are CC0. This page names every source anyway.

## NYC Open Data

- [Building Footprints](https://data.cityofnewyork.us/d/5zhs-2jue) supplies 13,630 records. The extract covers 40.741 to 40.785 north and 74.000 to 73.952 west. In the build, 28 records lack a positive roof height or are marked for construction. Their BINs are in `excluded.json.gz`. The remaining records yield 13,602 footprint polygons. The renderer converts feet to metres. The scene's ground is flat, so it measures every roof from the street and ignores the recorded ground elevations.
- [Planimetric Hydrography](https://data.cityofnewyork.us/d/pjs3-c3z5) supplies the pond and lake outlines. [Forestry Tree Points](https://data.cityofnewyork.us/d/hn5i-inap) supplies 3,065 tree records marked Full. The park interior has sparse coverage, so additional foliage and tree sizes are procedural.
- `city-parts.json.gz` holds roof sections for 2,155 buildings, from the city's [3-D Building Model](https://data.cityofnewyork.us/d/tnru-abg2). The model was surveyed in 2014. A building is used only if its outline and height still agree with the current footprint record. The rest are plain extrusions of their footprints.
- `city-roads.json.gz` and `city-paths.json.gz` are the surveyed [roadbeds](https://data.cityofnewyork.us/d/i36f-5ih7) and [sidewalks and park paths](https://data.cityofnewyork.us/d/52n9-sdep), with curbs in their true places.
- `city-lines.json.gz` combines the [street centerlines](https://data.cityofnewyork.us/d/inkn-q76z) with their recorded widths and the [lines of the park paths](https://data.cityofnewyork.us/d/fytp-pq92).
- `city-grounds.json.gz` has ball fields and other areas in Central Park from [Open Space](https://data.cityofnewyork.us/d/y6ja-fw4f).
- The other city files are `nyc-*.json.gz`, `water.json.gz`, `trees.json.gz` and `excluded.json.gz`.

City law lets anyone use these data sets without registration, license or restriction. See the [NYC Open Data questions and answers](https://www.nyc.gov/opendata/get-started/FAQs) and Administrative Code § 23-502. The files here are changed extracts, taken in December 2026. The city gives no warranty and has not reviewed them.

Seventh Avenue, Central Park South and West 57th Street near the route use dedicated road geometry, set to the surveyed curbs within about half a metre.

### Landmark towers

Several towers were finished after the 3-D survey. Their footprints and heights are recorded, but the setbacks of Central Park Tower, 111 West 57th Street and 220 Central Park South are modeled by hand from general knowledge of the designs. One57 and 432 Park Avenue use their surveyed outlines, carried up to full height.

| Landmark | NYC BIN | Height used |
|---|---|---:|
| Central Park Tower | 1090180 | 472 m |
| 111 West 57th Street | 1023728 | 435 m |
| One57 | 1088565 | 306 m |
| 220 Central Park South | 1090184 | 290 m |
| 432 Park Avenue | 1088817 | 425.5 m |

The window pattern, lighting, structural trim, materials, atmospheric effects, tree species and wing motion are artistic choices. The skyline ends at the extract boundary. Camera checks cover the building volumes and exclude facade trim, tree crowns and moving wings.

### Facades

The table in `facades.py` sets the construction type and color of the buildings on the route. Those choices come from general knowledge of the buildings, not from a survey. All other buildings get a type and palette from their recorded year.

## Sky

[Overcast Soil (Pure Sky)](https://polyhaven.com/a/overcast_soil_puresky) by Sergej Majboroda, sky edits by Jarod Guest, from Poly Haven, [CC0](https://creativecommons.org/publicdomain/zero/1.0/). `overcast_soil_puresky.exr` is the 4K version with the ground half blanked, stored as half-float DWAA. It was not photographed over New York.

## Central Park's edge

The paths, drives, lawns and ponds are mapped. The perimeter wall, benches, lamps and the extra trees along Central Park South are modeled from the park's typical appearance. Their exact positions are inferred.

## Rebuilding the data

Rebuild on an isolated copy. Reloaded source data may differ, so review counts, BINs and tower heights before replacing any files or changing tests. Coordinates are transformed to metres from 40.766 N, 73.976 W and rotated to follow Manhattan's street grid.

`python3 prepare.py raw new-data` builds the footprints, trees, water and portrait. The input folder takes three gzipped Socrata JSON arrays and the MakeHuman mesh described under [Portrait](#portrait). Use the field in the second column as the first argument of Socrata's `within_box` with the four coordinates in the last column. The snapshot used a limit of 40,000. Check for truncation when refreshing.

| Input | Dataset and spatial field | North, west, south, east |
|---|---|---|
| nyc.json.gz | 5zhs-2jue / the_geom | 40.785, -74.000, 40.741, -73.952 |
| pjs3-c3z5.gz | pjs3-c3z5 / the_geom | 40.782, -73.986, 40.758, -73.959 |
| trees.gz | hn5i-inap / location | 40.779, -73.985, 40.761, -73.966 |

`python3 prepare_city.py raw new-data` builds the `city-*` layers. It needs `shapely` and `pyproj`. The input folder takes plain JSON arrays:

| Input | Dataset | North, west, south, east |
|---|---|---|
| roadbed.json | i36f-5ih7 | 40.790, -74.002, 40.739, -73.950 |
| centerline.json | inkn-q76z | 40.790, -74.002, 40.739, -73.950 |
| openpark.json | y6ja-fw4f | 40.790, -74.002, 40.739, -73.950 |
| sidewalk.json | 52n9-sdep | 40.782, -73.990, 40.755, -73.960 |
| walkline.json | fytp-pq92 | 40.782, -73.990, 40.755, -73.960 |

It also needs the files for districts 12 and 13, saved as `DA12.gml` and `DA13.gml`, from the [CityGML download](https://s-media.nyc.gov/agencies/oti/DA_WISE_GML.zip) of the 3-D Building Model.

## The man

The man with the hot dog is a [MakeHuman](https://github.com/makehumancommunity/makehuman) body. Its base mesh, body and face shapes, clothes, textures and poses are released under [CC0](https://creativecommons.org/publicdomain/zero/1.0/), as section C of the project's [license](https://github.com/makehumancommunity/makehuman/blob/master/LICENSE.md) sets out. The program itself is AGPL and is not used or included here. Some older packages of the same files carry earlier license headers. The CC0 release by the same owners applies to these assets.

`prepare_man.py` mixes the body and face shapes into one man in his fifties, fits the shirt, jeans and shoes, sets the resting pose and writes `man.npz` and the `man_*` images. It takes the `data` folder of the MakeHuman 1.x package for Ubuntu, the `makehuman/data` folder of the GitHub repository and an output folder. He is not based on a real person.

`customer.py` recolors the shirt and adds the beard, brows, glasses, cap and all movement.

## Street surfaces

Two photo-scanned materials from [Poly Haven](https://polyhaven.com/license), released under [CC0](https://creativecommons.org/publicdomain/zero/1.0/). The files are the unmodified 1K JPG color and displacement maps.

- [Asphalt 02](https://polyhaven.com/a/asphalt_02) by Rob Tuytel, 3 m wide, on the roadway: `data/asphalt_02_diff.jpg` and `data/asphalt_02_disp.jpg`.
- [Gravel Concrete 03](https://polyhaven.com/a/gravel_concrete_03) by Charlotte Baglioni, 2.1 m wide, on the sidewalk: `data/gravel_concrete_03_diff.jpg` and `data/gravel_concrete_03_disp.jpg`.

The scans add stains, cracks and relief to the procedural materials, which still set the overall color and wetness. They were not photographed on Seventh Avenue.

## Portrait

Save the [MakeHuman base mesh](https://github.com/makehumancommunity/makehuman/blob/master/makehuman/data/3dobjs/base.obj) as `base.obj` when rebuilding. Its header records its [CC0 release](https://creativecommons.org/publicdomain/zero/1.0/) by Data Collection AB, Joel Palmius and Jonas Hauquier in 2020. The distributed `portrait.json.gz` contains only the head crop. The background pedestrians use it, with modeled eyes, hair, hats and lip color.

## West 57th Street detail

The lobby doors, fittings, masonry texture, lighting and concert posters are procedural set dressing. The event listings are fictional. The street is based on the mapped route, with no survey of the current facade or storefronts. The timing of the rain and the pattern of damp paving are artistic choices.

## Validation scope

The building test samples the eye every half frame and treats nearby extrusions as solids. The feather test samples key poses beside the customer using two spherical bounds. These tests do not check every vehicle, street fixture, body part or tree. The support load is the norm of the required acceleration after subtracting gravity, divided by standard gravity. The route assumes still air. No wing-force solver, wind field or drag model is used.
