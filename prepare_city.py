"""Rebuild streets, park paths and tower sections from New York City's own open data.
Optional. Needs shapely and pyproj. See DATA.md for the inputs. Rendering never uses the network.

    python3 prepare_city.py raw new-data
"""

import collections, gzip, json, re, sys
from pathlib import Path
from pyproj import Transformer
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).parent
# The hero intersection and avenue have their own detailed road geometry.
HERO = box(190, 30, 361, 1450)
AREA = box(-1500, -1550, 1500, 1800)
PARK = Polygon([(-320, 28), (500, 23), (487, -1550), (-335, -1550)])


def xy(lon, lat):
    e, n = (lon + 73.976) * 84424, (lat - 40.766) * 111050
    return -0.876 * e + 0.482 * n, -0.482 * e - 0.876 * n


def pieces(g):
    if g.is_empty:
        return []
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type in ("Polygon", "LineString")]


def rows(src, name):
    for r in json.loads((src / (name + ".json")).read_text()):
        g = r.get("the_geom")
        if g:
            yield r, g["coordinates"] if g["type"].startswith("Multi") else [g["coordinates"]]


def shape(rings):
    p = Polygon([xy(*q) for q in rings[0]], [[xy(*q) for q in r] for r in rings[1:]])
    return p.buffer(0)


def ring(r):
    return [[round(x, 2), round(y, 2)] for x, y in list(r.coords)[:-1]]


def flat(p):
    return [ring(p.exterior)] + [ring(r) for r in p.interiors if Polygon(r).area > 1]


def streets(src):
    beds = [shape(p) for r, ps in rows(src, "roadbed") for p in ps]
    bed = unary_union([b for b in beds if b.intersects(AREA)]).intersection(AREA)
    bed = bed.buffer(0.05).buffer(-0.05).difference(HERO).simplify(0.08)
    roads = []
    # Tile the network. One polygon with a thousand holes triangulates badly.
    for i in range(-10, 10):
        for j in range(-11, 12):
            for p in pieces(bed.intersection(box(i * 160, j * 160, i * 160 + 160, j * 160 + 160))):
                if p.geom_type == "Polygon" and p.area > 0.5:
                    roads.append(flat(p))
    lines = []
    for r, ps in rows(src, "centerline"):
        kind = {"1": "street", "6": "path", "10": "alley"}.get(r.get("rw_type"))
        if not kind:
            continue
        half = float(r.get("streetwidth") or (30 if kind == "street" else 10)) * 0.3048 / 2
        for line in ps:
            g = LineString([xy(*q) for q in line])
            if g.intersects(AREA):
                lines.append([kind, round(half, 2), [[round(a, 2), round(b, 2)] for a, b in g.simplify(0.1).coords]])
    paths, whole = [], []
    for r, ps in rows(src, "sidewalk"):
        if r["sub_code"] == "380010":
            whole += [shape(p) for p in ps]
    walk = unary_union(whole).intersection(PARK).difference(bed).simplify(0.1)
    for i in range(-5, 7):
        for j in range(-20, 1):
            for p in pieces(walk.intersection(box(i * 80, j * 80, i * 80 + 80, j * 80 + 80))):
                if p.geom_type == "Polygon" and p.area > 0.5:
                    paths.append(flat(p))
    for _, ps in rows(src, "walkline"):
        for line in ps:
            g = LineString([xy(*q) for q in line])
            if g.intersects(PARK) and g.intersects(walk):
                lines.append(["path", 1.6, [[round(a, 2), round(b, 2)] for a, b in g.simplify(0.1).coords]])
    grounds = []
    for r, ps in rows(src, "openpark"):
        if r["feat_code"] == "4910" or r["feat_code"] == "4900":
            for p in ps:
                q = shape(p)
                if q.within(PARK):
                    grounds.append([r["sub_code"], flat(q.simplify(0.1))[0]])
    return roads, paths, lines, grounds


def read_model(src, bins):
    """Ground height and roof polygons of each building in the city's 3-D model."""
    t = Transformer.from_crs(2263, 4326, always_xy=True)
    out = {}
    for path in sorted(src.glob("DA*.gml")):
        found = collections.defaultdict(lambda: [None, []])
        bid = kind = poly = None
        for line in path.open():
            if "<bldg:Building " in line:
                bid = kind = None
            elif bid is None and "<gen:value>" in line:
                bid = line.split(">")[1].split("<")[0]
            elif bid not in bins:
                continue
            elif "Surface gml:id" in line:
                kind = "ground" if "Ground" in line else "roof" if "Roof" in line else None
            elif kind and "<gml:Polygon" in line:
                poly = []
            elif poly is not None and "posList" in line:
                poly.append(line)
            elif poly is not None and "</gml:Polygon" in line:
                v = [float(q) for q in re.search(r">([^<]+)<", poly[0]).group(1).split()]
                z = [q * 0.3048006 for q in v[2::3]]
                b = found[bid]
                if kind == "ground":
                    b[0] = min([min(z)] + ([b[0]] if b[0] is not None else []))
                else:
                    lon, lat = t.transform(v[0::3], v[1::3])
                    b[1].append(((min(z) + max(z)) / 2, Polygon([xy(*q) for q in zip(lon, lat)]).buffer(0)))
                poly = None
        for k, v in found.items():
            if k not in out or len(v[1]) > len(out[k][1]):
                out[k] = v
    return out


