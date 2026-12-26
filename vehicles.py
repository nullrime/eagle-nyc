"""Linked street vehicles in metres. Forward is local +Y, wheel axes run along X."""

import random
from math import sin, cos, pi, tau, sqrt, atan, atan2, hypot, exp
import bpy
import world as W
import street as S
from action import finish, orb, tube
from vendor.bl import obj
from timing import physical, FPS, DURATION

RADIUS = 0.34
ROAD = 14.841


def prototype(g, name):
    o = finish(g, name)
    mesh = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    return mesh


def wheels(rubber, alloy):
    g = W.Batch()
    for side in (-1, 1):
        # Section through the tyre shoulder, sidewall, rim and brake disc.
        last = None
        for x, r, mat in [
            (0.684, 0.01, rubber),
            (0.684, 0.29, rubber),
            (0.705, 0.333, rubber),
            (0.718, RADIUS, rubber),
            (0.882, RADIUS, rubber),
            (0.91, 0.329, rubber),
            (0.922, 0.293, rubber),
            (0.921, 0.238, rubber),
            (0.928, 0.227, alloy),
            (0.928, 0.207, alloy),
            (0.87, 0.194, W.iron),
            (0.868, 0.146, W.iron),
            (0.882, 0.14, W.steel),
            (0.882, 0.001, W.steel),
        ]:
            ring = [
                (side * x, r * cos(tau * i / 36), r * sin(tau * i / 36))
                for i in range(36)
            ]
            if last:
                g.loft(mat, last, ring)
            last = ring
        for k in range(7):
            a = tau * k / 7
            g.rod(
                alloy,
                (0.936 * side, 0.043 * cos(a), 0.043 * sin(a)),
                (0.918 * side, 0.22 * cos(a + 0.13), 0.22 * sin(a + 0.13)),
                0.028,
                6,
                0.019,
            )
        orb(g, alloy, (0.929 * side, 0, 0), (0.022, 0.061, 0.061), 12)
    return prototype(g, "Paired wheels")


