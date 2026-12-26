"""Central Park's southern edge: perimeter wall, elms, benches and lampposts."""

import math, random
import blocks

WALL = 21.6
SPAN = (-60, 520)


def openings():
    """Where mapped paths and drives pass through the wall."""
    gaps = [(273.0, 9.5)]
    for kind, r in blocks.layer("osm-roads"):
        half = {"service": 3.2, "pedestrian": 5.0, "secondary": 6.0}.get(kind, 1.9)
        for (x, y), (u, v) in zip(r, r[1:]):
            if (y - WALL) * (v - WALL) < 0:
                gaps.append((x + (u - x) * (WALL - y) / (v - y), half))
    return sorted(gaps)


def spots(free, r=None):
    """Trees the inventory leaves out: a line inside the wall, another at the curb, and groves."""
    r = r or random.Random(1858)
    gaps = openings()
    out = []

    def add(x, y, scale, room):
        if any(abs(x - g) < h + 2.6 for g, h in gaps) and y > 6:
            return
        if free(x, y) and all((x - a) ** 2 + (y - b) ** 2 > room**2 for a, b, _ in out):
            out.append((x, y, scale))

    x = SPAN[0]
    while x < SPAN[1]:
        x += r.uniform(6.5, 10.0)
        add(x, WALL - r.uniform(4.5, 7.5), r.uniform(0.85, 1.25), 6)
        if r.random() < 0.72:
            add(x + r.uniform(2, 4), WALL + 2.6, r.uniform(0.55, 0.80), 5)
    for _ in range(2600):
        # Clearings remain, because the ground is never planted evenly.
        x, y = r.uniform(*SPAN), r.uniform(-190, 12)
        if math.sin(x / 31 + 1.1) + math.sin(y / 23 + x / 57) > 0.75:
            continue
        add(x, y, r.uniform(0.60, 1.30), 7.0)
    return out


def furniture(W):
    g = W.Batch()
    schist = W.solid("Park wall", (0.165, 0.135, 0.108), 0.88, mode="stone")
    cap = W.solid("Park wall coping", (0.235, 0.21, 0.18), 0.82, mode="stone")
    slat = W.solid("Bench slats", (0.045, 0.075, 0.048), 0.5)
    iron = W.solid("Park iron", (0.012, 0.014, 0.014), 0.42, 0.4)
    globe = W.solid("Park lamp globe", (0.55, 0.53, 0.47), 0.3)
    r = random.Random(3)
    ground = 14.8
    x = SPAN[0]
    for gap, half in [*openings(), (SPAN[1] + 5, 5)]:
        end = gap - half
        if end - x > 0.6:
            c, n = (x + end) / 2, end - x
            g.box(schist, c, WALL, ground + 0.50, n, 0.46, 1.10)
            g.box(cap, c, WALL, ground + 1.12, n + 0.06, 0.62, 0.16)
            for px in (x, end):
                g.box(schist, px, WALL, ground + 0.72, 0.85, 0.85, 1.56)
                g.box(cap, px, WALL, ground + 1.56, 1.02, 1.02, 0.18)
            bx = x + 2.2
            while bx < end - 2.0:
                if r.random() < 0.7:
                    for k in range(4):
                        g.box(slat, bx, WALL + 0.52 + k * 0.12, ground + 0.44, 1.9, 0.09, 0.035)
                        g.box(slat, bx, WALL + 0.42 - k * 0.02, ground + 0.56 + k * 0.12, 1.9, 0.035, 0.09)
                    for s in (-0.9, 0, 0.9):
                        g.box(iron, bx + s, WALL + 0.68, ground + 0.22, 0.05, 0.48, 0.42)
                bx += 2.3
        x = max(x, gap + half)
    done = []
    for kind, path in blocks.layer("osm-roads"):
        if kind not in ("footway", "pedestrian", "service"):
            continue
        side = 2.3 if kind == "footway" else 4.6
        for (x, y), (u, v) in zip(path, path[1:]):
            d = math.dist((x, y), (u, v))
            if d < 4 or not (SPAN[0] < x < SPAN[1] and -200 < y < 18 and v < 18):
                continue
            lx, ly = (x + u) / 2 + (v - y) / d * side, (y + v) / 2 - (u - x) / d * side
            if ly > 19 or any(math.dist((lx, ly), q) < 19 for q in done):
                continue
            done.append((lx, ly))
            g.rod(iron, (lx, ly, ground), (lx, ly, ground + 0.75), 0.16, 8, 0.075)
            g.rod(iron, (lx, ly, ground + 0.75), (lx, ly, ground + 3.25), 0.055, 8)
            g.rod(globe, (lx, ly, ground + 3.28), (lx, ly, ground + 3.66), 0.11, 10, 0.19)
            g.rod(iron, (lx, ly, ground + 3.66), (lx, ly, ground + 3.95), 0.20, 10, 0.03)
    g.done("Central Park • wall, benches and lamps")
