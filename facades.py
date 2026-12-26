"""Building looks. Mapped colors where they exist, period-correct ones elsewhere,
and modeled windows on the walls the bird flies past."""

import math, random, functools
from collections import namedtuple, defaultdict
import numpy as np
import blocks

STREET = blocks.STREET
Look = namedtuple("Look", "name style color bay floor wide tall")
# style, color, bay width, floor height, window share of the bay and of the floor
STYLES = {
    "punched": (2.75, 3.45, 0.47, 0.54),
    "loft": (3.30, 3.90, 0.74, 0.62),
    "ribbon": (1.75, 3.35, 0.90, 0.46),
    "balcony": (2.30, 2.95, 0.88, 0.56),
    "piers": (1.70, 3.80, 0.66, 0.60),
    "curtain": (1.55, 3.80, 0.95, 0.70),
}
# Construction type of the buildings along the route. Colors come from the map.
KNOWN = {
    "1023750": ("punched", None),  # New York Athletic Club, 1929
    "1024918": ("balcony", None),  # 200 Central Park South, 1963
    "1023759": ("punched", None),  # Hampshire House
    "1023760": ("punched", None),  # Essex House
    "1023740": ("punched", (0.40, 0.375, 0.33)),  # Alwyn Court, pale terracotta
    "1023717": ("punched", (0.43, 0.37, 0.28)),  # 171 West 57th
    "1024904": ("punched", None),
    "1024903": ("punched", (0.155, 0.115, 0.082)),  # The Osborne, brownstone
    "1024896": ("loft", (0.33, 0.27, 0.19)),  # Rodin Studios
    "1024895": ("piers", (0.105, 0.088, 0.070)),  # 888 Seventh Avenue
    "1084455": ("punched", (0.30, 0.175, 0.10)),  # Carnegie Hall Tower
    "1085969": ("curtain", (0.012, 0.013, 0.015)),  # Metropolitan Tower
    "1076178": ("punched", (0.27, 0.145, 0.085)),
    "1024878": ("punched", (0.36, 0.255, 0.165)),  # Park Central
    "1076177": ("piers", (0.42, 0.37, 0.32)),  # CitySpire
    "1083722": ("punched", (0.27, 0.135, 0.085)),  # Wellington
    "1024836": ("curtain", (0.018, 0.019, 0.021)),  # 1700 Broadway
    "1024828": ("curtain", (0.026, 0.024, 0.021)),  # 810 Seventh Avenue
    "1023157": ("punched", None),  # 787 Seventh Avenue
    "1023159": ("ribbon", None),  # Sheraton
    "1024812": ("curtain", (0.016, 0.017, 0.019)),  # 1633 Broadway
    "1084667": ("curtain", (0.075, 0.105, 0.125)),  # 745 Seventh Avenue
    "1022706": ("piers", None),  # 1251 Avenue of the Americas
    "1022693": ("piers", None),  # 1221
    "1022678": ("piers", (0.42, 0.39, 0.33)),  # 1211
}
PREWAR = [
    (0.40, 0.32, 0.215), (0.34, 0.245, 0.155), (0.24, 0.115, 0.072), (0.44, 0.40, 0.33),
    (0.30, 0.165, 0.10), (0.37, 0.30, 0.22), (0.20, 0.10, 0.068), (0.42, 0.355, 0.255),
]
POSTWAR = [(0.50, 0.485, 0.45), (0.33, 0.325, 0.31), (0.41, 0.36, 0.28), (0.29, 0.165, 0.115)]
GLASS = [(0.020, 0.021, 0.024), (0.060, 0.082, 0.098), (0.055, 0.045, 0.034), (0.085, 0.10, 0.105)]


@functools.lru_cache(None)
def mapped():
    return blocks.layer("facades")


def linear(code):
    try:
        rgb = [int(code[k : k + 2], 16) / 255 for k in (1, 3, 5)]
    except ValueError:
        return None
    # Map colors are picked from sunlit photographs. Bring them down to surface albedo.
    return tuple(round(0.72 * ((c + 0.055) / 1.055) ** 2.4 + 0.006, 4) for c in rgb)


