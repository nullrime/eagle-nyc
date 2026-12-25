"""Tailored clothing and performance for the close pass on Seventh Avenue."""

from math import pi, cos, sin, tau, exp
import random
import numpy as np
from mathutils import Vector, Matrix
from vendor.bl import mesh, obj
import world as W
from world import Batch, solid
from action import GROUND, finish, orb, tube, node, animate
from blocks import layer
from flight import FOOD, GRAB
from timing import screen, FPS

ORIGIN = (262.68, 237.805, GROUND)
TURN = 0.46


def spline(points, steps=4):
    # Interpolate centre lines and garment profiles with one-sided end tangents.
    values = np.asarray(points, float)
    tangents = np.gradient(values, axis=0)
    for i, (a, b) in enumerate(zip(values, values[1:])):
        for j in range(steps):
            t = j / steps
            yield (
                a
                + (b - a) * t * t * (3 - 2 * t)
                + t * (1 - t) * ((1 - t) * tangents[i] - t * tangents[i + 1])
            )
    yield values[-1]


def piping(g, mat, points, r, n=8):
    data = list(
        spline([(*p, r if np.isscalar(r) else r[i]) for i, p in enumerate(points)], 3)
    )
    tube(
        g,
        mat,
        [tuple(row[:3]) for row in data],
        [max(0.00008, float(row[3])) for row in data],
        n,
    )


def ring_surface(g, mat, rows, open_edge=False):
    prev = None
    for ring in rows:
        if prev is not None:
            if open_edge:
                for a, b, c, d in zip(prev, prev[1:], ring[1:], ring):
                    g.face(mat, a, b, c, d)
            else:
                g.loft(mat, prev, ring)
        prev = ring


def tailormesh(g, mat, profile, warp=None, n=52, steps=4):
    def row(i, h, rx, ry, cx, cy):
        for j in range(n):
            angle = tau * j / n
            dr, dz = warp(angle, h) if warp else (0, 0)
            yield (cx + (rx + dr) * sin(angle), cy - (ry + dr) * cos(angle), h + dz)

    ring_surface(
        g, mat, [list(row(i, *v)) for i, v in enumerate(spline(profile, steps))]
    )


def shade_face(me, skin, verts):
    # Per-vertex colour follows the existing cheek, eyelid and lip surfaces.
    x, y, z = verts.T
    x = np.abs(x)

    def soft(a, b, v):
        t = np.clip((v - a) / (b - a), 0, 1)
        return t * t * (3 - 2 * t)

    def weight(x0, z0, w, h):
        return np.exp(-(((x - x0) / w) ** 2) - ((z - z0) / h) ** 2) * soft(
            -0.048, -0.074, y
        )

    rgba = np.ones((len(verts), 4), dtype=np.float32)
    rgba[:, :3] = [0.45, 0.221, 0.133]

    def blend(w, c):
        rgba[:, :3] += (np.array(c) - rgba[:, :3]) * w[:, None]

    blend(0.38 * weight(0.049, -0.021, 0.028, 0.021), (0.58, 0.142, 0.08))
    blend(0.52 * weight(0.034, 0.009, 0.023, 0.013), (0.158, 0.048, 0.025))
    blend(0.65 * weight(0.014, -0.034, 0.009, 0.004), (0.098, 0.021, 0.01))
    lip = (
        soft(0.008, 0.003, abs(z + 0.057 + 0.002 * np.cos(180 * x)))
        * soft(0.031, 0.022, x)
        * soft(-0.088, -0.099, y)
    )
    blend(lip, (0.315, 0.079, 0.055))
    # Shadow of the beard between individual hairs.
    line = -0.078 + 0.048 * soft(0.028, 0.073, x)
    beard = (
        soft(line + 0.009, line - 0.014, z)
        * soft(0.034, -0.02, y)
        * soft(-0.132, -0.104, z)
    )
    beard = np.maximum(
        beard,
        soft(0.071, 0.077, x)
        * soft(-0.065, -0.028, y)
        * soft(0.024, -0.023, y)
        * soft(0.048, 0.017, z),
    )
    moustache = (
        soft(0.007, 0.003, abs(z + 0.044 + 0.006 * (x / 0.026) ** 2))
        * soft(0.032, 0.024, x)
        * soft(-0.088, -0.099, y)
    )
    amount = (
        np.clip(beard + 0.86 * moustache, 0, 1)
        * (1 - lip)
        * soft(0.082, 0.071, x)
        * soft(0.003, -0.026, y)
    )
    blend(amount * 0.89, (0.04, 0.016, 0.009))
    attr = me.color_attributes.new(
        name="Complexion", type="FLOAT_COLOR", domain="POINT"
    )
    attr.data.foreach_set("color", rgba.ravel())
    nt = W.M[skin].node_tree
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    color = nt.nodes.new("ShaderNodeVertexColor")
    color.layer_name = "Complexion"
    nt.links.new(color.outputs[0], bs.inputs["Base Color"])
    return amount