def shell(paint, glass, rubber, alloy, lens, style):
    g = W.Batch()
    taxi = style == "Taxi"
    van = style == "Van"
    tall = style in ("Crossover", "Van")
    axle = 1.46 if van else (1.38 if tall else 1.429)
    half = 2.46 if van else (2.305 if tall else 2.371)

    def line(m, pts, r):
        tube(g, m, pts, [r] * len(pts), 6)

    def profile(y):
        # The arches cut into the lower edge of the side panels.
        d = abs(abs(y) - axle)
        hem = 0.192 if d > 0.399 else 0.34 + sqrt(max(0, 0.39**2 - d**2))
        end = max(0, (abs(y) - half + 0.29) / 0.29)
        width = (
            0.944
            + 0.02 * (tall)
            - 0.157 * (1 - sqrt(max(0, 1 - end**2)))
            + 0.012 * cos(d * 3.1)
        )
        belt = 0.923 + 0.089 * tall - 0.035 * y - 0.079 * end**2
        # Gentle downward hood taper ahead of the windshield base.
        if y > 1.0:
            hood = min(1.0, (y - 1.0) / max(0.25, half - 1.0))
            belt -= 0.026 * hood * hood
        # Subtle cowl step where the hood meets the windscreen.
        belt += 0.018 * exp(-((y - 1.19) / 0.062) ** 2)
        if not tall and y < -1.75:
            # Horizontal decklid, then a crisp rear deck lip before the tail falls.
            deck = 0.923 + 0.035 * 1.75
            blend = min(1.0, (-1.75 - y) / 0.16)
            target = deck - 0.079 * end**2
            belt = belt * (1.0 - blend) + target * blend
            belt += 0.020 * exp(-((y + 2.15) / 0.038) ** 2)
        return width, belt, hem

    stations = set(i * 0.1 for i in range(-20, 21))
    for sign in (-1, 1):
        stations.update(
            sign * (half - d) for d in (0.08, 0.14, 0.21, 0.29)
        )
        stations.update(sign * (axle + 0.39 * cos(pi * i / 24)) for i in range(25))
        stations.update(sign * axle + d for d in (-0.401, 0.401))
    stations.update((1.12, 1.16, 1.19, 1.22, 1.26))
    if not tall:
        stations.update((-2.10, -2.13, -2.15, -2.17, -2.20))
    nose = 0.05

    def section(y):
        w, h, b = profile(y)
        # Shoulder crease high on the flank, rocker sill tucked under the doors.
        side = [
            (w - 0.074, b - 0.006),
            (w - 0.046, b + 0.016),
            (w - 0.008, b + 0.052),
            (w + 0.002, b + 0.155),
            (w + 0.005, 0.50 * b + 0.50 * h),
            (w - 0.012, h - 0.150),
            (w + 0.004, h - 0.078),
            (w - 0.028, h - 0.030),
            (w - 0.100, h - 0.002),
            (w * 0.46, h + 0.026),
        ]
        return (
            [(-x, y, z) for x, z in side]
            + [(0, y, h + 0.034)]
            + [(x, y, z) for x, z in reversed(side)]
        )

    def cap_rings(ring, y_edge, sign):
        # Multi-ring nose/tail rounded in plan: outer flanks stay back at
        # the end station while the centreline reaches +/- half. Height is
        # kept so the bumper face does not collapse into a wedge.
        rings = []
        xmax = max(abs(x) for x, _, _ in ring) or 1.0
        zmin = min(z for _, _, z in ring)
        zmax = max(z for _, _, z in ring)
        zmid = 0.5 * (zmin + zmax)
        zspan = max(0.05, 0.5 * (zmax - zmin))
        for s in (0.86, 0.72, 0.58, 0.44, 0.30, 0.18, 0.08):
            out = []
            for x, _, z in ring:
                xx = x * s
                lateral = min(1.0, abs(xx) / xmax)
                # Slight vertical roll at the hood lip and chin only.
                vertical = min(1.0, abs(z - zmid) / zspan)
                forward = (1.0 - lateral ** 5.0) * (1.0 - 0.10 * vertical ** 2)
                yy = y_edge + sign * nose * forward
                out.append((xx, yy, z))
            rings.append(out)
        return rings

    body = []
    for y in sorted(stations):
        if abs(y) <= half - nose + 1e-6:
            body.append((y, section(y)))
    # Exact nose/tail start stations.
    if not any(abs(y + (half - nose)) < 1e-6 for y, _ in body):
        body.append((-(half - nose), section(-(half - nose))))
    if not any(abs(y - (half - nose)) < 1e-6 for y, _ in body):
        body.append((half - nose, section(half - nose)))
    body.sort(key=lambda item: item[0])

    rear_edge = body[0][1]
    front_edge = body[-1][1]
    tail = cap_rings(rear_edge, -(half - nose), -1)
    nose_rings = cap_rings(front_edge, half - nose, 1)
    sequence = list(reversed(tail)) + [ring for _, ring in body] + nose_rings
    last = None
    for ring in sequence:
        if last:
            g.loft(paint, last, ring)
        last = ring
    tip_front = sequence[-1]
    tip_rear = sequence[0]
    for a, c in zip(tip_front, tip_front[1:] + tip_front[:1]):
        g.face(paint, a, c, (0, half, 0.49), (0, half, 0.49))
    for a, c in zip(tip_rear, tip_rear[1:] + tip_rear[:1]):
        g.face(paint, c, a, (0, -half, 0.49), (0, -half, 0.49))
    g.box(rubber, 0, 0, 0.434, 1.32, 4.43, 0.507)

    # Panorama glass, curved windscreens and inset roof. Rings go from
    # rear left around the perimeter, with a tighter radius at the roof.
    foot = (-2.38 if van else (-2.141 if tall else -1.827), 1.68 if van else 1.205)
    top = (-2.32 if van else (-1.895 if tall else -1.085), 1.18 if van else 0.408)
    height = 2.26 if van else (1.68 if tall else 1.477)

    def roof(u, extra=0, overhang=0):
        # Compound outward curve: glass bows in width and along the car.
        bow = sin(pi * max(0.0, min(1.0, u)))
        w = (
            0.935 - 0.065 * u + 0.016 * bow + overhang
            if van
            else 0.878 + 0.02 * tall - 0.194 * u + 0.046 * bow + overhang
        )
        back = foot[0] + (top[0] - foot[0]) * u - 0.055 * bow
        front = foot[1] + (top[1] - foot[1]) * u + 0.048 * bow
        pts = []
        for k, d, y in [(-1, -1, back), (1, -1, back), (1, 1, front), (-1, 1, front)]:
            for j in range(6):
                a = (j if d * k < 0 else 5 - j) * pi / 10
                x = k * (w - 0.164 + 0.164 * sin(a))
                Y = y + d * (0.174 * cos(a) - 0.174)
                z = (0.939 + 0.089 * tall - 0.035 * Y) * (1 - u) + height * u + extra
                pts.append((x, Y, z))
        return pts

    last = None
    for u, e, m, pad in [
        (0, -0.044, paint, 0),
        (0, 0, paint, 0.016),
        (0.013, 0, alloy, 0.013),
        (0.04, 0, rubber, 0),
        (0.16, 0, glass, 0),
        (0.30, 0, glass, 0),
        (0.44, 0, glass, 0),
        (0.58, 0, glass, 0),
        (0.72, 0, glass, 0),
        (0.84, 0, glass, 0),
        (0.94, 0, glass, 0),
        (0.96, 0, rubber, 0),
        (0.966, 0, paint, 0.006),
        (1.0, 0, paint, 0),
        (1, 0.028, paint, -0.04),
        (1, 0.049, paint, -0.14),
    ]:
        row = roof(u, e, pad)
        if last:
            # Paint the curved corners of the greenhouse as solid A/C pillars.
            for j in range(len(row)):
                # Cargo van has solid painted rear/side cargo panels; only cab windscreen + front doors are glass.
                if van:
                    pillar = j < 13 or j in {14, 15, 16, 20, 21, 22}
                else:
                    pillar = j in {1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 14, 15, 16, 20, 21, 22}
                g.face(paint if pillar else m, last[j - 1], last[j], row[j], row[j - 1])
        last = row
    # Crowned roof dome: two inset rings instead of a single tented apex.
    crown = last
    dome_y = -0.27
    for scale, rise in ((0.68, 0.014), (0.36, 0.024), (0.12, 0.030)):
        ring = [
            (x * scale, dome_y + (y - dome_y) * scale, z + rise)
            for x, y, z in crown
        ]
        g.loft(paint, last, ring)
        last = ring
    for a, c in zip(last, last[1:] + last[:1]):
        g.face(paint, a, c, (0, dome_y, height + 0.082), (0, dome_y, height + 0.082))
    # Subtle shark-fin antenna at the rear centre of the roof.
    fin_y = -1.52 if tall else -0.94
    fin_z = height + 0.052
    g.box(paint, 0, fin_y, fin_z + 0.028, 0.028, 0.17, 0.056)
    g.box(W.black, 0, fin_y - 0.01, fin_z + 0.052, 0.016, 0.09, 0.018)
    for k in (-1, 1):
        for y in (-0.29, -1.23) if tall else (-0.29,):
            line(
                rubber,
                [
                    (
                        k * (0.878 + 0.02 * tall - 0.194 * u + 0.032 * sin(pi * u)),
                        y - 0.13 * u,
                        (0.939 + 0.089 * tall - 0.035 * y) * (1 - u) + height * u,
                    )
                    for u in (0.01, 0.37, 0.69, 0.97)
                ],
                0.052 if y > -0.8 else 0.025,
            )
        for y in (-0.989, -0.29, 1.005):
            w, h, _ = profile(y)
            line(
                rubber,
                [
                    (k * (w - 0.012), y, 0.225),
                    (k * (w + 0.006), y, 0.566),
                    (k * w, y, h - 0.074),
                    (k * (w - 0.062), y, h - 0.008),
                ],
                0.005,
            )
        for y in (-0.865, -0.142):
            orb(
                g,
                alloy,
                (k * (profile(y)[0] + 0.004), y, 0.801 + 0.084 * tall),
                (0.023, 0.096, 0.018),
                10,
            )
        line(
            rubber,
            [
                (k * 0.86, 0.892, 0.932 + 0.09 * tall),
                (k * 1.013, 0.873, 0.999 + 0.09 * tall),
            ],
            0.032,
        )
        orb(
            g, paint, (k * 1.008, 0.865, 1.017 + 0.09 * tall), (0.113, 0.079, 0.062), 14
        )
        orb(g, glass, (k * 1.008, 0.817, 1.017 + 0.09 * tall), (0.099, 0.038, 0.05), 12)
        for d in (-1, 1):
            arc = []
            inner_arc = []
            for j in range(19):
                a = pi * j / 18
                y = d * axle + 0.39 * cos(a)
                ox = k * (profile(y)[0] - 0.009)
                oz = 0.348 + 0.39 * sin(a)
                arc.append((ox, y, oz))
                inner_arc.append((k * 0.69, y, 0.348 + 0.375 * sin(a)))
            line(rubber if tall else paint, arc, 0.024)
            g.loft(rubber, arc, inner_arc)
        if tall:
            line(
                alloy,
                [
                    (k * 0.58, y, height + z)
                    for y, z in [
                        (-1.69, 0.019),
                        (-1.51, 0.086),
                        (0.08, 0.086),
                        (0.27, 0.019),
                    ]
                ],
                0.026,
            )
        # Wraparound rear lenses and running lights, including the side returns.
        z = 0.765 + 0.065 * tall
        path = [
            (k * x, -half + y, z + dz)
            for x, y, dz in [
                (0.343, -0.006, 0),
                (0.62, -0.008, 0.016),
                (0.754, -0.007, 0.014),
                (0.868, 0.047, 0.021),
                (0.924, 0.147, 0.024),
                (0.94, 0.282, 0.052),
            ]
        ]
        # Recessed dark taillight housing bezel + twin red LED blades + clear reverse inlay
        line(rubber, [(x, y + 0.012, z) for x, y, z in path], 0.068)
        line(lens, path, 0.058)
        line(W.tail, [(x * 1.01, y - 0.047, z + 0.019) for x, y, z in path[:4]], 0.019)
        line(W.tail, [(x * 1.01, y - 0.049, z - 0.024) for x, y, z in path[:4]], 0.010)
        line(W.paint, [(x * 1.005, y - 0.048, z - 0.003) for x, y, z in path[:2]], 0.011)
        line(
            rubber,
            [
                (k * 0.359, half, 0.631),
                (k * 0.731, half, 0.622),
                (k * 0.886, half - 0.061, 0.68),
            ],
            0.07,
        )
        line(
            S.led,
            [
                (k * 0.354, half + 0.051, 0.656),
                (k * 0.719, half + 0.049, 0.666),
                (k * 0.885, half - 0.007, 0.7),
            ],
            0.025,
        )
        orb(g, lens, (k * 0.685, -half, 0.348), (0.09, 0.014, 0.017), 10)
        g.rod(
            alloy,
            (k * 0.628, -half + 0.06, 0.199),
            (k * 0.628, -half - 0.022, 0.199),
            0.05,
            16,
        )
    for d in (-1, 1):
        orb(g, rubber, (0, d * half, 0.249), (0.781, 0.037, 0.06), 20)
        line(
            alloy,
            [
                (-0.739, d * (half + 0.003), 0.406),
                (0, d * (half + 0.012), 0.414),
                (0.739, d * (half + 0.003), 0.406),
            ],
            0.011,
        )
    orb(g, rubber, (0, half, 0.53), (0.495, 0.031, 0.176), 24)
    for i in range(-2, 3):
        line(
            W.steel,
            [
                (-0.365, half + 0.025, 0.529 + 0.044 * i),
                (0.365, half + 0.025, 0.529 + 0.044 * i),
            ],
            0.008,
        )
    # Center high-mounted stop lamp (CHMSL) at top of rear glass
    g.box(W.tail, 0, top[0] - 0.045, height - 0.045, 0.34, 0.025, 0.028)
    # Chrome trunk garnish + recessed license-plate pocket + lower rear bumper diffuser lip
    g.box(alloy, 0, -half - 0.016, 0.685, 0.62, 0.022, 0.024)
    orb(g, alloy, (0, -half - 0.008, 0.777 + 0.076 * tall), (0.05, 0.016, 0.034), 10)
    g.box(rubber, 0, -half - 0.006, 0.565, 0.435, 0.038, 0.215)
    g.box(S.yellow if taxi else W.paint, 0, -half - 0.027, 0.565, 0.347, 0.015, 0.161)
    for lx in (-0.095, 0.095):
        g.box(S.warm, lx, -half - 0.028, 0.662, 0.038, 0.012, 0.012)
    for j in range(7):
        g.box(W.iron, (j - 3) * 0.039, -half - 0.036, 0.562, 0.013, 0.003, 0.066)
    g.box(rubber, 0, -half - 0.018, 0.228, 1.44, 0.068, 0.088)
    for fx in (-0.42, -0.14, 0.14, 0.42):
        g.box(W.iron, fx, -half - 0.048, 0.218, 0.016, 0.036, 0.068)
    # Dual recessed lower-bumper fog / intake pockets and a chin splitter.
    for k in (-1, 1):
        g.box(rubber, k * 0.52, half - 0.012, 0.30, 0.26, 0.055, 0.11)
        g.box(W.black, k * 0.52, half + 0.006, 0.30, 0.20, 0.028, 0.078)
        orb(g, S.led, (k * 0.52, half + 0.012, 0.305), (0.055, 0.012, 0.028), 10)
    g.box(rubber, 0, half + 0.018, 0.205, 1.28, 0.07, 0.028)
    g.box(W.black, 0, half + 0.034, 0.198, 1.16, 0.045, 0.016)
    # Windshield wipers tucked along the cowl.
    for k, span in ((-1, 0.46), (1, 0.40)):
        line(
            rubber,
            [
                (k * 0.08, 1.155, 0.905 + 0.085 * tall),
                (k * span, 1.168, 0.918 + 0.085 * tall),
                (k * (span + 0.16), 1.150, 0.928 + 0.085 * tall),
            ],
            0.008,
        )
    if van:
        # Commercial cargo van rear double-door vertical seam, black step bumper, and roof ribs.
        g.box(rubber, 0, -half - 0.012, 1.32, 0.022, 0.025, 1.56)
        g.box(rubber, 0, -half - 0.065, 0.34, 1.78, 0.14, 0.09)
        for rx in (-0.52, -0.26, 0.0, 0.26, 0.52):
            g.box(paint, rx, -0.58, height + 0.068, 0.045, 3.15, 0.028)
    if taxi:
        # NYC TLC roof medallion light box (front + rear glowing medallion faces + slim housing)
        g.box(rubber, 0, -0.372, height + 0.076, 0.567, 0.684, 0.061)
        g.box(rubber, 0, -0.382, height + 0.211, 0.201, 0.917, 0.279)
        g.box(S.warm, 0, 0.169, height + 0.155, 0.407, 0.17, 0.157)
        g.box(rubber, 0, -0.735, height + 0.148, 0.48, 0.16, 0.178)
        g.box(S.warm, 0, -0.818, height + 0.148, 0.41, 0.024, 0.125)
        for k in (-1, 1):
            g.box(W.paint, k * 0.102, -0.382, height + 0.217, 0.01, 0.867, 0.231)
            orb(g, W.black, (k * 0.953, 0.342, 0.585), (0.016, 0.203, 0.203), 18)
            g.box(S.yellow, k * 0.972, 0.342, 0.657, 0.01, 0.197, 0.038)
            g.box(S.yellow, k * 0.972, 0.342, 0.579, 0.01, 0.04, 0.176)
    return prototype(g, style), axle


