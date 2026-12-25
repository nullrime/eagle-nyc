"""Rebuild compact map layers from local, unmodified public extracts.
Optional, run in regular Python after following DATA.md. Rendering never uses the network.
"""

import json, gzip, math, re, sys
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
d = json.load((src / "osmmid").open())["elements"]
nd = {a["id"]: xy(a["lon"], a["lat"]) for a in d if "lon" in a}
ways = {a["id"]: a for a in d if a["type"] == "way"}
parts = []
roads = []
park = []


def num(s):
    if not s:
        return 0
    m = re.match(r"^([0-9.]+)\s*(m|ft)?$", str(s))
    if not m:
        return 0
    return round(float(m[1]) * (0.3048 if m[2] == "ft" else 1), 2)


for a in d:
    t = a.get("tags", {})
    if a["type"] == "relation" and "building:part" in t:
        ids = [
            m["ref"]
            for m in a["members"]
            if m["role"] == "outer" and m["type"] == "way"
        ]
        if len(ids) != 1 or ids[0] not in ways:
            continue
        nodes = ways[ids[0]]["nodes"]
    elif a["type"] == "way":
        nodes = a["nodes"]
    else:
        continue
    pts = [nd[i] for i in nodes]
    if t.get("highway") and t.get("tunnel") != "yes" and t.get("area") != "yes":
        roads.append([t["highway"], pts])
    if len(pts) < 4 or pts[-1] != pts[0]:
        continue
    if "building:part" in t and t["building:part"] != "no" and num(t.get("height")):
        parts.append(
            [
                a["id"],
                num(t.get("min_height")),
                num(t["height"]),
                t.get("building:material", ""),
                pts[:-1],
            ]
        )
    if t.get("leisure") in ("pitch", "ice_rink", "playground") or t.get("landuse") in (
        "grass",
        "meadow",
    ):
        park.append([t.get("leisure", "lawn"), pts[:-1]])
save("osm-parts", parts)
save("osm-roads", roads)
save("osm-park", park)

# Supplement the southern half with highway ways from the second extract.
d = json.load((src / "osmsouth").open())["elements"]
nd = {a["id"]: xy(a["lon"], a["lat"]) for a in d if "lon" in a}
roads = []
for a in d:
    tags = a.get("tags", {})
    if (
        a["type"] != "way"
        or not tags.get("highway")
        or tags.get("tunnel") == "yes"
        or tags.get("area") == "yes"
    ):
        continue
    pts = [nd[i] for i in a["nodes"]]
    if pts and pts[0][1] > 690:
        roads.append([tags["highway"], pts])
save("osm-south", roads)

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
