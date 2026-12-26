"""Rebuild compact map layers from local, unmodified public extracts.
Optional, run in regular Python after following DATA.md. Rendering never uses the network.
"""

import json, gzip, sys
from pathlib import Path

src = Path(sys.argv[1])
out = Path(sys.argv[2])
out.mkdir(exist_ok=True, parents=True)


def xy(lon, lat):
    # Local tangent approximation, grid rotated clockwise so south along the avenues is +Y.
    e, n = (lon + 73.976) * 84424, (lat - 40.766) * 111050
    return [round(-0.876 * e + 0.482 * n, 2), round(-0.482 * e - 0.876 * n, 2)]


def save(name, data):
    print(name, len(data))
    raw = json.dumps(data, separators=(",", ":")).encode()
    (out / (name + ".json.gz")).write_bytes(
        gzip.compress(raw, compresslevel=9, mtime=0)
    )


def read(name):
    return json.load(gzip.open(src / (name + ".gz")))


def line(r):
    pts = []
    for p in r:
        v = xy(*p)
        if not pts or pts[-1] != v:
            pts.append(v)
    if pts and pts[-1] == pts[0]:
        pts.pop()
    return pts


buildings = []
skipped = []
for a in read("nyc.json"):
    h = float(a.get("height_roof", 0)) * 0.3048
    if h <= 0 or a.get("last_status_type") == "Marked for Construction":
        skipped.append(a.get("bin"))
        continue
    for polygon in a["the_geom"]["coordinates"]:
        rings = [line(r) for r in polygon]
        if len(rings[0]) >= 3:
            buildings.append(
                [
                    a["bin"],
                    round(float(a.get("ground_elevation", 0)) * 0.3048, 2),
                    round(h, 2),
                    a.get("construction_year", ""),
                    rings,
                ]
            )
buildings.sort(key=lambda r: r[0])
for i in range(0, len(buildings), 2300):
    save("nyc-%02d" % (i // 2300), buildings[i : i + 2300])
save("excluded", skipped)
save(
    "water",
    [
        [line(r) for r in p]
        for a in read("pjs3-c3z5")
        for p in a["the_geom"]["coordinates"]
    ],
)
save(
    "trees",
    [
        [*xy(*a["location"]["coordinates"]), float(a.get("dbh", 0))]
        for a in read("trees")
        if a.get("tpstructure") == "Full"
    ],
)
# CC0 portrait. Keep only the head crop used by the clothed character.
vertices = []
quads = []
group = ""
for line in (src / "base.obj").open():
    if line.startswith("g "):
        group = line.split()[1]
    if line.startswith("v "):
        vertices.append([float(c) for c in line.split()[1:]])
    if line.startswith("f ") and group == "body":
        f = [int(c.split("/")[0]) - 1 for c in line.split()[1:]]
        if min(vertices[k][1] for k in f) > 5.74:
            quads.append(f)
ids = sorted({i for face in quads for i in face})
lookup = {i: j for j, i in enumerate(ids)}
save(
    "portrait",
    [[vertices[i] for i in ids], [[lookup[i] for i in face] for face in quads]],
)