def fleet():
    rubber = W.solid("Rubber", (0.009, 0.011, 0.014), 0.61)
    glass = W.solid("Tinted auto glass", (0.021, 0.039, 0.063), 0.128, 0.48)
    alloy = W.solid("Machined alloy", (0.51, 0.551, 0.6), 0.201, 0.86)
    lens = W.solid("Tail lenses", (0.47, 0.005, 0.006), 0.205, 0.21, emit=0.34)
    colors = [
        ("Taxi", (0.98, 0.417, 0.004)),
        ("Sedan", (0.013, 0.019, 0.027)),
        ("Crossover", (0.73, 0.741, 0.753)),
        ("Crossover", (0.023, 0.026, 0.034)),
        ("Sedan", (0.279, 0.32, 0.377)),
        ("Sedan", (0.036, 0.073, 0.127)),
        ("Crossover", (0.235, 0.017, 0.024)),
        ("Van", (0.82, 0.83, 0.84)),
        ("Van", (0.032, 0.052, 0.108)),
    ]
    cars = []
    for i, (style, color) in enumerate(colors):
        paint = W.solid(f"Auto paint {i}", color, 0.236, 0.34, mode="auto")
        cars.append(shell(paint, glass, rubber, alloy, lens, style))
    return cars, wheels(rubber, alloy)


