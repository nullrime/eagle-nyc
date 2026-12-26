"""Read the city's building footprints and roof sections."""

from pathlib import Path
import gzip, json, math

ROOT = Path(__file__).parent / "data"
STREET = 15.0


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
    """Yield (BIN, year, rings, base, top, kind). The scene's ground is flat, so every height is
    measured from the street, not from sea level."""
    parts = layer("city-parts")
    done = set()
    for i in range(6):
        for bid, el, h, year, rings in layer("nyc-%02d" % i):
            if bid not in parts:
                yield bid, year, rings, 0, STREET + h, ""
            elif bid not in done:
                done.add(bid)
                for base, top, ring in parts[bid]:
                    yield bid, year, [ring], STREET + base if base else 0, STREET + top, "part"


AVENUE_HERO_BIDS = {"1024895", "1024896", "1024878"}


def avenue_relief_specs():
    """Return 7th Ave corridor (Y=180..1150) & W 57th St street-facing wall segments for 3D relief."""
    specs = []
    for bid, year, rings, base, top, surface in load():
        if bid == "1023449" or base != 0 or top < 24:
            continue
        r = rings[0]
        if len(r) < 3:
            continue
        if sum(r[k - 1][0] * p[1] - p[0] * r[k - 1][1] for k, p in enumerate(r)) < 0:
            r = r[::-1]
        is_hero = bid in AVENUE_HERO_BIDS
        min_len = 4.0 if is_hero else 8.0
        for k, (x, y) in enumerate(r):
            u, v = r[k - 1]
            dx, dy = x - u, y - v
            length = math.hypot(dx, dy)
            if length < min_len:
                continue
            my = 0.5 * (v + y)
            mx = 0.5 * (u + x)
            if not (180 <= my <= 1150):
                continue
            # Outward normal for CCW polygon is (dy, -dx) / length
            nx, ny = dy / length, -dx / length
            ave_x = 273.0 + 0.0029 * (my - 175.0)
            faces_east_ave = (ave_x + 10.0 <= mx <= ave_x + 24.0) and nx < -0.75
            faces_west_ave = (ave_x - 24.0 <= mx <= ave_x - 10.0) and nx > 0.75
            faces_w57_corner = is_hero and ny > 0.7 and min(u, x) < 315 and 250 < max(v, y) < 285
            if faces_east_ave or faces_west_ave or faces_w57_corner:
                specs.append((bid, (u, v), (x, y), (nx, ny), length, top, is_hero))
    return specs


if __name__ == "__main__":
    rows = list(load())
    for k, n in LANDMARKS.items():
        parts = [r for r in rows if r[0] == k]
        print(k, n, len(parts), max(r[4] for r in parts))