def rect(x0, x1, y0, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def modeled(footprint):
    """Towers finished after the city's 3-D survey. Simple massing from general knowledge of
    their design, inside the mapped footprint and at the mapped height."""
    out = {}
    # Central Park Tower: department store podium, broad lower shaft, slender upper shaft.
    out["1090180"] = [[0, 44, footprint("1090180")], [44, 292, rect(362, 408, 134, 168)],
                      [292, 418, rect(362, 400, 134, 166)], [418, 472, rect(364, 394, 134, 160)]]
    # 111 West 57th: Steinway Hall in front, then a shaft that steps back only on its south side.
    steps = [[0, 62, rect(57, 75, 168, 196)], [0, 27, rect(44, 57, 168, 196)], [0, 205, rect(48, 66, 141, 167)]]
    low = 205
    for i in range(12):
        top = 435 if i == 11 else 205 + 19 * (i + 1)
        steps.append([low, top, rect(48, 66, 141, round(165.2 - 1.85 * i, 2))])
        low = top
    out["1023728"] = steps
    # 220 Central Park South: the villa on the park and the limestone tower behind it.
    out["1090184"] = [[0, 66, rect(364, 387, 54, 84)], [0, 34, rect(364, 425, 84, 115)],
                      [34, 236, rect(374, 408, 87, 113)], [236, 262, rect(377, 405, 88, 112)],
                      [262, 280, rect(380, 402, 90, 110)], [280, 290.17, rect(384, 398, 93, 107)]]
    return out


def towers(src, data):
    nyc = collections.defaultdict(list)
    for i in range(6):
        for r in json.load(gzip.open(data / ("nyc-%02d.json.gz" % i))):
            nyc[r[0]].append(r)
    model = read_model(src, set(nyc))
    out = {}
    count = collections.Counter()
    for k, rs in nyc.items():
        h = max(r[2] for r in rs)
        foot = unary_union([Polygon(r[4][0]).buffer(0) for r in rs])
        c = foot.centroid
        close = abs(c.x - 273) < 170 and -20 < c.y < 900
        if h < 14 or (h < 45 and (abs(c.x - 273) > 500 or abs(c.y - 450) > 800)):
            continue
        if k not in model or model[k][0] is None:
            count["not in the model"] += 1
            continue
        ground, faces = model[k]
        roofs = sorted(((z - ground, p) for z, p in faces if p.area > 6 and z - ground > 2.5), key=lambda q: q[0])
        if not roofs:
            continue
        big = max(p.area for _, p in roofs)
        peak = max(z for z, p in roofs if p.area > min(25, big - 1e-6))
        whole = unary_union([p for _, p in roofs])
        match = whole.intersection(foot).area / whole.union(foot).area
        if not (0.86 * h - 3 < peak < 1.16 * h + 9) or match < 0.7:
            count["rebuilt since, or a poor match"] += 1
            continue
        groups = []
        for z, p in roofs:
            if groups and z - groups[-1][0] < (1.3 if close else 3.5):
                groups[-1][1].append((z, p))
            else:
                groups.append([z, [(z, p)]])
        parts = []
        for _, q in groups:
            area = sum(p.area for _, p in q)
            z = round(sum(z * p.area for z, p in q) / area, 2)
            joined = unary_union([p.buffer(0.12, join_style=2) for _, p in q]).buffer(-0.12, join_style=2)
            for p in pieces(joined.simplify(0.12 if close else 0.3)):
                if p.geom_type == "Polygon" and p.area > (12 if close else 45):
                    parts.append([0, z, ring(p.exterior)])
        if parts and max(p[1] for p in parts) - min(p[1] for p in parts) > 2.5:
            out[k] = parts
    footprint = lambda k: nyc[k][0][4][0]
    out.update(modeled(footprint))
    # One57 was topped out when surveyed. Its crown reaches 306 m.
    top = max(p[1] for p in out["1088565"])
    for p in out["1088565"]:
        if p[1] == top:
            p[1] = 306
    # 432 Park was surveyed half built. Carry the same square shaft to its full height.
    ground, faces = model["1088817"]
    shaft = max((p for z, p in faces if z - ground > 200 and p.area > 700), key=lambda p: p.area)
    out["1088817"] = [[0, 20, footprint("1088817")], [20, 425.5, ring(shaft.minimum_rotated_rectangle.exterior)]]
    # A low neighbour shares that tower's recorded roof height.
    out["1035787"] = [[0, 20, footprint("1035787")]]
    # A sliver of Carnegie Hall Tower rises from the concert hall's lot.
    ground, faces = model["1023449"]
    z, p = max(faces, key=lambda q: q[0])
    out["1023449"] = [[0, 55.17, footprint("1023449")], [55.17, round(z - ground, 2), ring(p.simplify(0.1).exterior)]]
    print(dict(count))
    return out


def save(out, name, data):
    raw = json.dumps(data, separators=(",", ":")).encode()
    packed = gzip.compress(raw, compresslevel=9, mtime=0)
    (out / (name + ".json.gz")).write_bytes(packed)
    print(name, len(data), len(packed) // 1024, "KB")


if __name__ == "__main__":
    src, out = map(Path, sys.argv[1:3])
    out.mkdir(exist_ok=True, parents=True)
    for name, data in zip(("city-roads", "city-paths", "city-lines", "city-grounds"), streets(src)):
        save(out, name, data)
    save(out, "city-parts", towers(src, HERE / "data"))