def instance(model, pair):
    mesh, axle = model
    car = obj(mesh)
    wheels = []
    for sign in (-1, 1):
        child = obj(pair)
        child.parent = car
        child.location = (0, sign * axle, RADIUS)
        wheels.append(child)
    return car, wheels


def suspension(y, speed, phase):
    """Sprung-mass heave and pitch over pavement and crosswalk crowns."""
    k = 2 * pi * 1.35 / max(speed, 1.0)
    heave = 0.011 * sin(k * y + phase) + 0.0045 * sin(2.1 * k * y + 1.3 * phase)
    pitch = 0.007 * sin(k * y + phase + 0.85) + 0.0028 * cos(1.7 * k * y + phase)
    for cy in S.CROSS[:13]:
        d = y - cy
        crown = exp(-(d / 0.62) ** 2)
        heave += (0.016 + 0.004 * cos(phase + cy * 0.01)) * crown
        pitch += 0.014 * d * exp(-(d / 0.78) ** 2)
    return heave, pitch


def road_crown_roll(x, y):
    """Cross-slope roll (rad) around +Y matching NYC DOT parabolic roadway crown."""
    half_track = 0.85
    dz = S.ground_z(x + half_track, y) - S.ground_z(x - half_track, y)
    return -atan2(dz, 2.0 * half_track)


