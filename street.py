"""Set dressing in the street grid. +Y follows Seventh Avenue south."""

import random, bpy
from math import sin, cos, pi, tau
from world import Batch, solid
import world as W
from vendor.bl import obj
from action import GROUND
import action

R = random.Random(1942)
U = R.uniform
choice = R.choice


def text(s, x, y, z, height, m, angle=0, parent=None):
    data = bpy.data.curves.new("Type • " + s, "FONT")
    data.body = s
    data.size = height
    data.extrude = 0.002
    data.align_x = "CENTER"
    data.align_y = "CENTER"
    data.materials.append(W.M[m])
    o = obj(data)
    o.parent = parent
    o.location = (x, y, z)
    o.rotation_euler = (pi / 2, 0, angle)
    return o


def palette():
    global \
        street, \
        paver, \
        signal, \
        sign, \
        brick, \
        stone, \
        led, \
        warm, \
        metal, \
        green, \
        yellow, \
        red, \
        navy
    street = solid("After rain", (0.04, 0.04, 0.05), mode="wet")
    paver = solid("Sidewalk", (0.31, 0.292, 0.265), 0.37, mode="walk")
    signal = solid("Signal green", (0.015, 1, 0.36), emit=3)
    sign = solid("Street green", (0.006, 0.107, 0.041), 0.34)
    brick = solid("Roman brick", (0.37, 0.118, 0.053), mode="brick")
    stone = solid("Terra cotta", (0.56, 0.318, 0.183), mode="stone")
    led = solid("Cool letters", (0.86, 0.95, 1), emit=2)
    warm = solid("Incandescent", (1, 0.691, 0.34), emit=3)
    metal = solid("Cart • steel", (0.37, 0.413, 0.48), 0.24, 0.81)
    green = solid("Dark patina", (0.031, 0.084, 0.063), 0.38, 0.46)
    yellow = solid("Canary vinyl", (0.97, 0.523, 0.003), 0.39)
    red = solid("Awning", (0.44, 0.018, 0.009), 0.58)
    navy = solid("Blue vinyl", (0.009, 0.065, 0.37), 0.42)


def mid(y):
    return 273 + 0.0029 * (y - 175)


CROSS = [
    41,
    123,
    211,
    297,
    376,
    455,
    535,
    614,
    693,
    772,
    852,
    932,
    1010,
    1090,
    1170,
    1250,
    1329,
    1415,
]


