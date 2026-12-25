"""Street life, signs, vehicle animation and practical lights."""

import bpy, random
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
    light((263, 234.5, 19), (262.65, 238, 16), 360, 3.2, (1, 0.79, 0.55))
    light((261.95, 239, 17.4), (262.7, 237, 16.3), 100, 1.4, (1, 0.49, 0.21))
    for y in range(85, 1390, 75):
        light((274, y, 46), (274, y, 15), 29000, 38, (0.71, 0.82, 1))


def pedestrian(style, walking=False):
    g = Batch()
    coat = [
        W.black,
        W.iron,
        S.green,
        W.roof,
        S.navy,
        W.steel,
        W.black,
        S.red,
        W.wood,
        W.concrete,
        S.yellow,
        S.green,
    ][style % 12]
    scarf = choice([W.paint, W.black, W.red, S.navy, W.wood])
    hair = choice([W.wood, W.black, W.iron, W.roof])
    skin = choice(tones)
    trousers = choice([W.black, W.roof, W.steel, S.navy])
    hip = U(0.79, 0.92)
    girth = (0.86, 1, 0.92, 1.08, 0.96)[style % 5]
    lean = 0.021 * sin(style * 2.7)
    body(
        g,
        coat,
        [
            (h, rx * girth, ry, x + lean * (h - 0.93), y)
            for h, rx, ry, x, y in [
                (hip - 0.065, 0.166, 0.095, 0, 0),
                (hip - 0.05, 0.195, 0.126, 0, 0),
                (0.94, 0.182, 0.128, 0, 0.002),
                (1.095, 0.158, 0.115, 0, 0.004),
                (1.245, 0.181, 0.126, 0, -0.013),
                (1.35, 0.203, 0.13, 0, -0.017),
                (1.404, 0.198, 0.115, 0, -0.017),
                (1.44, 0.162, 0.09, 0, -0.021),
                (1.475, 0.081, 0.072, 0, -0.022),
            ]
        ],
        18,
        0.014,
    )
    tube(
        g,
        skin,
        [(lean * 0.5, -0.017, 1.423), (lean * 0.5, -0.042, 1.56)],
        [0.065, 0.054],
    )
    orb(g, skin, (lean * 0.5, -0.048, 1.596), (0.079, 0.097, 0.113), 14)
    orb(g, skin, (lean * 0.5, -0.074, 1.551), (0.058, 0.071, 0.071), 12)
    orb(g, hair, (lean * 0.5, -0.019, 1.642), (0.085, 0.102, 0.091), 14)
    orb(g, skin, (lean * 0.5, -0.145, 1.579), (0.014, 0.017, 0.017), 8)
    for k in (-1, 1):
        orb(g, hair, (lean * 0.5 + k * 0.033, -0.139, 1.604), (0.014, 0.005, 0.005), 8)
    if style % 3:
        orb(g, scarf, (lean * 0.5, -0.032, 1.685), (0.092, 0.114, 0.066), 14)
        orb(g, scarf, (lean * 0.5, -0.028, 1.46), (0.112, 0.108, 0.043), 14)
    else:
        orb(g, hair, (lean * 0.5, 0.037, 1.541), (0.091, 0.059, 0.127))
    tube(
        g,
        W.steel,
        [
            (0, -0.128, hip),
            (0.005, -0.111, 1.11),
            (lean * 0.5, -0.149, 1.34),
            (lean * 0.5, -0.126, 1.431),
        ],
        [0.004] * 4,
        5,
    )
    if style % 2:
        orb(g, W.black, (0, 0.155, 1.17), (0.174, 0.121, 0.254))
        for k in (-1, 1):
            tube(
                g,
                W.black,
                [
                    (0.122 * k, -0.108, 1.15),
                    (0.137 * k, -0.111, 1.41),
                    (0.135 * k, 0.01, 1.46),
                    (0.127 * k, 0.135, 1.26),
                ],
                [0.024] * 4,
                6,
            )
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
            [0.09, 0.087, 0.065, 0.067, 0.067, 0.052, 0.057],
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
    global tones
    tones = [
        solid("Portrait " + str(i), c, 0.53)
        for i, c in enumerate(
            [
                (0.484, 0.192, 0.086),
                (0.202, 0.074, 0.042),
                (0.657, 0.351, 0.189),
                (0.32, 0.147, 0.072),
            ]
        )
    ]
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
    for x, y, heading in [
        (260.16, 241.56, 1.3),
        (260.19, 239.26, 2.77),
        (260.39, 235.98, 2.95),
        (261.11, 230.86, 3.38),
        (261.38, 251, 0.51),
    ]:
        visitor(x, y, heading)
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