@functools.lru_cache(None)
def look(bid, year, top):
    r = random.Random(int(bid))
    built = int(year[:4]) if year[:4].isdigit() else 1925
    code, material = mapped().get(bid, ("", ""))
    color = linear(code) if code else None
    if color and max(color) > 0.70 or code in ("#000000", "#ffffff"):
        color = r.choice(GLASS[:2]) if code == "#000000" else None
    if bid in KNOWN:
        style, fixed = KNOWN[bid]
        color = fixed or color
    elif material == "glass":
        style = "curtain"
        color = color if color and max(color) < 0.20 else r.choice(GLASS)
    elif built < 1946:
        style = "loft" if top < 90 and r.random() < 0.3 else "punched"
    elif built < 1963:
        style = r.choice(("ribbon", "punched"))
    elif built < 1986:
        style = "piers" if top > 90 and r.random() < 0.6 else "ribbon"
    else:
        style = "curtain" if r.random() < 0.72 else "punched"
    if color is None:
        color = r.choice(GLASS if style == "curtain" else PREWAR if built < 1946 else POSTWAR)
    # Share materials between similar distant buildings.
    if bid not in KNOWN:
        color = tuple(round(c * 22) / 22 if c > 0.12 else round(c, 2) for c in color)
    name = "Facade " + (bid if bid in KNOWN else style + " %.2f %.2f %.2f" % color)
    return Look(name, style, color, *STYLES[style])


LOOKS = {}


def material(bid, year, top):
    import world as W

    k = look(bid, year, top)
    LOOKS[k.name] = k
    return W.solid(k.name, k.color, mode="facade")


class Wall:
    """Vectorized quads in (along the wall, outward, up)."""

    def __init__(self):
        self.quads, self.mats = [], []
        self.nudge = None

    def frame(self, a, b, na, nb, normal):
        self.a, self.b = np.array(a), np.array(b)
        self.length = float(np.linalg.norm(self.b - self.a))
        self.t = (self.b - self.a) / self.length
        self.n = np.array(normal)
        # Mitred ends carry relief around the building's corners.
        self.ends = na, nb

    def world(self, s, d, z):
        na, nb = self.ends
        s = s + np.where(s <= 1e-6, -na * d, 0) + np.where(s >= self.length - 1e-6, nb * d, 0)
        return np.stack(
            [self.a[0] + s * self.t[0] + d * self.n[0], self.a[1] + s * self.t[1] + d * self.n[1], z], -1
        )

    def quad(self, m, *corners):
        pts = [np.broadcast_arrays(*map(lambda q: np.asarray(q, float), c)) for c in corners]
        shape = np.broadcast_shapes(*(c[0].shape for c in pts))
        if 0 in shape:
            return
        xyz = [self.world(*(np.broadcast_to(q, shape).ravel() for q in c)) for c in pts]
        self.quads.append(np.stack(xyz, 1))
        self.mats.append(np.broadcast_to(m, shape).ravel())

    def front(self, m, s0, s1, d, z0, z1):
        self.quad(m, (s0, d, z0), (s1, d, z0), (s1, d, z1), (s0, d, z1))

    def slab(self, m, s0, s1, d0, d1, z0, z1, sides=True):
        """An outward box. The back is against the wall and never seen."""
        self.front(m, s0, s1, d1, z0, z1)
        self.quad(m, (s0, d0, z0), (s1, d0, z0), (s1, d1, z0), (s0, d1, z0))
        self.quad(m, (s0, d1, z1), (s1, d1, z1), (s1, d0, z1), (s0, d0, z1))
        if sides:
            self.quad(m, (s0, d0, z0), (s0, d1, z0), (s0, d1, z1), (s0, d0, z1))
            self.quad(m, (s1, d1, z0), (s1, d0, z0), (s1, d0, z1), (s1, d1, z1))