def portrait(head):
    g = Batch()
    skin = solid("Portrait • complexion", (0.44, 0.19, 0.115), 0.5, mode="skin")
    hair = solid("Umber hair", (0.029, 0.011, 0.006), 0.57, mode="plume")
    lighter = solid("Whiskers", (0.081, 0.036, 0.014), 0.61)
    sclera = solid("Eye whites", (0.52, 0.46, 0.39), 0.25)
    iris = solid("Dark hazel", (0.067, 0.029, 0.009), 0.21)
    pupil = solid("Pupil", (0.003, 0.002, 0.001), 0.12)
    gleam = solid("Catchlight", (0.9, 0.89, 0.76), 0.2, emit=0.8)
    rust = solid("Wool • paprika", (0.43, 0.079, 0.012), 0.76, mode="plume")
    rib = solid("Knit rib", (0.224, 0.037, 0.006), 0.8, mode="plume")
    raw, quads = layer("portrait")
    x, y, z = np.asarray(raw).T
    v = np.column_stack([x * 0.112, -(z - 0.53) * 0.102, (y - 7.15) * 0.107])
    # Broader jaw and stronger brow with an asymmetric nose bridge.
    v[:, 0] *= 1 + 0.088 * np.exp(-(((v[:, 2] + 0.073) / 0.034) ** 2))
    v[:, 1] -= (
        0.0042
        * np.exp(-(((v[:, 2] - 0.026) / 0.013) ** 2))
        * np.clip((-v[:, 1] - 0.057) / 0.034, 0, 1)
    )
    v[:, 0] += (
        0.0019
        * np.exp(-(((v[:, 2] + 0.021) / 0.019) ** 2))
        * np.clip((-v[:, 1] - 0.102) / 0.012, 0, 1)
    )
    # Tuck the cropped neck edge inside the shirt and leave the chin intact.
    fall = np.clip((-0.109 - v[:, 2]) / 0.035, 0, 1) * np.clip(
        (v[:, 1] + 0.067) / 0.04, 0, 1
    )
    v[:, 0] *= 1 - 0.76 * fall
    v[:, 1] *= 1 - 0.92 * fall
    me = mesh("Portrait", v, quads, mat=W.M[skin])
    face = obj(me)
    face.parent = head
    amount = shade_face(me, skin, v)
    sub = face.modifiers.new("Cheek contours", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    # Open the jaw as the bird swoops in. Lower lip vertices follow the jaw.
    face.shape_key_add(name="Rest")
    surprise = face.shape_key_add(name="Startle")
    xyz = v.copy()
    mask = (
        np.clip((-0.055 - v[:, 2]) / 0.006, 0, 1)
        * np.clip((v[:, 2] + 0.145) / 0.037, 0, 1)
        * np.clip((-0.012 - v[:, 1]) / 0.065, 0, 1)
    )
    xyz[:, 2] -= 0.012 * mask
    xyz[:, 1] += 0.003 * mask
    surprise.data.foreach_set("co", xyz.astype(np.float32).ravel())
    for t, value in [
        (14.26, 0),
        (14.78, 0.42),
        (15.12, 0.97),
        (15.55, 0.86),
        (16.4, 0.2),
    ]:
        surprise.value = value
        surprise.keyframe_insert("value", frame=screen(t) * FPS + 1)
    orb(g, pupil, (0, -0.076, -0.061), (0.035, 0.011, 0.021), 20)
    # Isolated short tapered hairs follow actual chin and cheek normals.
    rng = random.Random(6262)
    for f in me.polygons:
        weight = amount[list(f.vertices)].mean()
        if weight < 0.28 or f.normal.y > 0.16:
            continue
        vs = [Vector(v[j]) for j in f.vertices]
        count = min(34, int(1.6e6 * f.area * weight + 0.7))
        for _ in range(count):
            u = rng.random()
            k = rng.random()
            root = vs[0].lerp(vs[1], u).lerp(vs[3].lerp(vs[2], u), k)
            if root.z < -0.118:
                continue
            end = (
                root
                + f.normal * rng.uniform(0.0015, 0.004)
                + Vector((0.056 * root.x, 0, -rng.uniform(0.002, 0.006)))
            )
            g.rod(
                hair if rng.random() < 0.78 else lighter,
                root - f.normal * 0.0007,
                end,
                0.00031,
                4,
                0.00005,
            )
    for k in (-1, 1):
        cx = 0.036 * k
        orb(g, sclera, (cx, -0.0744, 0.0143), (0.0153, 0.0152, 0.0152), 28)
        orb(g, iris, (cx, -0.0893, 0.0148), (0.0057, 0.00109, 0.0059), 24)
        orb(g, pupil, (cx, -0.0902, 0.0148), (0.0032, 0.00066, 0.00323), 20)
        orb(g, gleam, (cx + 0.0021, -0.0909, 0.0171), (0.00083, 0.00047, 0.00078), 10)
        piping(
            g,
            hair,
            [
                (k * x, y, z)
                for x, y, z in [
                    (0.014, -0.102, 0.027),
                    (0.024, -0.101, 0.031),
                    (0.037, -0.097, 0.033),
                    (0.049, -0.09, 0.032),
                    (0.061, -0.081, 0.027),
                ]
            ],
            [0.001, 0.0035, 0.0031, 0.0026, 0.00027],
        )
        piping(
            g,
            hair,
            [
                (k * 0.076, -0.039, 0.061),
                (k * 0.077, -0.036, 0.022),
                (k * 0.076, -0.04, -0.011),
                (k * 0.071, -0.042, -0.033),
            ],
            [0.01, 0.009, 0.006, 0.003],
        )
        # Crease of the upper eyelid, outer lashes and a shadow below the eye.
        piping(
            g,
            hair,
            [
                (k * x, y, z)
                for x, y, z in [
                    (0.022, -0.091, 0.014),
                    (0.029, -0.0904, 0.0184),
                    (0.036, -0.0893, 0.0192),
                    (0.044, -0.087, 0.0185),
                    (0.05, -0.084, 0.0147),
                ]
            ],
            [0.0002, 0.00061, 0.00085, 0.00091, 0.00026],
            6,
        )
    finish(g, "Eyes, brows and stubble", head)

    def knit(a, h):
        return (
            (0.00045 * sin(a * 82) + 0.00068 * sin(a * 9 + h * 36))
            * min(1, (0.164 - h) * 28),
            (-0.006 * cos(a) + 0.002 * sin(3 * a)) * min(1, (0.164 - h) * 25),
        )

    tailormesh(
        g,
        rust,
        [
            (0.052, 0.085, 0.109, 0, 0),
            (0.088, 0.09, 0.11, 0, 0),
            (0.122, 0.078, 0.099, 0, 0.009),
            (0.148, 0.058, 0.068, -0.003, 0.017),
            (0.16, 0.031, 0.034, -0.009, 0.018),
            (0.164, 0.001, 0.001, -0.012, 0.013),
        ],
        knit,
        192,
    )
    tailormesh(
        g,
        rib,
        [
            (0.044, 0.088, 0.11, 0, 0),
            (0.047, 0.094, 0.116, 0, 0),
            (0.083, 0.093, 0.113, 0, 0),
            (0.086, 0.09, 0.109, 0, 0),
        ],
        knit,
        192,
    )
    for i in range(112):
        a = tau * i / 112
        z = knit(a, 0)[1]
        g.rod(
            rust,
            (0.0945 * sin(a), -0.1168 * cos(a), 0.047 + z),
            (0.0936 * sin(a), -0.1138 * cos(a), 0.082 + z),
            0.00158,
            6,
        )
    finish(g, "Folded knit cap", head)


def jeans(root, denim, thread):
    g = Batch()
    calf = solid("Washed denim", (0.037, 0.063, 0.098), 0.81, mode="plume")
    for k in (-1, 1):
        lead = k == 1
        x, y = (0.172, -0.127) if lead else (-0.154, 0.128)

        def crease(a, z):
            b = z + 0.013 * sin(2 * a) + 0.027 * k * cos(a)
            calf_fold = exp(-(((b - 0.46) / 0.089) ** 2))
            hem = exp(-(((b - 0.174) / 0.069) ** 2))
            return (
                0.0036 * sin(5 * a + 11 * z)
                + (0.008 * calf_fold + 0.011 * hem)
                * sin(b * 103 + 0.84 * sin(a * 3 + z * 28)),
                0.004 * sin(3 * a + z * 12),
            )

        leg = [
            (0.103, 0.070, 0.087, x, y - 0.007),
            (0.126, 0.075, 0.089, x, y - 0.004),
            (0.144, 0.077, 0.089, x, y - 0.003),
            (0.182, 0.069, 0.069, x * 0.99, y),
            (0.235, 0.066, 0.071, x * 0.962, y),
            (0.325, 0.068, 0.074, x * 0.95, y - 0.009),
            (0.425, 0.063, 0.076, x * 0.93, 0.8 * y - 0.035),
            (0.48, 0.068, 0.078, x * 0.88, 0.77 * y - 0.058),
            (0.514, 0.071, 0.085, x * 0.845, 0.75 * y - 0.055),
            (0.574, 0.075, 0.089, x * 0.82, 0.64 * y - 0.026),
            (0.687, 0.085, 0.098, x * 0.72, 0.41 * y - 0.014),
            (0.784, 0.096, 0.112, 0.103 * k, 0.26 * y),
            (0.862, 0.091, 0.100, 0.092 * k, 0.11 * y + 0.012),
            (0.967, 0.067, 0.075, 0.075 * k, 0.018),
        ]
        tailormesh(g, calf if lead else denim, leg, crease, 40, 4)
        piping(
            g, thread, [(px + k * rx, py, z) for z, rx, ry, px, py in leg], 0.0021, 5
        )
        shoe = node("Boot", (x, y, 0), root)
        shoe.rotation_euler.z = k * 0.18
        leather = solid("Oiled suede", (0.144, 0.055, 0.022), 0.54, mode="plume")
        laces = solid("Laces", (0.26, 0.163, 0.072), 0.7)
        sole = solid("Welt", (0.06, 0.029, 0.012), 0.68)
        b = Batch()
        for mat, z in [(W.black, 0.006), (sole, 0.021)]:
            tailormesh(
                b,
                mat,
                [
                    (z, 0.064, 0.148, 0, -0.061),
                    (z + 0.006, 0.068, 0.156, 0, -0.061),
                    (z + 0.016, 0.068, 0.154, 0, -0.061),
                ],
                n=32,
            )
        tailormesh(
            b,
            leather,
            [
                (0.033, 0.066, 0.153, 0, -0.061),
                (0.065, 0.065, 0.146, 0, -0.058),
                (0.087, 0.062, 0.107, 0, -0.027),
                (0.124, 0.054, 0.068, 0, -0.001),
                (0.172, 0.05, 0.058, 0, 0.005),
            ],
            n=36,
        )
        for i in range(5):
            z = 0.087 + i * 0.012
            y = -0.131 + i * 0.012
            for sign in (-1, 1):
                b.rod(
                    laces,
                    (sign * 0.031, y, z),
                    (-sign * 0.032, y + 0.012, z + 0.012),
                    0.0025,
                )
        finish(b, "Leather and laces", shoe)
    tailormesh(
        g,
        denim,
        [
            (0.78, 0.094, 0.086, 0, 0),
            (0.845, 0.175, 0.128, 0, 0.014),
            (0.928, 0.149, 0.106, 0, 0.01),
            (0.985, 0.126, 0.09, 0, 0.014),
        ],
    )
    finish(g, "Washed denim and seams", root)


def jacket(upper, cloth, edge, thread):
    g = Batch()
    neck = solid("Neck", (0.36, 0.159, 0.087), 0.58, mode="skin")
    body = solid("Oatmeal shirt", (0.52, 0.434, 0.312), 0.76, mode="plume")

    def fold(a, z):
        main = (
            sin(9 * a + 3 * z)
            + 0.61 * sin(14 * a - 8 * z)
            + 0.26 * cos(17 * a + 19 * z)
        )
        cross = z + 0.044 * cos(a * 3 - z * 1.6) + 0.012 * sin(a * 9 + z * 3)
        return (
            0.0034 * main
            + 0.0067 * sin(cross * 55) * exp(-(((z - 1.023) / 0.164) ** 2)),
            0.004 * sin(6 * a + z * 4.4),
        )

    tailormesh(
        g,
        neck,
        [
            (1.403, 0.093, 0.092, 0, -0.004),
            (1.485, 0.073, 0.072, -0.009, -0.007),
            (1.567, 0.059, 0.059, -0.014, -0.002),
            (1.608, 0.062, 0.069, -0.014, -0.016),
        ],
    )
    tailormesh(
        g,
        body,
        [
            (0.873, 0.164, 0.125, 0, -0.008),
            (0.902, 0.173, 0.139, 0, -0.004),
            (0.969, 0.161, 0.132, 0, -0.003),
            (1.058, 0.151, 0.117, -0.002, 0),
            (1.153, 0.144, 0.111, -0.004, -0.007),
            (1.27, 0.166, 0.123, -0.008, -0.011),
            (1.367, 0.182, 0.121, -0.011, -0.012),
            (1.423, 0.176, 0.107, -0.013, -0.012),
            (1.472, 0.093, 0.084, -0.014, -0.005),
        ],
        fold,
    )
    tailormesh(
        g,
        body,
        [
            (1.456, 0.117, 0.094, -0.014, -0.009),
            (1.482, 0.091, 0.077, -0.014, -0.005),
            (1.491, 0.073, 0.071, -0.014, -0.006),
        ],
        n=44,
    )
    # Open, lined front with independent panels and a dropped shoulder seam.
    profile = [
        (0.843, 0.196, 0.154, 0.01, 0, 0.54),
        (0.878, 0.198, 0.155, 0.007, -0.002, 0.53),
        (0.963, 0.184, 0.146, 0.006, 0.003, 0.48),
        (1.025, 0.18, 0.146, 0.002, 0.003, 0.385),
        (1.114, 0.167, 0.143, 0, -0.001, 0.323),
        (1.24, 0.185, 0.15, -0.005, -0.004, 0.288),
        (1.347, 0.21, 0.152, -0.013, -0.008, 0.324),
        (1.397, 0.208, 0.139, -0.016, -0.009, 0.357),
        (1.439, 0.187, 0.116, -0.014, -0.009, 0.397),
        (1.47, 0.137, 0.098, -0.013, -0.006, 0.671),
        (1.484, 0.101, 0.085, -0.013, -0.009, 0.942),
    ]

    def shape(row, a, extra=0):
        z, w, d, x, y, _ = row
        dr, dz = fold(a, z)
        dr += extra + 0.003 * sin(5 * a + z * 9)
        return (
            x + (w + dr) * sin(a),
            y - (d + dr) * cos(a),
            z + dz - 0.017 * sin(a) + 0.008 * cos(2 * a),
        )

    rows = list(spline(profile, 6))

    def angle(row, u):
        gap = row[-1]
        return gap + u * (tau - 2 * gap) + 0.056 * sin(6 * row[0])

    def panel(u, v=0.0):
        return [shape(row, angle(row, u), v) for row in rows]

    ring_surface(
        g,
        cloth,
        [[shape(row, angle(row, i / 80)) for i in range(81)] for row in rows],
        True,
    )
    for k in [0, 1]:
        sign = 1 if k == 0 else -1
        trim = [panel(k + 0.027 * sign * i / 4, 0.0032) for i in range(5)]
        ring_surface(g, edge, list(zip(*trim)), True)
        for offset in (0.004, 0.025):
            tube(g, thread, panel(k + offset * sign, 0.005), [0.0012] * len(rows), 6)
        for idx in range(3, len(rows) - 5, 8):
            x, y, z = trim[2][idx]
            orb(g, W.steel, (x, y - 0.004, z), (0.0065, 0.003, 0.0065), 10)

        # Chambray collar turns back from the neckline.
        def mirror(pts):
            return [(x * sign - 0.014, y, z - 0.011 * sign) for x, y, z in pts]

        collar = [
            mirror(
                [(0.057, -0.138, 1.311), (0.083, -0.151, 1.322), (0.122, -0.138, 1.338)]
            ),
            mirror(
                [(0.049, -0.152, 1.382), (0.091, -0.157, 1.383), (0.153, -0.118, 1.41)]
            ),
            mirror(
                [(0.061, -0.118, 1.458), (0.096, -0.128, 1.448), (0.135, -0.084, 1.468)]
            ),
            mirror(
                [(0.065, -0.076, 1.496), (0.093, -0.082, 1.493), (0.112, -0.057, 1.49)]
            ),
        ]
        ring_surface(g, edge, collar, True)
        piping(g, thread, [r[-1] for r in collar], 0.002)
        piping(
            g,
            edge,
            mirror(
                [(0.099, -0.139, 0.948), (0.131, -0.109, 1.015), (0.158, -0.074, 1.071)]
            ),
            0.009,
            10,
        )
        if k == 1:
            pocket = []
            for row in rows[23:38]:
                pocket.append(
                    [
                        shape(row, angle(row, 1 - u), 0.005)
                        for u in np.linspace(0.024, 0.121, 13)
                    ]
                )
            ring_surface(g, cloth, pocket, True)
            for path in [
                pocket[0],
                pocket[-1],
                [r[0] for r in pocket],
                [r[-1] for r in pocket],
            ]:
                tube(g, thread, path, [0.0011] * len(path), 6)
            flap = [
                [
                    (x, y - 0.005, z - 0.009 * sin(j * pi / 12))
                    for j, (x, y, z) in enumerate(r)
                ]
                for r in pocket[-5:]
            ]
            ring_surface(g, edge, flap, True)
            orb(g, W.steel, flap[1][6], (0.007, 0.005, 0.007), 12)
    for i in (0, 1, 6, 36):
        row = rows[i]
        p = [shape(row, angle(row, j / 70), 0.003) for j in range(71)]
        tube(g, edge if not i else thread, p, [0.004 if not i else 0.0013] * len(p), 6)
    finish(g, "Canvas jacket over cotton jersey", upper)


def sleeve(upper, path, cloth, edge, thread):
    g = Batch()
    points = list(spline(path, 5))
    ring = []
    tangent = None
    for i, row in enumerate(points):
        p = Vector(row[:3])
        axis = (
            Vector(points[min(i + 1, len(points) - 1)][:3])
            - Vector(points[max(i - 1, 0)][:3])
        ).normalized()
        if tangent is None:
            tangent = axis.orthogonal().normalized()
        tangent = (tangent - axis * tangent.dot(axis)).normalized()
        bit = axis.cross(tangent)
        u = i / (len(points) - 1)
        section = []
        for j in range(44):
            a = tau * j / 44
            crease = exp(-(((u - 0.532) / 0.193) ** 2)) + 0.55 * exp(
                -(((u - 0.837) / 0.068) ** 2)
            )
            v = u + 0.025 * sin(2 * a + u * 5) + 0.011 * cos(5 * a + u * 3)
            r = (
                float(row[3])
                + 0.0023 * sin(7 * a + 4 * u)
                + 0.0074 * crease * sin(v * 82)
                + 0.0017 * cos(v * 67 + a * 3)
            )
            section.append(tuple(p + r * (tangent * cos(a) + bit * sin(a) * 0.965)))
        ring.append(section)
    ring_surface(g, cloth, ring[:-5])
    ring_surface(g, edge, ring[-6:])
    for sec in (ring[-6], ring[-2]):
        tube(g, thread, sec + sec[:1], [0.0014] * (len(sec) + 1), 6)
    tube(g, edge, [r[4] for r in ring], [0.0024] * len(ring), 6)
    finish(g, "Turned cuff and articulated sleeve", upper)


def palm(upper, wrist):
    g = Batch()
    skin = solid("Hand", (0.432, 0.188, 0.107), 0.49, mode="skin")
    nail = solid("Nails", (0.606, 0.316, 0.207), 0.37)
    hand = node("Bend wrist", wrist, upper)
    orb(g, skin, (0.032, -0.062, 0.031), (0.047, 0.079, 0.031), 24)
    piping(
        g,
        skin,
        [(-0.007, 0.03, -0.005), (0.002, 0, 0.009), (0.017, -0.037, 0.021)],
        [0.034, 0.036, 0.035],
        20,
    )
    # Each fingertip hooks over the near lip of the cardboard boat.
    for i in range(4):
        x = -0.009 + 0.023 * i
        length = (0.145, 0.162, 0.169, 0.158)[i]
        points = [
            (x + 0.006, -0.086, 0.034),
            (x + 0.012, -0.123, 0.046),
            (x + 0.018, -length, 0.06),
            (x + 0.023, -length - 0.009, 0.078),
            (x + 0.024, -length - 0.005, 0.093),
            (x + 0.023, -length + 0.005, 0.098),
        ]
        piping(g, skin, points, [0.0135, 0.012, 0.0112, 0.0103, 0.009, 0.0054], 12)
        orb(g, nail, (x + 0.024, -length - 0.012, 0.09), (0.0058, 0.0018, 0.0068), 12)
    piping(
        g,
        skin,
        [
            (0.058, -0.026, 0.018),
            (0.09, -0.057, 0.05),
            (0.106, -0.076, 0.071),
            (0.118, -0.099, 0.088),
        ],
        [0.024, 0.018, 0.014, 0.009],
        14,
    )
    finish(g, "Fingers and thumb", hand)
    animate(
        hand,
        "rotation_euler",
        [
            (GRAB, (0, 0, 0)),
            (15.34, (-0.31, -0.06, 0.116)),
            (15.7, (0.105, 0.075, 0.19)),
        ],
    )


def man():
    # Coordinates are local to the planted feet. Rotate the torso about
    # the hip line after contact, keeping both boots on the pavement.
    root = node("Lunch break", ORIGIN)
    root.rotation_euler.z = TURN
    waist = node("Weight transfer", (0, 0, 0.973), root)
    upper = node("Shoulders", (0, 0, -0.973), waist)
    head = node("Follow the bird", (-0.014, -0.044, 1.634), upper)
    denim = solid("Blue jeans", (0.026, 0.05, 0.077), 0.73, mode="plume")
    cloth = solid("Midnight canvas", (0.032, 0.068, 0.096), 0.72, mode="plume")
    edge = solid("Faded indigo", (0.061, 0.108, 0.142), 0.69, mode="plume")
    thread = solid("Cotton thread", (0.119, 0.116, 0.093), 0.66)
    portrait(head)
    jeans(root, denim, thread)
    jacket(upper, cloth, edge, thread)
    # Relaxed arm, hand tucked into the side pocket.
    sleeve(
        upper,
        [
            (-0.129, -0.013, 1.39, 0.034),
            (-0.172, -0.008, 1.388, 0.068),
            (-0.206, 0.001, 1.361, 0.084),
            (-0.231, 0.012, 1.297, 0.079),
            (-0.249, 0.025, 1.18, 0.069),
            (-0.259, 0.023, 1.123, 0.063),
            (-0.249, 0.003, 1.077, 0.071),
            (-0.21, -0.055, 1.029, 0.064),
            (-0.17, -0.097, 0.996, 0.053),
            (-0.141, -0.118, 0.972, 0.046),
            (-0.115, -0.12, 0.956, 0.042),
        ],
        cloth,
        edge,
        thread,
    )
    food = Matrix.Rotation(-TURN, 3, "Z") @ (Vector(FOOD) - Vector(ORIGIN))
    wrist = food + Vector((-0.058, 0.101, -0.104))
    sleeve(
        upper,
        [
            (0.124, -0.026, 1.397, 0.054),
            (0.159, -0.037, 1.383, 0.071),
            (0.193, -0.061, 1.344, 0.081),
            (0.213, -0.087, 1.294, 0.078),
            (0.232, -0.114, 1.206, 0.072),
            (0.247, -0.155, 1.127, 0.067),
            (0.254, -0.198, 1.117, 0.073),
            (0.266, -0.261, 1.125, 0.074),
            (0.295, -0.332, 1.168, 0.06),
            (*tuple(wrist + Vector((-0.011, 0.044, -0.017))), 0.052),
            (*tuple(wrist), 0.048),
        ],
        cloth,
        edge,
        thread,
    )
    palm(upper, wrist)
    animate(
        waist,
        "rotation_euler",
        [
            (12, (0.035, -0.042, -0.067)),
            (13.95, (0.026, -0.036, -0.018)),
            (14.63, (0.011, -0.016, 0)),
            (14.98, (0, 0, 0)),
            (GRAB, (0, 0, 0)),
            (15.48, (-0.097, -0.128, 0.168)),
            (15.88, (-0.068, -0.095, 0.421)),
            (16.52, (0, -0.073, 0.361)),
        ],
    )
    animate(
        head,
        "rotation_euler",
        [
            (12, (0.238, 0.01, 0.398)),
            (13.88, (0.276, 0.065, 0.315)),
            (14.35, (-0.043, -0.021, -0.251)),
            (14.84, (-0.061, -0.046, -0.154)),
            (15.08, (-0.062, -0.019, -0.058)),
            (15.27, (-0.036, 0.061, 0.55)),
            (15.63, (-0.169, 0.05, 1.129)),
            (16.11, (-0.247, 0.01, 1.218)),
        ],
    )
