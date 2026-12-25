"""Read the city and OSM layers separately. Associate parts at runtime only."""

from pathlib import Path
import gzip, json, math, collections

ROOT = Path(__file__).parent / "data"


def layer(name):
    with gzip.open(ROOT / (name + ".json.gz")) as f:
        return json.load(f)


def inside(p, r):
    x, y = p
    c = False
    for i, (u, v) in enumerate(r):
        a, b = r[i - 1]
        if (v > y) != (b > y) and x < (a - u) * (y - v) / (b - v) + u:
            c = not c
    return c


def center(r):
    return tuple(sum(a) / len(a) for a in zip(*r))


LANDMARKS = {
    "1090180": "Central Park Tower",
    "1023728": "111 West 57th",
    "1088565": "One57",
    "1090184": "220 Central Park South",
    "1088817": "432 Park Avenue",
}


def load():
    bins = [row for i in range(6) for row in layer("nyc-%02d" % i)]
    grid = collections.defaultdict(list)
    for i, (bid, el, h, year, rings) in enumerate(bins):
        X, Y = zip(*rings[0])
        for x in range(math.floor(min(X) / 60), math.floor(max(X) / 60) + 1):
            for y in range(math.floor(min(Y) / 60), math.floor(max(Y) / 60) + 1):
                grid[x, y].append(i)
    parts = collections.defaultdict(list)
    for part in layer("osm-parts"):
        k, b, t, m, v = part
        if t <= b or len(v) < 3:
            continue
        x, y = center(v)
        hits = [
            i
            for i in grid[math.floor(x / 60), math.floor(y / 60)]
            if inside((x, y), bins[i][-1][0])
        ]
        if hits:
            i = max(hits, key=lambda i: bins[i][2])
            parts[i].append(part)
    for i, (bid, el, h, year, rings) in enumerate(bins):
        el = el if el > 0 else 17
        group = parts[i]
        # Never stretch a tower over its whole zoning lot. Retain the mapped podium.
        # The adjacent east podium shares 432 Park's 425.5 m BIN roof measurement.
        # Per-part heights prevent a second tower beside the narrow square shaft.
        if bid == "1035787" and group:
            h = max(p[2] for p in group)
        if group and (bid in LANDMARKS or max(q[2] for q in group) > 0.77 * h):
            base = min([v[2] for v in group if v[1] == 0 and v[2] > 5] + [h])
            if bid in LANDMARKS:
                base = min(base, 22)
            top = max(q[2] for q in group)
            yield bid, year, rings, 0, el + base, "base"
            for k, b, t, m, v in group:
                if t <= base:
                    continue
                yield bid, year, [v], el + max(0, b), el + t, m or "part"
        else:
            yield bid, year, rings, 0, el + h, ""


if __name__ == "__main__":
    rows = list(load())
    for k, n in LANDMARKS.items():
        parts = [r for r in rows if r[0] == k]
        print(k, n, len(parts), max(r[4] for r in parts))