def drive(
    model,
    pair,
    offset,
    y0,
    speed,
    keys,
    modulate=False,
    lat_bias=0.0,
    lat_amp=0.0,
    lat_w=0.3,
    lc_shift=0.0,
    lc_t0=8.0,
    lc_dur=4.0,
):
    car, axles = instance(model, pair)
    slope = S.mid(1) - S.mid(0)
    base_yaw = -atan(slope)
    phase = (y0 * 0.17 + offset * 2.3) % tau
    axle_ys = [axle.location.y for axle in axles]
    # Share one exact travel distance between both axles and translation.
    # Negative rotation around X cancels +Y velocity at the contact patch.
    mod_amp = 0.58 if modulate else 0.0
    mod_w = 0.44
    has_lat = modulate and (abs(lat_amp) > 1e-4 or abs(lc_shift) > 1e-4)
    for frame, t in keys:
        if mod_amp:
            travel = speed * t + mod_amp * (sin(mod_w * t + phase) - sin(phase)) / mod_w
            v_long = speed + mod_amp * cos(mod_w * t + phase)
            accel = -mod_amp * mod_w * sin(mod_w * t + phase)
        else:
            travel = t * speed
            v_long = speed
            accel = 0.0
        y = y0 + travel / hypot(1, slope)
        lat = lat_bias
        dlat_dt = 0.0
        if has_lat:
            lat += lat_amp * sin(lat_w * t + phase * 1.3)
            dlat_dt += lat_amp * lat_w * cos(lat_w * t + phase * 1.3)
            if abs(lc_shift) > 1e-4:
                u = max(0.0, min(1.0, (t - lc_t0) / lc_dur))
                lat += lc_shift * (u * u * (3.0 - 2.0 * u))
                if 0.0 < u < 1.0:
                    dlat_dt += lc_shift * (6.0 * u * (1.0 - u)) / lc_dur
        x = S.mid(y) + offset + lat
        yaw = -atan(slope + dlat_dt / max(v_long, 1.0)) if has_lat else base_yaw
        roll = road_crown_roll(x, y) - (0.018 * dlat_dt if has_lat else 0.0)
        cos_r = max(cos(roll), 1e-6)
        if frame > 1:
            heave, pitch = suspension(y, speed, phase)
            # Longitudinal braking nose-dive / acceleration squat (-pitch = nose down).
            pitch -= 0.011 * accel
        else:
            heave, pitch = 0.0, 0.0
        gz = S.ground_z(x, y)
        car.location = (x, y, gz + heave)
        car.rotation_euler = (pitch, roll, yaw)
        car.keyframe_insert("location", frame=frame)
        car.keyframe_insert("rotation_euler", index=0, frame=frame)
        if has_lat:
            car.keyframe_insert("rotation_euler", index=1, frame=frame)
            car.keyframe_insert("rotation_euler", index=2, frame=frame)
        for axle, ly in zip(axles, axle_ys):
            # Keep unsprung axle center locked to local crowned road elevation + RADIUS.
            wx = x - ly * sin(yaw) + RADIUS * sin(roll) * cos(yaw)
            wy = y + ly * cos(yaw) + RADIUS * sin(roll) * sin(yaw)
            gz_axle = S.ground_z(wx, wy)
            local_z = (
                (gz_axle - gz + RADIUS - heave) / cos_r - ly * sin(pitch)
            ) / max(cos(pitch), 1e-6)
            axle.location.z = local_z
            axle.keyframe_insert("location", index=2, frame=frame)
            axle.rotation_euler.x = -travel / RADIUS
            axle.keyframe_insert("rotation_euler", index=0, frame=frame)
    # keyframe_insert uses Bézier easing even with linear UI defaults.
    # Set the curves themselves. Blender 5 exposes them via action slots.
    for obj_ in (car, *axles):
        anim = obj_.animation_data
        action = anim.action
        if hasattr(action, "fcurves"):
            curves = action.fcurves
        else:
            strip = action.layers[0].strips[0]
            curves = strip.channelbag(anim.action_slot).fcurves
        for curve in curves:
            for point in curve.keyframe_points:
                point.interpolation = "LINEAR"
            curve.update()
    return car, axles


