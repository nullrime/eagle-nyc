"""Street life, signs, vehicle animation and practical lights."""

import bpy, math, random
import numpy as np
from math import sin, cos, pi, tau
from mathutils import Vector
import street as S
import world as W
from world import Batch, solid
from vendor.bl import obj, scatter
from action import GROUND, orb, tube, node, body, finish, animate

R = random.Random(222)
U = R.uniform
choice = R.choice


def light(p, target, power, size, rgb):
    d = bpy.data.lights.new("Bounce", "AREA")
    d.energy = power
    d.shape = "DISK"
    d.size = size
    d.color = rgb
    o = obj(d)
    o.location = p
    o.rotation_euler = (Vector(target) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    o.visible_glossy = False


def illuminate():
    light((263, 234.5, 19), (262.65, 238, 16), 284, 2.45, (1, 0.79, 0.55))
    light((261.95, 239, 17.4), (262.7, 237, 16.3), 130, 1.4, (1, 0.49, 0.21))
    # High-altitude overcast sky fill well above foreground/midground rooflines
    # (prevents any horizontal area-light plane cutoff across building facades).
    for y in range(95, 1390, 95):
        light((274, y, 225), (274, y, 15), 16000, 68, (0.76, 0.84, 0.96))


def face(g, style, skin, hair, hat, x, y, z):
    """Fit the CC0 MakeHuman head to a pedestrian. The source is in decimetres, facing +Z."""
    import blocks

    points, quads = blocks.layer("portrait")
    v = np.array(points)
    quads = np.array(quads)
    side, height, depth = v.T.copy()
    # Hairline from the nape, over the ears, to the forehead.
    line = np.interp(depth, [-0.4, 0.35, 0.6, 0.95, 1.4], [6.6, 6.75, 7.42, 7.6, 7.95])
    ear = (np.abs(side) > 0.72) & (height < 7.5) & (depth > 0.3)
    covered = (height > line) & ~ear
    out = v - (0, 7.3, 0.6)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    lift = covered * (0.075 + 0.030 * np.sin(23 * side + 9 * depth) * np.sin(17 * depth + style))
    if hat is not None:
        # A ribbed knit cap pulled down over the hair.
        capped = height > np.interp(depth, [-0.4, 1.5], [7.10, 7.66])
        ribs = 0.012 * np.sin(np.arctan2(side, depth - 0.6) * 44)
        lift = np.where(capped, 0.15 + ribs, lift)
    v = v + out * lift[:, None]
    wide = 0.093 + 0.007 * sin(style * 2.3)
    tall = 0.096 + 0.003 * cos(style * 1.7)
    world = np.column_stack(
        [x + v[:, 0] * wide, y - 0.045 - (v[:, 2] - 0.65) * 0.095, z + 1.706 + (v[:, 1] - 8.49) * tall]
    )
    sx, sy, sz = (np.stack([side, height, depth], 1)[quads].mean(1)).T
    mats = np.full(len(quads), skin)
    mats[(np.abs(sx) < 0.25) & (sy > 6.52) & (sy < 6.80) & (sz > 1.42)] = lips[skin]
    brow = 7.47 + 0.05 * np.sin((np.abs(sx) - 0.12) * 7)
    mats[(np.abs(sx) > 0.13) & (np.abs(sx) < 0.50) & (np.abs(sy - brow) < 0.042) & (sz > 1.1)] = hair
    mats[covered[quads].all(1)] = hair
    if hat is not None:
        mats[capped[quads].all(1)] = hat
    start = len(g.v)
    g.v.extend(map(tuple, world.tolist()))
    g.f.extend(map(tuple, (quads + start).tolist()))
    g.m.extend(mats.tolist())
    for k in (-1, 1):
        for m, forward, r in ((eye_white, 1.265, 0.128), (iris, 1.349, 0.056)):
            at = (
                x + k * 0.315 * wide,
                y - 0.045 - (forward - 0.65) * 0.095,
                z + 1.706 + (7.285 - 8.49) * tall,
            )
            orb(g, m, at, (r * 0.095,) * 3, 10)


def pedestrian(style, walking=False):
    g = Batch()
    coat = coat_mats[style % len(coat_mats)]
    scarf = choice(scarf_mats)
    hair = choice(hair_mats)
    skin = choice(tones)
    trousers = choice(trouser_mats)
    hip = U(0.79, 0.92)
    girth = (0.86, 1, 0.92, 1.08, 0.96)[style % 5]
    # Natural contrapposto weight shift & slight head turn/tilt for standing figures
    contrapposto = 0.0 if walking else (0.028 if style % 2 else -0.026) * (0.75 + 0.25 * sin(style * 1.9))
    lean = 0.021 * sin(style * 2.7) - contrapposto * 0.35
    head_dx = 0.0 if walking else (0.022 if style == 9 else 0.014 * sin(style * 2.1))
    head_dy = 0.0 if walking else (-0.014 if style == 9 else -0.008 * cos(style * 1.7))
    head_dz = 0.0 if walking else (0.010 if style == 9 else 0.004 * sin(style * 1.3))
    hx = lean * 0.5 + head_dx
    # Coat torso with subtle flared hem, waist cinch, and tailored shoulder slope
    body(
        g,
        coat,
        [
            (h, rx * girth, ry, x + contrapposto * max(0.0, 1.0 - abs(h - hip) / 0.45) + lean * (h - 0.93), y)
            for h, rx, ry, x, y in [
                (hip - 0.115, 0.192, 0.128, 0, 0.006),
                (hip - 0.055, 0.198, 0.130, 0, 0.002),
                (0.94, 0.180, 0.126, 0, 0.002),
                (1.095, 0.156, 0.114, 0, 0.004),
                (1.245, 0.181, 0.126, 0, -0.013),
                (1.35, 0.203, 0.130, 0, -0.017),
                (1.404, 0.196, 0.114, 0, -0.017),
                (1.44, 0.158, 0.092, 0, -0.021),
                (1.475, 0.088, 0.078, 0, -0.022),
            ]
        ],
        18,
        0.016,
    )
    # Soft turned-up coat collar / lapel fold around neck
    orb(g, coat, (lean * 0.5, -0.016, 1.462), (0.118 * girth, 0.104, 0.042), 14)
    tube(
        g,
        skin,
        [(lean * 0.5, -0.017, 1.423), (hx, -0.042 + head_dy, 1.56 + head_dz)],
        [0.062, 0.052],
    )
    face(g, style, skin, hair, scarf if style % 3 else None, hx, head_dy, head_dz)
    if style % 3:
        orb(g, scarf, (lean * 0.5, -0.028, 1.462), (0.116, 0.110, 0.046), 14)
    else:
        # Layered hair fall behind shoulders (softer silhouette for style 9 by BACH poster)
        orb(g, hair, (hx, 0.040 + head_dy, 1.560 + head_dz), (0.084, 0.052, 0.118), 14)
        orb(g, hair, (hx - 0.012, 0.062 + head_dy, 1.468 + head_dz), (0.070, 0.040, 0.082), 12)
        orb(g, scarf, (lean * 0.5, -0.024, 1.468), (0.108, 0.102, 0.036), 14)
    tube(
        g,
        W.steel,
        [
            (contrapposto * 0.4, -0.128, hip),
            (0.005 + contrapposto * 0.25, -0.111, 1.11),
            (lean * 0.5, -0.149, 1.34),
            (lean * 0.5, -0.126, 1.431),
        ],
        [0.004] * 4,
        5,
    )
    if style % 2:
        # Matte woven canvas backpack: main compartment, front zip pocket, top loop & webbing straps
        px = contrapposto * 0.25
        orb(g, pack_mat, (px, 0.152, 1.175), (0.162, 0.108, 0.238), 16)
        orb(g, pack_mat, (px, 0.232, 1.075), (0.128, 0.058, 0.118), 14)
        g.box(W.steel, px, 0.268, 1.148, 0.175, 0.012, 0.010)
        g.box(W.steel, px, 0.228, 1.318, 0.195, 0.014, 0.010)
        tube(
            g,
            strap_mat,
            [(px - 0.042, 0.145, 1.395), (px, 0.155, 1.445), (px + 0.042, 0.145, 1.395)],
            [0.011, 0.012, 0.011],
            6,
        )
        for k in (-1, 1):
            tube(
                g,
                strap_mat,
                [
                    (px + 0.118 * k, -0.106, 1.14),
                    (px + 0.138 * k, -0.112, 1.39),
                    (px + 0.134 * k, 0.012, 1.452),
                    (px + 0.124 * k, 0.142, 1.26),
                ],
                [0.022, 0.024, 0.024, 0.020],
                8,
            )
            g.box(W.steel, px + 0.126 * k, -0.112, 1.18, 0.036, 0.018, 0.024)
    if style % 7 == 0:
        g.rod(W.steel, (0.234, -0.125, 1.05), (0.234, -0.125, 2.1), 0.012)
        for i in range(12):

            def tip(j, r):
                return (
                    0.234 + 0.57 * r * cos(tau * j / 12),
                    -0.125 + 0.57 * r * sin(tau * j / 12),
                    2.13 - 0.212 * r * r,
                )

            for l in range(3):
                g.face(
                    scarf,
                    tip(i, l / 3),
                    tip(i + 1, l / 3),
                    tip(i + 1, (l + 1) / 3),
                    tip(i, (l + 1) / 3),
                )
    if walking:
        parent = node("Walker")
        finish(g, "Coat", parent)
    for k in [-1, 1]:
        x = k * 0.172 * girth + lean * 0.5
        end = k * (0.224 * girth + 0.011)
        offset = 0.051 * sin(style * 1.72 + k)
        tube(
            g,
            coat,
            [
                (x * 0.8, -0.012, 1.389),
                (x, -0.014, 1.38),
                (x + k * 0.037, -0.004, 1.338),
                (end, 0.002, 1.263),
                (end + k * 0.013, offset, 1.125),
                (end + 0.012 * k, offset - 0.012, 1.091),
                (end, -0.061 + offset, 0.985),
                (end, -0.086 + offset, 0.931),
            ],
            [0.061, 0.072, 0.077, 0.068, 0.053, 0.058, 0.052, 0.043],
            12,
        )
        orb(g, skin, (end, -0.095 + offset, 0.89), (0.032, 0.046, 0.069), 10)
        if walking:
            arm = finish(g, "Sleeve", parent)
            for v in arm.data.vertices:
                v.co.z -= 1.4
            arm.location.z = 1.4
            animate(
                arm,
                "rotation_euler",
                [(i * 0.25, (-k * 0.25 * sin(i * pi / 2), 0, 0)) for i in range(361)],
            )
        s = 0 if walking else k * U(0.03, 0.188)
        tube(
            g,
            trousers,
            [
                (k * 0.081, 0, 0.922),
                (k * 0.09, -s * 0.2, 0.748),
                (k * 0.103, -s * 0.49 - 0.039, 0.525),
                (k * 0.108, -s * 0.57 - 0.032, 0.47),
                (k * 0.11, -s * 0.67, 0.338),
                (k * 0.119, -s, 0.142),
                (k * 0.119, -s, 0.08),
            ],
            [0.066, 0.076, 0.066, 0.067, 0.067, 0.052, 0.057],
            12,
        )
        orb(g, W.black, (k * 0.117, -s - 0.058, 0.059), (0.057, 0.133, 0.056), 10)
        if walking:
            leg = finish(g, "Stride", parent)
            for v in leg.data.vertices:
                v.co.z -= 0.89
            leg.location.z = 0.89
            animate(
                leg,
                "rotation_euler",
                [(i * 0.25, (k * 0.34 * sin(i * pi / 2), 0, 0)) for i in range(361)],
            )
    if walking:
        return parent
    ob = finish(g, "Pedestrian")
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    return me


def crowd():
    global tones, coat_mats, scarf_mats, hair_mats, trouser_mats, pack_mat, strap_mat
    global lips, eye_white, iris
    tones = [
        solid("Portrait " + str(i), c, 0.58, mode="skin")
        for i, c in enumerate(
            [
                (0.484, 0.192, 0.086),
                (0.202, 0.074, 0.042),
                (0.657, 0.351, 0.189),
                (0.32, 0.147, 0.072),
            ]
        )
    ]
    lips = {
        m: solid(f"Portrait lips {i}", c, 0.42)
        for i, (m, c) in enumerate(
            zip(tones, [(0.33, 0.092, 0.060), (0.135, 0.040, 0.031), (0.44, 0.150, 0.115), (0.21, 0.066, 0.048)])
        )
    }
    eye_white = solid("Portrait eye", (0.55, 0.52, 0.48), 0.16)
    iris = solid("Portrait iris", (0.022, 0.013, 0.009), 0.10)
    coat_mats = [
        solid("Crowd coat " + str(i), c, r, mode="cloth")
        for i, (c, r) in enumerate(
            [
                ((0.028, 0.030, 0.036), 0.86),
                ((0.082, 0.088, 0.098), 0.84),
                ((0.048, 0.086, 0.062), 0.85),
                ((0.095, 0.074, 0.058), 0.87),
                ((0.032, 0.052, 0.094), 0.85),
                ((0.145, 0.152, 0.165), 0.84),
                ((0.024, 0.024, 0.028), 0.88),
                ((0.195, 0.042, 0.038), 0.83),
                ((0.152, 0.104, 0.062), 0.86),
                ((0.265, 0.232, 0.192), 0.87),
                ((0.245, 0.175, 0.058), 0.84),
                ((0.044, 0.078, 0.076), 0.86),
            ]
        )
    ]
    scarf_mats = [
        solid("Crowd knit " + str(i), c, 0.89, mode="knit")
        for i, c in enumerate(
            [
                (0.46, 0.43, 0.39),
                (0.034, 0.036, 0.042),
                (0.24, 0.048, 0.044),
                (0.042, 0.068, 0.118),
                (0.18, 0.125, 0.078),
            ]
        )
    ]
    hair_mats = [
        solid("Crowd hair " + str(i), c, 0.72)
        for i, c in enumerate(
            [
                (0.092, 0.054, 0.030),
                (0.022, 0.020, 0.020),
                (0.052, 0.042, 0.036),
                (0.145, 0.088, 0.048),
            ]
        )
    ]
    trouser_mats = [
        solid("Crowd wool " + str(i), c, 0.87, mode="cloth")
        for i, c in enumerate(
            [
                (0.026, 0.028, 0.034),
                (0.068, 0.064, 0.060),
                (0.082, 0.098, 0.126),
                (0.032, 0.048, 0.082),
            ]
        )
    ]
    pack_mat = solid("Canvas pack", (0.032, 0.036, 0.044), 0.88, mode="knit")
    strap_mat = solid("Pack webbing", (0.018, 0.020, 0.024), 0.86, mode="knit")
    models = [pedestrian(i) for i in range(24)]
    pos = []
    rot = []
    scales = []
    index = []
    cells = set()

    def visitor(x, y, angle=None):
        cell = round(x), round(y)
        if cell in cells:
            return
        cells.add(cell)
        pos.append((x, y, GROUND))
        rot.append((0, 0, U(-pi, pi) if angle is None else angle))
        scales.append(U(0.91, 1.11))
        index.append(R.randrange(len(models)))

    for k in [-1, 1]:
        for i in range(590):
            y = U(56, 1340)
            if min(abs(y - v) for v in S.CROSS) < 12 or (k < 0 and 216 < y < 246):
                continue
            visitor(S.mid(y) + k * U(10.21, 12.96), y, choice([0, pi]) + U(-0.46, 0.46))
    for i in range(480):
        y = U(1019, 1158)
        visitor(U(288, 309), y)
    # Keep the queue beside the cart, clear of the customer's outline.
    # Orient the first two people toward the counter.
    for x, y, heading, style in [
        (260.16, 241.56, 1.3, 1),
        (260.19, 239.26, 2.77, 9),
        (260.48, 235.98, 2.95, 13),
        (260.99, 230.86, 3.38, 0),
        (261.38, 251, 0.51, 5),
    ]:
        visitor(x, y, heading)
        index[-1] = style
    scatter("Avenue • crowds", models, pos, rot, scales, index)
    for i, (y, s, t) in enumerate(
        [
            (77, 1, 13),
            (180, -1, 16),
            (256, -1, 21),
            (265, 1, 22),
            (286, -1, 25),
            (335, 1, 26),
            (640, 1, 37),
            (926, -1, 47),
            (1080, 1, 54),
            (1140, -1, 56),
        ]
    ):
        person = pedestrian(i + 2, True)
        person.rotation_euler.z = pi if i % 2 else 0
        sign = 1 if i % 2 else -1
        animate(
            person,
            "location",
            [
                (a, (S.mid(y) + s * 11.87, y + sign * (a - t) * 1.13, GROUND))
                for a in range(0, 91, 2)
            ],
        )


def flyby():
    root = node("Helicopter")
    g = Batch()
    orb(g, W.black, (0, 0, 0), (2.44, 1.052, 1.132), 24)
    orb(g, W.glass2, (0.64, 0, 0.24), (1.913, 1.066, 0.963), 24)
    orb(g, W.roof, (-0.641, 0, 1.04), (1.4, 0.789, 0.54), 16)
    for s in (-1, 1):
        tube(
            g,
            W.red,
            [
                (-2.2, s * 0.349, 0.273),
                (-0.8, s * 1.033, -0.373),
                (0.881, s * 0.924, -0.39),
                (2.27, s * 0.403, -0.2),
            ],
            [0.124, 0.126, 0.118, 0.053],
        )
        for x in (-1.22, 0.042, 1.29):
            g.rod(W.black, (x, s * 0.909, -0.43), (x, s * 0.96, 1.11), 0.063)
            g.rod(W.black, (x, s * 0.542, -0.713), (x, s * 1.131, -1.583), 0.072)
        tube(
            g,
            W.steel,
            [(-2, s * 1.14, -1.565), (1.7, s * 1.14, -1.565), (2.34, s * 1.14, -1.26)],
            [0.071] * 3,
        )
    g.rod(W.black, (-1.69, 0, 0.12), (-7.676, 0, 1.01), 0.61, 12, 0.163)
    g.rod(W.red, (-7.11, 0, 0.15), (-7.778, 0, 2.357), 0.3, 6, 0.16)
    g.rod(W.steel, (0, 0, 1), (0, 0, 1.929), 0.105)
    orb(g, W.tail, (-7.762, 0, 2.357), (0.119, 0.119, 0.113))
    orb(g, S.led, (2.299, 0, -0.214), (0.19, 0.132, 0.146))
    finish(g, "Airframe", root)
    # Bell 407 / AS350-class rotor speeds: ~408 RPM main (6.8 Hz), ~2160 RPM tail (36 Hz).
    for axis, center, radius, rate in [
        (2, (0, 0, 1.935), 5.87, 6.8),
        (1, (-7.49, -0.41, 1.18), 1.03, 36.0),
    ]:
        g.box(W.black, 0, 0, 0, radius * 2, 0.031 * radius, 0.014 * radius)
        g.box(
            W.black,
            0,
            0,
            0,
            0.032 * radius,
            radius * 2 if axis == 2 else 0.012 * radius,
            0.015 * radius if axis == 2 else 2 * radius,
        )
        rotor = finish(g, "Rotor", root, False)
        rotor.location = center
        animate(
            rotor,
            "rotation_euler",
            [
                (i, tuple(i * tau * rate if j == axis else 0 for j in range(3)))
                for i in range(11)
            ],
        )
    # Legal FAA NYC Class B transit altitude (~1,020 ft AGL, z = 325 m above vertical datum),
    # cruising clear of Midtown rooftops and the 57th St supertalls at ~42 m/s (~82 kt)
    # with physically nose-down forward-thrust pitch (-6 deg) and subtle air-pocket roll.
    animate(
        root,
        "location",
        [
            (
                t,
                (
                    267 + (t - 1.8) * 42.0,
                    1320.0 + 3.5 * t,
                    325.0 + 0.6 * math.sin(0.8 * t),
                ),
            )
            for t in range(11)
        ],
    )
    animate(
        root,
        "rotation_euler",
        [
            (
                t,
                (
                    -0.042 + 0.012 * math.sin(1.1 * t),
                    -0.105 + 0.008 * math.cos(0.9 * t),
                    0.083,
                ),
            )
            for t in range(11)
        ],
    )


def _avenue_wall_edges():
    """Ground-level building footprint edges, used to seat storefronts on the real wall plane."""
    import blocks

    edges = []
    for bid, year, rings, base, top, surface in blocks.load():
        if base > 16:
            continue
        ring = rings[0]
        for i, (x2, y2) in enumerate(ring):
            x1, y1 = ring[i - 1]
            if min(y1, y2) > 1430 or max(y1, y2) < 30:
                continue
            # _wall_x_at only accepts walls within 27 m of the avenue's centerline.
            if max(x1, x2) < S.mid(30) - 27 or min(x1, x2) > S.mid(1430) + 27:
                continue
            edges.append((x1, y1, x2, y2))
    return edges


def _wall_x_at(edges, y, k):
    """World X of the street-facing building wall on side k (-1 west, +1 east) at avenue Y."""
    ave = S.mid(y)
    best = None
    for x1, y1, x2, y2 in edges:
        if (y1 > y) != (y2 > y):
            xi = x1 + (x2 - x1) * (y - y1) / (y2 - y1)
            d = (ave - xi) if k == -1 else (xi - ave)
            # Ignore the roadway itself and anything set back behind the block interior.
            if 6.0 < d < 27.0 and (best is None or d < best):
                best = d
    if best is None:
        return None
    return ave - best if k == -1 else ave + best


def shops():
    g = Batch()
    lights = [
        solid("Shop interior " + str(i), c, 0.85, emit=e)
        for i, (c, e) in enumerate(
            [
                ((0.88, 0.56, 0.28), 0.20),
                ((0.52, 0.62, 0.74), 0.14),
                ((0.78, 0.64, 0.44), 0.18),
                ((0.28, 0.19, 0.13), 0.10),
            ]
        )
    ]
    bronze = solid("Storefront bronze", (0.095, 0.068, 0.044), 0.34, 0.68)
    bulkhead = solid("Storefront granite", (0.16, 0.155, 0.15), 0.52)
    pier_mats = [
        solid("Storefront limestone", (0.34, 0.30, 0.26), 0.78),
        solid("Storefront sandstone", (0.28, 0.22, 0.17), 0.80),
        solid("Storefront grey granite", (0.21, 0.205, 0.20), 0.58),
        solid("Storefront precast", (0.27, 0.265, 0.255), 0.74),
    ]
    awning_mats = [
        solid("Awning " + str(i), c, 0.88, mode="knit")
        for i, c in enumerate(
            [
                (0.032, 0.048, 0.092),
                (0.035, 0.078, 0.052),
                (0.185, 0.036, 0.034),
                (0.036, 0.036, 0.040),
                (0.115, 0.082, 0.054),
                (0.062, 0.068, 0.078),
            ]
        )
    ]
    # Authentic Midtown 7th Ave / W 57th St corridor retail identities
    tenants = [
        "TRATTORIA",
        "ESPRESSO BAR",
        "PATISSERIE",
        "PHARMACY",
        "GALLERY 57",
        "FINE WINES",
        "CARNEGIE BOOKS",
        "BISTRO 57",
        "OPTICAL",
        "TAILOR",
        "BAKERY",
        "FLORIST",
        "DELI & MARKET",
        "PARK CENTRAL",
        "CLEANERS",
    ]
    wall_edges = _avenue_wall_edges()
    # Storefront depth budget relative to the building wall plane:
    # rear faces embed ~0.42 m inside the wall, the front-most trim sits ~0.25 m proud.
    proud, embed = 0.25, 0.42
    d_front, d_rear = -0.37, 1.04  # old street-most trim / old surround rear, relative to x
    depth_scale = (proud + embed) / (d_rear - d_front)
    for k in [-1, 1]:
        for b_idx, (a, b) in enumerate(zip(S.CROSS, S.CROSS[1:])):
            if (
                (k == -1 and a == 211)
                or (k == 1 and 1010 <= a < 1170)
                or (k == -1 and 1170 <= a < 1330)
            ):
                continue
            start_y = a + (15 if a == 211 else 10)
            stop_y = b - (15 if b == 211 else 10)
            n = R.randint(4, 5)
            width = (stop_y - start_y) / n
            # Map Y along 7th Ave to realistic NYC street numbers (881/888 near W 57th St y~287)
            base_num = 880 + int(round((287 - a) / 80.0)) * 20
            if k == -1:
                base_num = base_num | 1  # Odd numbers on west side of 7th Ave
            else:
                base_num = base_num & ~1  # Even numbers on east side of 7th Ave
            for i in range(n):
                y = start_y + (i + 0.5) * width
                addr = str(max(700, base_num - i * 2))
                aw_mat = awning_mats[(b_idx * 5 + i + (1 if k > 0 else 0)) % len(awning_mats)]
                tenant = tenants[(b_idx * 7 + i * 3 + (2 if k > 0 else 0)) % len(tenants)]
                pier_mat = pier_mats[(b_idx * 3 + i + (1 if k > 0 else 0)) % len(pier_mats)]
                fascia_h = 18.55 + 0.18 * ((b_idx + i) % 3)
                # Seat this bay on the actual building wall at its Y span.
                samples = []
                for fy in (-0.42, -0.21, 0.0, 0.21, 0.42):
                    wx = _wall_x_at(wall_edges, y + fy * width, k)
                    if wx is not None:
                        samples.append(wx)
                if not samples:
                    for dy in range(2, 28, 2):
                        for yy in (y - dy, y + dy):
                            if not (start_y - 8 <= yy <= stop_y + 8):
                                continue
                            wx = _wall_x_at(wall_edges, yy, k)
                            if wx is not None:
                                samples.append(wx)
                        if samples:
                            break
                if samples:
                    samples.sort()
                    wall_x = samples[len(samples) // 2]
                else:
                    # No mapped footprint on this stretch: use the nominal building line.
                    wall_x = S.mid(y) + k * 15.24

                def q_of(d):
                    return -proud + (d - d_front) * depth_scale

                def wall_at(yy, fallback=wall_x):
                    wx = _wall_x_at(wall_edges, yy, k)
                    return fallback if wx is None else wx

                def px(d, yy=None, fallback=wall_x):
                    if yy is None:
                        yy = y
                    return wall_at(yy, fallback) + k * q_of(d)

                def wall_box(m, d, yy, z, w, length, h):
                    """Axis-depth storefront piece whose street/rear faces follow the local wall plane."""
                    qs, qr = q_of(d - w / 2), q_of(d + w / 2)
                    y0, y1 = yy - length / 2, yy + length / 2
                    steps = max(1, int(math.ceil(abs(length) / 0.75)))
                    z0, z1 = z - h / 2, z + h / 2
                    for s_i in range(steps):
                        ya = y0 + (y1 - y0) * s_i / steps
                        yb = y0 + (y1 - y0) * (s_i + 1) / steps
                        wa, wb = wall_at(ya), wall_at(yb)
                        sa, sb = wa + k * qs, wb + k * qs
                        ra, rb = wa + k * qr, wb + k * qr
                        # street face, rear face, top, bottom, ends
                        g.face(m, (sa, ya, z0), (sb, yb, z0), (sb, yb, z1), (sa, ya, z1))
                        g.face(m, (rb, yb, z0), (ra, ya, z0), (ra, ya, z1), (rb, yb, z1))
                        g.face(m, (sa, ya, z1), (sb, yb, z1), (rb, yb, z1), (ra, ya, z1))
                        g.face(m, (ra, ya, z0), (rb, yb, z0), (sb, yb, z0), (sa, ya, z0))
                        if s_i == 0:
                            g.face(m, (ra, ya, z0), (sa, ya, z0), (sa, ya, z1), (ra, ya, z1))
                        if s_i == steps - 1:
                            g.face(m, (sb, yb, z0), (rb, yb, z0), (rb, yb, z1), (sb, yb, z1))
                # Articulated per-tenant stone masonry surround, side piers & cornice (no continuous black bar)
                wall_box(pier_mat, 0.56, y, 17.45, 0.96, width - 0.04, 5.10)
                for edge in (-0.48, 0.48):
                    wall_box(pier_mat, -0.10, y + width * edge, 17.40, 0.36, 0.52, 4.95)
                wall_box(pier_mat, -0.16, y, fascia_h + 0.62, 0.42, width, 0.34)
                wall_box(bulkhead, -0.08, y, 15.26, 0.24, width - 0.56, 0.66)
                # Bronze storefront fascia cornice & upper transom bar
                wall_box(bronze, -0.16, y, fascia_h, 0.28, width - 0.42, 0.38)
                wall_box(bronze, -0.14, y, 17.78, 0.16, width - 0.48, 0.085)
                # Recessed entrance vestibule + double bronze-framed glass doors on one side
                door_y = y - width * 0.30
                wall_box(W.black, 0.28, door_y, 16.58, 0.56, 1.62, 3.30)
                wall_box(choice(lights), 0.46, door_y, 16.58, 0.08, 1.44, 3.00)
                for ds in (-0.36, 0.36):
                    wall_box(bronze, 0.18, door_y + ds, 16.18, 0.05, 0.06, 2.38)
                    wall_box(W.glass, 0.18, door_y + ds, 16.22, 0.02, 0.64, 2.15)
                    g.rod(
                        S.metal,
                        (px(0.12, door_y), door_y + ds * 0.22, 15.95),
                        (px(0.12, door_y), door_y + ds * 0.22, 16.42),
                        0.012,
                        6,
                    )
                # Display windows: softly lit recessed interior + physical glass + bronze mullions
                n_panes = 5
                disp_start = door_y + 0.92
                disp_len = max(1.8, (y + width * 0.48) - disp_start)
                pane_w = disp_len / n_panes
                for j in range(n_panes):
                    cy = disp_start + (j + 0.5) * pane_w
                    # Recessed warm/cool interior backing
                    wall_box(choice(lights), 0.18, cy, 16.92, 0.10, pane_w - 0.08, 2.68)
                    # Interior display shelf / merchandise silhouette
                    wall_box(
                        choice([W.wood, W.black, bulkhead]),
                        0.06,
                        cy,
                        15.92,
                        0.20,
                        pane_w - 0.16,
                        0.38,
                    )
                    # Exterior reflective storefront glazing
                    wall_box(W.glass, -0.06, cy, 16.94, 0.03, pane_w - 0.05, 2.72)
                    # Vertical bronze storefront mullion
                    wall_box(bronze, -0.11, cy - pane_w * 0.5, 16.94, 0.12, 0.065, 3.36)
                # Varied sloped matte canvas awnings (with gaps between tenants so masonry piers read clearly)
                if (b_idx + i) % 3 != 1:
                    ay0, ay1 = y - width * 0.41, y + width * 0.41
                    back0, back1 = px(-0.14, ay0), px(-0.14, ay1)
                    front0, front1 = back0 - k * 0.90, back1 - k * 0.90
                    g.face(
                        aw_mat,
                        (back0, ay0, fascia_h + 0.18),
                        (back1, ay1, fascia_h + 0.18),
                        (front1, ay1, fascia_h - 0.36),
                        (front0, ay0, fascia_h - 0.36),
                    )
                    g.face(
                        aw_mat,
                        (front0, ay0, fascia_h - 0.36),
                        (front1, ay1, fascia_h - 0.36),
                        (front1, ay1, fascia_h - 0.60),
                        (front0, ay0, fascia_h - 0.60),
                    )
                # Shaded downlights below the awning
                lamps = max(3, int(width / 2.2))
                lz = min(18.445, fascia_h - 0.22)  # clear of the sloping fabric
                for j in range(lamps):
                    ly = y + width * 0.76 * ((j + 0.5) / lamps - 0.5)
                    lx = px(-0.14, ly) - k * 0.45
                    g.box(bronze, lx, ly, lz, 0.13, 0.30, 0.05)
                    g.box(S.warm, lx, ly, lz - 0.03, 0.08, 0.22, 0.012)
                # Real 7th Ave street address plaque above entrance + clean tenant fascia lettering
                wall_box(bronze, -0.24, door_y, 18.12, 0.06, 0.72, 0.30)
                S.text(
                    addr,
                    px(-0.30, door_y) - k * 0.01,
                    door_y,
                    18.12,
                    0.18,
                    S.warm,
                    -k * pi / 2,
                )
                if i % 2 == 0:
                    S.text(
                        tenant,
                        px(-0.37) - k * 0.02,
                        y,
                        18.15,
                        0.26,
                        S.led,
                        -k * pi / 2,
                    )
    # Classic NYC cedar-stave rooftop water towers & brick mechanical bulkheads on 7th Ave towers
    cedar = solid("NYC water tower cedar", (0.21, 0.145, 0.098), 0.86, mode="wood")
    tank_roof = solid("Water tower cap", (0.11, 0.115, 0.12), 0.56, 0.45)
    for tx, ty, tz in [
        (298.5, 342.0, 39.1),
        (312.0, 316.0, 39.1),
        (298.0, 268.0, 75.6),
        (296.0, 240.0, 80.5),
        (242.0, 342.0, 71.2),
        (245.0, 316.0, 73.2),
    ]:
        # Concrete/brick mechanical penthouse bulkhead beside tank
        g.box(bulkhead, tx + 4.8, ty - 2.4, tz + 2.2, 6.2, 5.4, 4.4)
        # 4 steel trestle legs + cross-bracing platform
        for lx in (-1.35, 1.35):
            for ly in (-1.35, 1.35):
                g.rod(W.steel, (tx + lx, ty + ly, tz), (tx + lx * 0.85, ty + ly * 0.85, tz + 3.8), 0.11, 6)
        g.box(W.steel, tx, ty, tz + 3.85, 3.6, 3.6, 0.24)
        # Cedar stave barrel + steel hoops + conical roof
        g.rod(cedar, (tx, ty, tz + 3.95), (tx, ty, tz + 8.35), 1.85, 18)
        for hz in (4.5, 5.4, 6.4, 7.5):
            g.rod(W.iron, (tx, ty, tz + hz), (tx, ty, tz + hz + 0.08), 1.89, 18)
        g.rod(tank_roof, (tx, ty, tz + 8.35), (tx, ty, tz + 9.95), 2.02, 18, 0.08)
    g.done("Midtown storefronts, addresses & rooftop water towers")


def screen(label, c1, c2, w, h, p, angle, design):
    # Local -Y faces the viewer. Keep artwork on the LED surface.
    panel = node("LED • " + label, p)
    panel.rotation_euler.z = angle
    g = Batch()
    g.box(W.black, 0, 0.26, 0, w + 0.36, 0.66, h + 0.41)
    g.box(c1, 0, -0.1, 0, w, 0.08, h)
    for k in (-1, 1):
        g.box(W.steel, k * (w / 2 + 0.065), -0.12, 0, 0.097, 0.14, h + 0.2)
        g.box(W.black, 0, -0.09, k * (h / 2 + 0.065), w + 0.175, 0.29, 0.12)

    def disk(x, z, r, m, depth):
        for i in range(52):

            def a(j):
                return (x + r * cos(tau * j / 52), depth, z + r * sin(tau * j / 52))

            g.face(m, (x, depth, z), a(i), a(i + 1), (x, depth, z))

    size = min(w, h)
    if design % 4 == 0:
        disk(0.09 * w, 0.079 * h, 0.369 * size, c2, -0.149)
        disk(0.079 * w, 0.112 * h, 0.274 * size, c1, -0.152)
        disk(-0.111 * w, -0.037 * h, 0.151 * size, c2, -0.154)
    elif design % 4 == 1:
        for i in range(23):
            f = (i + 0.5) / 23 - 0.5
            z = h * (0.41 + 0.36 * sin(f * 6 + design))
            g.box(c2, w * f, -0.158, (z - h) * 0.5, w * 0.037, 0.012, z)
    elif design % 4 == 2:
        for i in range(5):
            z = (i * 0.131 - 0.37) * h
            g.face(
                c2,
                (-w * 0.5, -0.159, z),
                (0.5 * w, -0.159, z + h * 0.22),
                (0.5 * w, -0.159, z + h * 0.239),
                (-w * 0.5, -0.159, z + h * 0.019),
            )
    else:
        for k in [-1, 1]:
            disk(0.212 * w, k * h * 0.222, 0.179 * size, c2, -0.159)
            disk(-0.212 * w, k * h * 0.222, 0.179 * size, c2, -0.159)
    finish(g, "Digital signage", panel, False)
    S.text(
        label,
        0,
        -0.182,
        0,
        min(w / (len(label) * 0.74), h * 0.415),
        S.led,
        parent=panel,
    )
    if h > w * 0.85:
        S.text("N E W   Y O R K", 0, -0.187, -h * 0.368, 0.071 * w, S.led, parent=panel)
    if design % 3 == 0:
        g.box(c2, 0, 0, 0, 0.99 * w, 0.01, 0.007 * h)
        strip = finish(g, "Scan", panel, False)
        animate(
            strip,
            "location",
            [(i, (0, -0.17, 0.48 * h * (-1) ** i)) for i in range(60, 91)],
        )


def square():
    colors = [
        (0.82, 0.004, 0.046),
        (0.004, 0.11, 0.73),
        (0.049, 0.009, 0.097),
        (0.924, 0.252, 0.003),
        (0.004, 0.451, 0.56),
        (0.953, 0.009, 0.239),
        (0.216, 0.014, 0.657),
        (0.005, 0.007, 0.012),
        (0.007, 0.392, 0.136),
    ]
    led = [solid("Screen " + str(i), c, emit=1.62) for i, c in enumerate(colors)]
    # The north face of One Times Square and the stacked ribbon signs.
    g = Batch()
    g.box(W.black, 255, 1356, 66, 15, 2, 100)
    for i, (z, h, label) in enumerate(
        [(30, 17, "BROADWAY"), (48, 18, "NYC"), (77, 39, "ONE"), (106, 18, "TIMES")]
    ):
        screen(
            label,
            led[[1, 0, 2, 5][i]],
            led[[4, 3, 6, 0][i]],
            14.91,
            h,
            (255, 1354.63, z),
            0,
            i,
        )
    g.rod(W.steel, (255, 1363, 116), (255, 1363, 139), 0.33, 12)
    orb(g, S.led, (255, 1363, 132), (1.85,) * 3, 20)
    # Duffy Square. Steps face south, beyond a glass wall above the ticket booth.
    g.box(S.paver, 298.5, 1050, 14.813, 27, 64, 0.231)
    g.box(S.paver, 297.6, 1124, 14.813, 25, 66, 0.231)
    g.box(W.glass2, 296, 1026, 17.41, 12.4, 8.5, 5.08)
    g.box(led[0], 296, 1021.66, 18.42, 12.5, 0.139, 2.4)
    S.text("tkts", 296, 1021.49, 18.48, 2.381, S.led)
    for i in range(27):
        height = 5.1 - i * 0.187
        g.box(led[0], 296, 1030.3 + i * 0.502, GROUND + height / 2, 12.5, 0.507, height)
        g.box(W.red, 296, 1030.52 + i * 0.502, GROUND + height, 12.5, 0.067, 0.042)
    for x in (289.8, 296, 302.2):
        for j in range(0, 27, 2):
            z = GROUND + 5.1 - j * 0.187
            g.rod(
                S.metal,
                (x, 1030.3 + j * 0.502, z),
                (x, 1030.3 + j * 0.502, z + 0.92),
                0.047,
            )
        g.rod(S.metal, (x, 1030.3, GROUND + 6.02), (x, 1043.35, GROUND + 1.158), 0.064)
    for y in range(1022, 1162, 4):
        g.rod(S.metal, (285.33, y, 14.88), (285.33, y, 15.92), 0.152)
    g.done("Duffy Square • ticket booth and red steps")
    # Fronts are placed on opposite sides of the actual Broadway diagonal.
    sites = [
        (262, 971, 43, 1),
        (293, 969, 54, -1),
        (261.7, 1049, 58, 1),
        (320, 1044, 51, -1),
        (262, 1131, 55, 1),
        (310, 1130, 57, -1),
        (258.6, 1210, 54, 1),
        (290, 1208, 49, -1),
        (245.5, 1290, 54, 1),
        (291, 1288, 61, -1),
        (291, 1363, 53, -1),
    ]
    copy = [
        "STAGE",
        "88",
        "BROADWAY",
        "LIVE",
        "ECHO",
        "CITY",
        "45TH",
        "JAZZ",
        "WAVE",
        "NEW YORK",
        "METRO",
        "FRI / SAT",
        "NEON",
        "SHOWS",
        "NORTH",
        "VOLUME",
        "CIRCUIT",
        "STUDIO",
        "STEREO",
        "MIDNIGHT",
        "IN COLOR",
        "ON AIR",
        "UPTOWN",
        "THEATRE",
        "PRISM",
    ]
    for i, (x, y, width, k) in enumerate(sites):
        g.box(W.black, x - k * 1.51, y, 34, 2.12, width, 35)
        for floor in range(2 if i % 3 else 3):
            n = 2 if (i + floor) % 3 else 3
            if i == 7 and not floor:
                n = 1
            h = [13.21, 17.63, 10.48][floor]
            z = [27, 42.96, 57.801][floor]
            for j in range(n):
                b = R.randrange(len(led))
                fg = (b + choice([1, 2, 4, 5])) % len(led)
                label = copy[(i * 4 + floor * 3 + j) % len(copy)]
                screen(
                    label,
                    led[b],
                    led[fg],
                    width / n - 0.46,
                    h,
                    (x, y + (j - (n - 1) * 0.5) * width / n, z),
                    k * pi / 2,
                    i + floor + j,
                )
        if i % 2 == 0:
            screen(
                "LIVE" if i % 4 else "NYC",
                led[(i + 2) % 9],
                led[i % 9],
                11.46,
                30,
                (x - 6 * k, y - width / 2 - 0.49, 36),
                0,
                2 + i,
            )
        light(
            (x + k * 1.6, y, 31),
            (x + 18 * k, y, 16),
            10400,
            16,
            choice([(0.94, 0.033, 0.052), (0.024, 0.365, 0.9), (0.105, 0.314, 0.901)]),
        )
    g.done("Screen backing")