def cab(paint):
    g = Batch()

    def ring(x, y, z, c=0):
        return [
            (x * s, c + y * d, z)
            for s, d in [
                (-0.84, -1),
                (0.84, -1),
                (1, -0.9),
                (1, 0.9),
                (0.84, 1),
                (-0.84, 1),
                (-1, 0.9),
                (-1, -0.9),
            ]
        ]

    def shell(m, a, b):
        g.loft(m, a, b)
        for k in (0, 2, 4):
            g.face(m, b[0], b[k + 1], b[k + 2], b[k + 3])

    shell(W.black, ring(0.84, 2.1, 0.19), ring(0.923, 2.29, 0.34))
    shell(paint, ring(0.929, 2.29, 0.34), ring(0.94, 2.3, 0.74))
    shell(paint, ring(0.94, 2.3, 0.74), ring(0.91, 2.23, 0.887))
    shell(W.glass, ring(0.886, 1.54, 0.882, -0.21), ring(0.71, 0.991, 1.455, -0.27))
    shell(paint, ring(0.72, 1.02, 1.455, -0.27), ring(0.689, 0.918, 1.512, -0.276))
    for k in (-1, 1):
        for d in (-1, 1):
            g.rod(
                paint,
                (k * 0.813, d * 1.526 - 0.21, 0.888),
                (k * 0.64, d * 0.994 - 0.27, 1.45),
                0.048,
            )
            for x1, x2, rad, m in [
                (0.728, 0.97, 0.318, W.black),
                (0.97, 0.991, 0.22, S.metal),
                (0.99, 0.998, 0.135, W.steel),
            ]:
                x = k * x1
                y = d * 1.459
                g.rod(m, (x, y, 0.318), (k * x2, y, 0.318), rad, 16)
                for j in range(16):

                    def point(a):
                        return (
                            k * x2,
                            y + rad * cos(tau * a / 16),
                            0.318 + rad * sin(tau * a / 16),
                        )

                    g.face(
                        m,
                        (k * x2, y, 0.318),
                        point(j),
                        point(j + 1),
                        (k * x2, y, 0.318),
                    )
            g.box(S.metal, 0.946 * k, d * 0.61 - 0.226, 0.746, 0.019, 0.184, 0.034)
        g.rod(W.black, (k * 0.891, -0.22, 0.897), (k * 0.724, -0.265, 1.45), 0.051)
        orb(g, paint, (k * 0.987, 0.797, 0.999), (0.106, 0.092, 0.057), 10)
        g.box(W.tail, k * 0.606, -2.31, 0.68, 0.362, 0.033, 0.116)
        g.box(S.led, k * 0.571, 2.307, 0.662, 0.391, 0.038, 0.119)
    g.box(W.black, 0, 2.306, 0.52, 0.73, 0.02, 0.28)
    g.box(S.yellow, 0, -2.315, 0.51, 0.392, 0.03, 0.165)
    if paint == W.gold:
        g.box(W.black, 0, -0.196, 1.65, 0.22, 0.93, 0.32)
        for k in (-1, 1):
            g.box(S.warm, 0.114 * k, -0.196, 1.655, 0.018, 0.88, 0.25)
        g.box(S.warm, 0, 0.487, 1.589, 0.39, 0.2, 0.169)
    ob = g.done("Cab")
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    return me