def traffic():
    rand = random.Random(221)
    models, pair = fleet()
    # Dense keys through the hero window; every frame on the two speed ramps.
    # Early 6-frame samples so wide city shots get full crown & suspension.
    frames = sorted(
        {
            -2,
            1,
            DURATION * FPS + 6,
            *range(1, 390, 6),
            *range(390, 549, 3),
            *range(443, 460),
            *range(503, 521),
        }
    )
    keys = [(f, float(physical((f - 1) / FPS))) for f in frames]
    # Organic Midtown NYC platoons: tight 7-12 m nose-to-tail clusters separated by 30-60 m
    # light-cycle gaps, per-car lateral lane bias, subtle steering drift, and occasional merges.
    for lane, (dx, speed, anchor) in enumerate(
        [
            (-3.77, 6.6, 137.6),
            (0.0, 8.45, 97.5),
            (3.77, 7.15, 146.5),
            (7.5, 6.1, 112.0),
        ]
    ):
        y = anchor
        queue = []
        cluster = rand.randint(2, 4)
        while y > 44:
            queue.append(y)
            cluster -= 1
            if cluster <= 0:
                y -= rand.uniform(30, 56)
                cluster = rand.randint(2, 4)
            else:
                y -= rand.uniform(7.4, 12.2)
        y = anchor + rand.uniform(19, 31)
        cluster = rand.randint(2, 4)
        while y < 1390:
            queue.append(y)
            cluster -= 1
            if cluster <= 0:
                y += rand.uniform(32, 62)
                cluster = rand.randint(2, 4)
            else:
                y += rand.uniform(7.6, 12.8)
        for i, y in enumerate(queue):
            hero_taxi = not lane and not i
            model = models[0] if hero_taxi else rand.choice(models + models[:7] + [models[0], models[0]])
            if hero_taxi:
                drive(model, pair, dx, y, speed, keys, modulate=False)
            else:
                lat_bias = rand.uniform(-0.34, 0.34)
                lat_amp = rand.uniform(0.08, 0.22)
                lat_w = rand.uniform(0.24, 0.40)
                # Occasional realistic Midtown lane drift/merge on inner lanes, away from hero dive.
                lc_shift = 0.0
                if lane in (1, 2) and (y < 90 or y > 290) and rand.random() < 0.16:
                    lc_shift = rand.choice((-1.0, 1.0)) * rand.uniform(1.15, 1.95)
                drive(
                    model,
                    pair,
                    dx,
                    y,
                    speed,
                    keys,
                    modulate=True,
                    lat_bias=lat_bias,
                    lat_amp=lat_amp,
                    lat_w=lat_w,
                    lc_shift=lc_shift,
                    lc_t0=rand.uniform(3.0, 11.0),
                    lc_dur=rand.uniform(3.4, 4.8),
                )

    # Curbside parked cars and slightly angled drop-off/pickup yellow cabs along the west curb lane,
    # staying well clear of intersections and the eagle's dive corridor (190 <= y <= 290).
    slope = S.mid(1) - S.mid(0)
    base_yaw = -atan(slope)
    py = 52.0
    while py < 1340.0:
        near_cross = any(abs(py - cy) < 17.0 for cy in S.CROSS[:13])
        in_dive = 190.0 <= py <= 290.0
        if not near_cross and not in_dive and rand.random() < 0.58:
            is_pickup_cab = rand.random() < 0.42
            model = models[0] if is_pickup_cab else rand.choice(models[1:])
            car, _ = instance(model, pair)
            curb_dx = -7.65 + rand.uniform(-0.22, 0.28)
            cx = S.mid(py) + curb_dx
            car.location = (cx, py, S.ground_z(cx, py))
            angle_jitter = (
                rand.uniform(0.055, 0.135)
                if is_pickup_cab and rand.random() < 0.45
                else rand.uniform(-0.045, 0.045)
            )
            car.rotation_euler = (0.0, road_crown_roll(cx, py), base_yaw + angle_jitter)
            py += rand.uniform(7.2, 13.5)
        else:
            py += rand.uniform(14.0, 26.0)

    # Cross streets wait at the light in staggered, slightly imperfect two-lane Midtown queues.
    for y in S.CROSS[:13]:
        for d in (-1, 1):
            for sublane in (0, 1):
                gap = 17.8 + rand.uniform(0.0, 2.6) + sublane * rand.uniform(1.2, 3.4)
                count = rand.randint(2, 4) if sublane == 0 else rand.randint(1, 3)
                for _ in range(count):
                    car, _ = instance(rand.choice(models), pair)
                    cx = S.mid(y) + d * gap
                    base_cy = y + d * (4.0 if y in (41, 211) else 2.1)
                    cy = base_cy + d * (sublane * 2.95) + rand.uniform(-0.38, 0.38)
                    car.location = (cx, cy, S.ground_z(cx, cy))
                    car.rotation_euler = (
                        0.0,
                        0.0,
                        d * pi / 2 + rand.uniform(-0.052, 0.052),
                    )
                    gap += rand.uniform(5.5, 9.6)