def paving():
    g = Batch()
    for a, b in zip(CROSS, CROSS[1:]):
        X = mid(a)
        g.box(street, X, (a + b) / 2, 14.821, 19.2, b - a, 0.04)
        for k in (-1, 1):
            margin = 14 if a == 211 else 9
            for y in range(a + margin, b - (13 if b == 211 else 8), 2):
                g.box(paver, X + k * 12.32, y + 0.98, 14.82, 5.48, 1.963, 0.22)
                g.box(W.concrete, X + k * 9.59, y + 0.98, 14.831, 0.25, 1.974, 0.25)
        for j in [-5.65, -1.89, 1.89, 5.65]:
            for y in range(a + 16, b - 14, 8):
                g.box(W.paint, X + j, y, 14.847, 0.106, 3.8, 0.009)
        for y in range(a + 19, b - 11, 23):
            g.rod(W.black, (X + 3, y, 14.844), (X + 3, y, 14.856), 0.375, 18)
            g.rod(W.steel, (X + 3, y, 14.855), (X + 3, y, 14.859), 0.324, 18)
        for offset in range(0, 2):
            s = (-1, 1)[offset]
            rd = a if s == 1 else b
            cy = rd + s * (11.2 if rd == 211 else 6.6)
            for x in range(-9, 10):
                g.box(W.paint, X + x, cy, 14.86, 0.52, 3.33, 0.012)
            g.box(W.paint, X, cy + 3.1 * s, 14.86, 18, 0.34, 0.012)
    for i, y in enumerate(CROSS):
        X = mid(y)
        g.box(street, X, y, 14.815, 355, 19.6 if y == 211 else 10, 0.07)
        for s in [-1, 1]:
            cy = y + (15.1 if y == 211 else 9.5)
            x = X + s * 10.54
            g.rod(green, (x, cy, 14.91), (x, cy, 21.32), 0.108, 10, 0.065)
            g.rod(green, (x, cy, 21.24), (x - s * 5.2, cy, 21.24), 0.072)
            g.rod(green, (x, cy, 20.41), (x - s * 2, cy, 21.24), 0.043)
            g.box(yellow, x - s * 5, cy, 20.59, 0.48, 0.42, 1.28)
            for j in range(3):
                g.rod(
                    signal if j == 0 else W.black,
                    (x - s * 5, cy - 0.2, 20.21 + j * 0.376),
                    (x - s * 5, cy - 0.27, 20.21 + j * 0.376),
                    0.15,
                    12,
                )
            g.box(sign, x, cy - 0.125, 18.42, 2.24, 0.09, 0.455)
            text("W " + str(59 - i) + " St", x, cy - 0.191, 18.42, 0.372, led)
            g.box(sign, x - s * 0.13, cy, 18.91, 0.094, 1.96, 0.417)
            text("7 Av", x - s * 0.196, cy, 18.91, 0.37, led, -s * pi / 2)
            g.box(yellow, x, cy, 17.42, 0.47, 0.47, 0.61)
            g.box(W.black, x, cy - 0.24, 17.42, 0.418, 0.08, 0.51)
            for j in range(4):
                g.box(
                    W.tail, x - 0.092 + 0.056 * j, cy - 0.286, 17.44, 0.029, 0.02, 0.205
                )
    # Row of cast-iron lights
    for s in [-1, 1]:
        for y in range(62, 1321, 28):
            if min(abs(y - v) for v in CROSS) < 14 or 223 < y < 255:
                continue
            x = mid(y) + s * 10.13
            g.rod(green, (x, y, 14.9), (x, y, 15.77), 0.181, 8, 0.121)
            g.rod(green, (x, y, 15.7), (x, y, 22.17), 0.099, 8, 0.06)
            g.rod(green, (x, y, 22.17), (x - s * 2.6, y, 22.84), 0.063)
            g.box(green, x - s * 2.6, y, 22.81, 0.94, 0.46, 0.17)
            g.box(warm, x - s * 2.6, y, 22.7, 0.76, 0.35, 0.08)
    g.done("Wet street • crosswalks and signal heads")


def carnegie():
    import hall

    g = Batch()
    # SE corner. The Renaissance arches turn the corner onto Seventh Avenue.
    for angle, width, base in [
        (0, 45.6, (213.2, 225.18, GROUND)),
        (pi / 2, 61.0, (259.28, 225.27, GROUND)),
    ]:
        signs = []
        n = round(width / 5.1)
        d = width / n
        g.box(brick, width / 2, 0.27, 20, width, 0.72, 40)
        for z, h in [
            (1, 0.17),
            (4.9, 0.55),
            (7.2, 0.22),
            (8, 0.37),
            (15.6, 0.39),
            (21, 0.49),
            (25.9, 0.34),
            (32, 0.66),
            (38, 1.3),
        ]:
            g.box(stone, width / 2, -0.12, z, width, 0.49, h)
        for j in range(n):
            x = (j + 0.5) * d
            for z, h, r in [
                (0, 2.82, 1.53),
                (8.2, 4.84, 1.64),
                (16.1, 2.56, 1.42),
                (21.5, 2.6, 1.28),
                (26.3, 3.28, 1.56),
                (32.5, 2.7, 1.36),
            ]:
                g.box(W.glass, x, -0.13, z + h / 2, r * 2, 0.09, h)
                for k in range(18):
                    a = k * pi / 18
                    b = (k + 1) * pi / 18

                    def ap(t, R, y):
                        return (x + R * cos(t), y, z + h + R * sin(t))

                    g.face(
                        W.glass,
                        ap(a, r, -0.16),
                        ap(b, r, -0.16),
                        (x, -0.16, z + h),
                        (x, -0.16, z + h),
                    )
                    g.face(
                        stone,
                        ap(a, r, -0.199),
                        ap(b, r, -0.199),
                        ap(b, r + 0.31, -0.199),
                        ap(a, r + 0.31, -0.199),
                    )
                    if k % 3 == 0:
                        g.rod(W.steel, (x, -0.194, z + h), ap(a, r, -0.194), 0.028, 4)
                for k in [-1, 1]:
                    g.box(
                        stone,
                        x + k * (r + 0.166),
                        -0.182,
                        z + h / 2,
                        0.32,
                        0.334,
                        h + 0.03,
                    )
                    g.box(stone, x + k * (r + 0.166), -0.201, z + h, 0.49, 0.465, 0.26)
                    g.box(W.steel, x + k * r * 0.45, -0.206, z + h / 2, 0.049, 0.07, h)
                for k in range(1, 4):
                    g.box(W.steel, x, -0.203, z + h * k / 4, r * 2, 0.044, 0.048)
                if z == 0:
                    hall.hardware(g, x, j, r, h, signs)
            for z in [5.43, 6.12, 6.81]:
                g.box(stone, x, -0.159, z, d - 0.085, 0.13, 0.055)
            if j % 3 == 0:
                g.box(red, x + 1.97, -0.52, 6, 0.1, 1.1, 4)
        if not angle:
            g.box(W.black, width / 2, -1.36, 4.15, 20, 2.7, 0.84)
            text("C A R N E G I E   H A L L", 236, 222.44, GROUND + 4.13, 0.97, warm)
        ob = g.done("Carnegie Hall • Roman brick and arches")
        ob.location = base
        ob.rotation_euler.z = angle
        hall.lettering(signs, ob)