def traffic():
    models = [cab(m) for m in [W.gold, W.black, W.paint, W.red, W.steel, W.glass2]]
    for lane, dx in enumerate([-4.29, -0.46, 3.54, 7.36]):
        speed = U(4.6, 7.8)
        y = 42 + U(0, 20)
        while y < 1390:
            car = obj(choice(models + models[:2]))
            animate(
                car,
                "location",
                [
                    (t, (S.mid(y + t * speed) + dx, y + t * speed, 14.864))
                    for t in (
                        0,
                        4,
                        9,
                        14.75,
                        15.05,
                        15.35,
                        15.65,
                        18,
                        24,
                        36,
                        48,
                        60,
                        72,
                        84,
                        90,
                    )
                ],
            )
            y += U(13, 36)
    for y in S.CROSS[:13]:
        for d in [-1, 1]:
            for i in range(6):
                car = obj(choice(models))
                car.location = (
                    S.mid(y) + d * (18 + 10 * i),
                    y + d * (4 if y == 211 else 2.1),
                    14.866,
                )
                car.rotation_euler.z = d * pi / 2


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
    for axis, center, radius, rate in [
        (2, (0, 0, 1.935), 5.87, 5.25),
        (1, (-7.49, -0.41, 1.18), 1.03, 18),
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
    animate(
        root,
        "location",
        [(t, (267 + (t - 1.05) * 35, 18 + 1 * t, 64 - t * 0.2)) for t in range(11)],
    )
    root.rotation_euler = (0.142, 0.091, 0.11)


def shops():
    g = Batch()
    lights = [
        solid("Shop window " + str(i), c, emit=0.71)
        for i, c in enumerate(
            [
                (0.94, 0.49, 0.179),
                (0.376, 0.511, 0.688),
                (0.83, 0.658, 0.399),
                (0.217, 0.109, 0.067),
            ]
        )
    ]
    names = [
        "PIZZA",
        "CAFÉ",
        "MARKET",
        "DINER",
        "BAGELS",
        "ESPRESSO",
        "DELI",
        "PHARMACY",
        "BAKERY",
        "NOODLES",
        "HOTEL",
        "GRILL",
        "BOOKS",
        "RECORDS",
        "FLOWERS",
    ]
    for k in [-1, 1]:
        for a, b in zip(S.CROSS, S.CROSS[1:]):
            if (
                (k == -1 and a == 211)
                or (k == 1 and 1010 <= a < 1170)
                or (k == -1 and 1170 <= a < 1330)
            ):
                continue
            x = S.mid(a) + k * 13.19
            start = a + (15 if a == 211 else 10)
            stop = b - (15 if b == 211 else 10)
            n = R.randint(4, 6)
            width = (stop - start) / n
            for i in range(n):
                y = start + (i + 0.5) * width
                color = choice([S.red, W.black, S.green, S.navy, W.steel, W.iron])
                g.box(W.black, x + k * 0.52, y, 17.55, 1, width, 5.38)
                g.box(color, x - k * 0.51, y, 19.09, 1.13, width - 0.032, 0.891)
                g.box(S.warm, x - k * 0.99, y, 18.632, 0.054, width - 0.261, 0.047)
                for j in range(8):
                    cy = y + width * ((j + 0.5) / 8 - 0.5)
                    g.box(
                        choice(lights),
                        x - k * 0.011,
                        cy,
                        16.91,
                        0.127,
                        width / 8 - 0.071,
                        3.08,
                    )
                    g.box(
                        W.steel,
                        x - k * 0.109,
                        cy - width / 16,
                        16.93,
                        0.127,
                        0.067,
                        3.39,
                    )
                    for h in range(2):
                        g.box(
                            choice([W.glass2, W.glass, W.wood, W.black]),
                            x - 0.101 * k,
                            cy,
                            15.77 + 0.86 * h,
                            0.049,
                            width / 8 - 0.115,
                            U(0.31, 0.709),
                        )
                g.box(W.steel, x - k * 0.14, y, 18.178, 0.151, width, 0.075)
                g.box(S.metal, x - k * 0.149, y, 16.393, 0.149, width, 0.052)
                if i % 2 == 0:
                    S.text(
                        choice(names),
                        x - 1.11 * k,
                        y,
                        19.09,
                        0.815,
                        choice([S.warm, S.led]),
                        -k * pi / 2,
                    )
                    g.box(
                        color,
                        x - k * 1.521,
                        y + width * 0.428,
                        18.156,
                        1.22,
                        0.187,
                        1.19,
                    )
                    S.text(
                        choice(["24h", "OPEN", "ATM", "NY"]),
                        x - k * 1.521,
                        y + width * 0.428 - 0.113,
                        18.169,
                        0.307,
                        S.led,
                    )
    g.done("Window displays, lintels and awnings")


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