def outline(ring):
    """Counterclockwise corners without the joints inside straight walls."""
    p = [tuple(q) for q in ring]
    if sum(p[k - 1][0] * q[1] - q[0] * p[k - 1][1] for k, q in enumerate(p)) < 0:
        p = p[::-1]
    p = [q for k, q in enumerate(p) if math.dist(q, p[k - 1]) > 0.05]
    out = []
    for k, q in enumerate(p):
        a, b = p[k - 1], p[(k + 1) % len(p)]
        u = (q[0] - a[0], q[1] - a[1])
        v = (b[0] - q[0], b[1] - q[1])
        if abs(u[0] * v[1] - u[1] * v[0]) > 0.012 * math.hypot(*u) * math.hypot(*v):
            out.append(q)
    return out


def walls():
    """Exposed walls close to the flight path that the camera can face."""
    from flight import pose
    from timing import physical

    eyes = np.array([pose(float(physical(f / 30)))[0] for f in range(0, 600, 6)])
    masses = list(blocks.load())
    grid = defaultdict(list)
    for i, (bid, year, rings, base, top, _) in enumerate(masses):
        X, Y = zip(*rings[0])
        if min(X) > 640 or max(X) < -140 or min(Y) > 760 or max(Y) < -20:
            continue
        for x in range(int(min(X) // 25), int(max(X) // 25) + 1):
            for y in range(int(min(Y) // 25), int(max(Y) // 25) + 1):
                grid[x, y].append(i)
    near = sorted({i for v in grid.values() for i in v})
    for i in near:
        bid, year, rings, base, top, _ = masses[i]
        if bid in blocks.LANDMARKS or bid == "1023449" or top - base < 3:
            continue
        ring = outline(rings[0])
        if len(ring) < 3:
            continue
        normals = []
        for k, q in enumerate(ring):
            a = ring[k - 1]
            L = math.dist(a, q)
            normals.append(((q[1] - a[1]) / L, -(q[0] - a[0]) / L, L))
        for k, b in enumerate(ring):
            a = ring[k - 1]
            nx, ny, L = normals[k]
            if L < 0.9:
                continue
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            corridor = abs(mx - 273) < 62 and my < 700
            park = my < 100 and ny < -0.5 and abs(mx - 273) < 330
            if not (corridor or park):
                continue
            seen = (eyes[:, 0] - mx) * nx + (eyes[:, 1] - my) * ny > 1.0
            if not (seen & (eyes[:, 1] < my + 25)).any():
                continue
            # Start above whatever stands directly against this wall.
            low = max(base, STREET)
            for f in (0.15, 0.5, 0.85):
                px, py = a[0] + f * (b[0] - a[0]) + 0.9 * nx, a[1] + f * (b[1] - a[1]) + 0.9 * ny
                for j in grid[int(px // 25), int(py // 25)]:
                    if j != i and masses[j][3] <= low + 0.5 and masses[j][4] > low:
                        if blocks.inside((px, py), masses[j][2][0]):
                            low = max(low, masses[j][4])
            if top - low < 3:
                continue

            def miter(m):
                c = nx * m[0] + ny * m[1]
                s = nx * m[1] - ny * m[0]
                return max(-1.0, min(1.0, math.tan(math.atan2(s, c) / 2)))

            na = -miter(normals[k - 1])
            nb = miter(normals[(k + 1) % len(ring)])
            yield bid, year, top, a, b, (nx, ny), low, na, nb


def relief():
    """Model reveals, sash, sills, blinds, piers and balconies on the nearby walls."""
    import world as W
    from vendor.bl import mesh, obj

    rng = np.random.default_rng(57)
    panes = [
        W.solid("Window " + str(i), c, 0.035, mode="pane")
        for i, c in enumerate([(0.006, 0.008, 0.010), (0.013, 0.014, 0.015), (0.021, 0.018, 0.014)])
    ]
    tinted = [
        W.solid("Tinted window " + str(i), c, 0.03, mode="pane")
        for i, c in enumerate([(0.004, 0.005, 0.006), (0.008, 0.014, 0.019), (0.010, 0.008, 0.006)])
    ]
    blinds = [
        W.solid("Blind " + str(i), c, 0.10)
        for i, c in enumerate([(0.36, 0.34, 0.29), (0.24, 0.235, 0.22), (0.30, 0.26, 0.19)])
    ]
    rooms = [
        W.solid("Lit room " + str(i), c, 0.06, emit=e)
        for i, (c, e) in enumerate([((0.85, 0.55, 0.27), 0.30), ((0.74, 0.76, 0.72), 0.24)])
    ]
    white = W.solid("Painted sash", (0.40, 0.39, 0.36), 0.45)
    dark = W.solid("Bronze sash", (0.034, 0.029, 0.024), 0.38, 0.55)
    alloy = W.solid("Aluminum mullion", (0.30, 0.31, 0.32), 0.34, 0.75)
    cooler = W.solid("Window air conditioner", (0.36, 0.35, 0.32), 0.6)
    trims = {}
    w = Wall()
    for bid, year, top, a, b, n, low, na, nb in walls():
        k = look(bid, year, top)
        built = int(year[:4]) if year[:4].isdigit() else 1925
        old = built < 1946
        mode = "masonry" if k.style in ("punched", "loft", "ribbon", "balcony") else "stone"
        body = W.solid("Wall " + k.name, k.color, 0.86, mode=mode if max(k.color) > 0.09 else "")
        if bid not in trims:
            pale = tuple(min(0.52, 0.55 * c + 0.17) for c in k.color)
            trims[bid] = W.solid("Trim " + k.name, pale, 0.8, mode="stone")
        trim = trims[bid]
        w.frame(a, b, na, nb, n)
        L = w.length
        ground = low <= STREET + 0.1
        z0 = low + (5.1 if ground else 0.0)
        z1 = top
        # One floor grid per building keeps its separate mapped sections level.
        fh = k.floor
        datum = STREET + 5.1
        first = datum + math.ceil((z0 - datum) / fh - 1e-6) * fh
        floors = int((z1 - 0.8 - first) // fh)
        if floors < 1:
            w.slab(body, 0.0, L, 0.0, 0.3, z0, z1)
            continue
        if first > z0 + 0.01:
            w.slab(body, 0.0, L, 0.0, 0.3 if k.style in ("punched", "loft") else 0.22, z0, first)
            z0 = first
        parapet = z1 - z0 - floors * fh
        bays = max(1, round(L / k.bay))
        bw = L / bays
        F, B = np.meshgrid(np.arange(floors), np.arange(bays), indexing="ij")
        Z, X = z0 + F * fh, B * bw
        chance = rng.random(F.shape)
        jig = rng.normal(0, 0.0045, (4, *F.shape))

        def glazing(s0, s1, d, q0, q1, choices, drawn, lit):
            """Panes sit very slightly out of true, so reflections break from bay to bay."""
            m = np.array(choices)[rng.integers(len(choices), size=F.shape)]
            on = rng.random((floors, bays // 4 + 1))[:, np.arange(bays) // 4] * 0.7 + 0.3 * chance
            m = np.where(on < lit, np.array(rooms)[(F * 7 + B // 4) % 2], m)
            w.quad(m, (s0, d + jig[0], q0), (s1, d + jig[1], q0), (s1, d + jig[2], q1), (s0, d + jig[3], q1))
            has = rng.random(F.shape) < drawn
            if has.any():
                drop = rng.choice([0.22, 0.35, 0.5, 0.5, 0.97], size=F.shape)
                shade = np.array(blinds)[rng.integers(3, size=F.shape)]
                f = lambda q: np.broadcast_to(q, F.shape)[has]
                w.front(shade[has], f(s0), f(s1), f(d + 0.022), f(q1 - drop * (q1 - q0)), f(q1))

        if k.style in ("punched", "loft"):
            D = 0.30
            ww, wh = k.wide * bw, k.tall * fh
            s0, s1 = X + (bw - ww) / 2, X + (bw + ww) / 2
            q0 = Z + 0.24 * fh
            q1 = q0 + wh
            # Piers run full height. Spandrels fill between them.
            edge = np.arange(bays + 1) * bw
            left = np.where(edge > 0, edge - (bw - ww) / 2, 0)
            right = np.where(edge < L - 1e-6, edge + (bw - ww) / 2, L)
            w.front(body, left, right, D, z0, z1)
            w.front(body, s0, s1, D, Z, q0)
            w.front(body, s0, s1, D, q1, Z + fh)
            w.front(body, s0[-1], s1[-1], D, z1 - parapet, z1)
            w.quad(body, (s0, 0.06, q0), (s0, D, q0), (s0, D, q1), (s0, 0.06, q1))
            w.quad(body, (s1, D, q0), (s1, 0.06, q0), (s1, 0.06, q1), (s1, D, q1))
            w.quad(body, (s0, 0.06, q1), (s0, D, q1), (s1, D, q1), (s1, 0.06, q1))
            w.slab(trim, s0 - 0.07, s1 + 0.07, 0.06, D + 0.07, q0 - 0.13, q0)
            sash = white if old and int(bid) % 3 else dark
            glazing(s0, s1, 0.075, q0, q1, panes, 0.46 if old else 0.3, 0.05)
            mid = q0 + wh * (0.5 if old else 0.3)
            for l, r, lo, hi in (
                (s0, s0 + 0.055, q0, q1), (s1 - 0.055, s1, q0, q1),
                (s0, s1, q0, q0 + 0.065), (s0, s1, q1 - 0.055, q1), (s0, s1, mid - 0.03, mid + 0.03),
            ):
                w.slab(sash, l, r, 0.075, 0.135, lo, hi)
            if k.style == "loft" or ww > 1.5:
                for f in (1 / 3, 2 / 3) if k.style == "loft" else (0.5,):
                    c = s0 + f * ww
                    w.slab(sash, c - 0.025, c + 0.025, 0.075, 0.13, q0, q1)
            if old and k.style == "punched":
                unit = (chance > 0.90) & (F > 0)
                c = ((s0 + s1) / 2)[unit]
                w.slab(cooler, c - 0.31, c + 0.31, 0.08, D + 0.24, q0[unit] + 0.02, q0[unit] + 0.41)
                # String courses near the base and top, then a projecting cornice.
                for z, h, out in ((z0 + 2 * fh, 0.34, 0.14), (z1 - parapet - 2 * fh, 0.30, 0.12)):
                    if floors > 6:
                        w.slab(trim, 0.0, L, 0.0, D + out, z - h, z)
            if old:
                deep = 0.62 if top - low > 14 else 0.28
                w.slab(trim, 0.0, L, 0.0, D + deep * 0.55, z1 - 0.95, z1 - 0.55)
                w.slab(trim, 0.0, L, 0.0, D + deep, z1 - 0.55, z1 - 0.12)
            else:
                w.slab(trim, 0.0, L, 0.0, D + 0.05, z1 - 0.2, z1 + 0.05)
        elif k.style in ("ribbon", "balcony"):
            D = 0.22
            wh = k.tall * fh
            q0 = Z + 0.27 * fh
            q1 = q0 + wh
            fl = np.arange(floors)
            low_z, up_z = z0 + fl * fh, z0 + fl * fh + 0.27 * fh
            w.slab(body, 0.0, L, 0.0, D, low_z - (fh - 0.27 * fh - wh), up_z, sides=False)
            w.slab(body, 0.0, L, 0.0, D, z1 - parapet - (fh - 0.27 * fh - wh), z1)
            glazing(X, X + bw, 0.06, q0, q1, panes, 0.42, 0.05)
            edge = np.arange(bays + 1) * bw
            es, qs = np.meshgrid(edge, fl)
            thick = np.where((es / bw).round() % 4 == 0, 0.30 if L > 7 and k.style == "ribbon" else 0.045, 0.045)
            m = np.where(thick > 0.1, body, alloy)
            w.slab(m, np.clip(es - thick, 0, L), np.clip(es + thick, 0, L), 0.06,
                   np.where(thick > 0.1, D - 0.02, 0.12), z0 + qs * fh + 0.27 * fh, z0 + qs * fh + 0.27 * fh + wh)
            w.slab(alloy, 0.0, L, 0.06, 0.13, up_z, up_z + 0.05, sides=False)
            w.slab(trim, 0.0, L, 0.0, D + 0.06, z1 - 0.18, z1 + 0.05)
            if k.style == "balcony":
                deep = 1.45
                w.slab(trim, 0.0, L, D, deep, low_z - 0.10, low_z + 0.10)
                # Solid parapet to waist height with an open rail above.
                w.slab(body, 0.0, L, deep - 0.10, deep, low_z + 0.10, low_z + 0.78)
                w.slab(alloy, 0.0, L, deep - 0.08, deep - 0.03, low_z + 1.03, low_z + 1.08)
                posts = np.arange(1, max(2, round(L / 1.2))) * 1.2
                ps, pz = np.meshgrid(posts[posts < L], low_z)
                w.slab(alloy, ps - 0.02, ps + 0.02, deep - 0.08, deep - 0.04, pz + 0.78, pz + 1.03)
        else:
            curtain = k.style == "curtain"
            D = 0.05 if curtain else 0.10
            wh = k.tall * fh
            q0 = Z + 0.12 * fh
            q1 = q0 + wh
            glazing(X, X + bw, D, q0, q1, tinted, 0.16, 0.10)
            spandrel = body if curtain else dark
            fl = np.arange(floors)
            jm = rng.normal(0, 0.004, (4, *F.shape))
            gap = fh - wh
            w.quad(spandrel, (X, D + jm[0], q1), (X + bw, D + jm[1], q1),
                   (X + bw, D + jm[2], q1 + gap), (X, D + jm[3], q1 + gap))
            w.front(spandrel, 0.0, L, D, z0, z0 + 0.12 * fh)
            edge = np.arange(bays + 1) * bw
            if curtain:
                bar = dark if max(k.color) < 0.05 else alloy
                w.slab(bar, np.clip(edge - 0.035, 0, L), np.clip(edge + 0.035, 0, L), 0.0, 0.19, z0, z1)
                for z in (z0 + fl * fh + 0.12 * fh, z0 + fl * fh + 0.12 * fh + wh):
                    w.slab(bar, 0.0, L, D, D + 0.055, z - 0.03, z + 0.03, sides=False)
            else:
                half = bw * (1 - k.wide) / 2
                w.slab(body, np.clip(edge - half, 0, L), np.clip(edge + half, 0, L), 0.0, 0.50, z0, z1)
            w.slab(body, 0.0, L, 0.0, 0.22 if curtain else 0.52, z1 - parapet, z1 + 0.05)
    xyz = np.concatenate(w.quads).astype(np.float32)
    mats = np.concatenate(w.mats).astype(np.int32)
    me = mesh("Street walls", xyz.reshape(-1, 3), np.arange(len(xyz) * 4).reshape(-1, 4), smooth=False)
    for m in W.M:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", mats)
    print("EAGLE |", len(xyz), "faces of modeled facade")
    return obj(me)


def check():
    """The added relief must not close in on the flight path."""
    from flight import pose
    from timing import physical

    eyes = np.array([pose(float(physical(f / 30)))[0] for f in range(600)])
    nearest = 1e9
    count = 0
    for bid, year, top, a, b, n, low, na, nb in walls():
        count += 1
        out = 1.55 if look(bid, year, top).style == "balcony" else 0.95
        a, d = np.array(a), np.array(b) - np.array(a)
        t = np.clip((eyes[:, :2] - a) @ d / (d @ d), 0, 1)
        gap = np.linalg.norm(eyes[:, :2] - a - t[:, None] * d, axis=1) - out
        rise = np.maximum(0, np.maximum(low - eyes[:, 2], eyes[:, 2] - top))
        nearest = min(nearest, np.hypot(np.maximum(gap, 0), rise).min())
    assert nearest > 2.5, nearest
    print(f"Facades • {count} modeled walls, nearest relief to the eye {nearest:.2f} m")


if __name__ == "__main__":
    check()