def cart():
    g = Batch()
    X, Y = 261.12, 241.27
    g.box(metal, 0, 0, 0.74, 1.22, 2.38, 0.98)
    g.box(metal, 0, 0, 1.23, 1.42, 2.5, 0.095)
    for s in [-1, 1]:
        for d in [-0.79, 0.79]:
            g.rod(W.black, (s * 0.59, d, 0.226), (s * 0.69, d, 0.226), 0.229, 24)
            g.rod(metal, (s * 0.691, d, 0.226), (s * 0.702, d, 0.226), 0.145, 20)
        g.box(yellow, 0, s * 1.196, 0.811, 1.14, 0.033, 0.69)
        for k in range(4):
            g.box(W.red, 0, s * 1.219, 0.53 + k * 0.197, 1.05, 0.014, 0.026)
        for k in range(15):
            g.box(metal, s * 0.629, -1.07 + k * 0.15, 0.74, 0.07, 0.042, 0.86)
    for i in range(6):
        g.rod(
            W.red if i % 2 else yellow,
            (0.42, -0.8 + 0.125 * i, 1.28),
            (0.42, -0.8 + 0.125 * i, 1.49),
            0.05,
            12,
        )
        g.rod(
            W.paint,
            (0.42, -0.8 + 0.125 * i, 1.49),
            (0.42, -0.8 + 0.125 * i, 1.556),
            0.04,
            10,
            0.008,
        )
    g.rod(metal, (0, 0, 1.18), (0, 0, 2.96), 0.029, 12)
    for j in range(16):
        for i in range(5):

            def shade(f, a):
                return (1.42 * f * cos(a), 1.42 * f * sin(a), 2.98 - 0.48 * f**1.5)

            a = tau * j / 16
            b = tau * (j + 1) / 16
            g.face(
                yellow if j % 2 else navy,
                shade(i / 5, a),
                shade((i + 1) / 5, a),
                shade((i + 1) / 5, b),
                shade(i / 5, b),
            )
        g.face(
            yellow if j % 2 else navy,
            shade(1, a),
            shade(1, b),
            (1.42 * cos(b), 1.42 * sin(b), 2.33),
            (1.42 * cos(a), 1.42 * sin(a), 2.33),
        )
    g.box(red, 0, -1.13, 1.87, 1.63, 0.085, 0.467)
    g.box(W.black, 0, -1.132, 1.565, 1.29, 0.08, 0.15)
    o = g.done("Lunch cart • stainless and vinyl")
    o.location = (X, Y, GROUND)
    text("HOT DOGS", 0, -1.181, 1.88, 0.249, led, parent=o)
    text("PRETZELS   •   SODA", 0, -1.183, 1.57, 0.097, led, parent=o)


def stage(sc):
    palette()
    paving()
    carnegie()
    cart()
    action.stage()
    import extras

    extras.illuminate()
    import vehicles

    vehicles.traffic()
    extras.crowd()
    extras.shops()
    extras.flyby()
    extras.square()
