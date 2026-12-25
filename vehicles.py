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
    tall = style == "Crossover"
    axle = 1.38 if tall else 1.429
    half = 2.305 if tall else 2.371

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
        return width, belt, hem

    stations = set(i * 0.1 for i in range(-20, 21))
    for sign in (-1, 1):
        stations.update(
            sign * (half - d) for d in (0, 0.012, 0.04, 0.08, 0.14, 0.21, 0.29)
        )
        stations.update(sign * (axle + 0.39 * cos(pi * i / 24)) for i in range(25))
        stations.update(sign * axle + d for d in (-0.401, 0.401))
    last = None
    for y in sorted(stations):
        w, h, b = profile(y)
        side = [
            (w - 0.04, b),
            (w - 0.01, b + 0.026),
            (w, b + 0.05),
            (w + 0.005, 0.54 * b + 0.46 * h),
            (w, h - 0.083),
            (w - 0.036, h - 0.033),
            (w - 0.097, h - 0.005),
            (w * 0.48, h + 0.025),
        ]
        ring = (
            [(-x, y, z) for x, z in side]
            + [(0, y, h + 0.033)]
            + [(x, y, z) for x, z in reversed(side)]
        )
        if last:
            g.loft(paint, last, ring)
        if abs(abs(y) - half) < 1e-5:
            for a, c in zip(ring, ring[1:] + ring[:1]):
                if y < 0:
                    a, c = c, a
                g.face(paint, a, c, (0, y, 0.49), (0, y, 0.49))
        last = ring
    g.box(rubber, 0, 0, 0.434, 1.32, 4.43, 0.507)

    # Panorama glass, curved windscreens and inset roof. Rings go from
    # rear left around the perimeter, with a tighter radius at the roof.
    foot = (-2.141 if tall else -1.827, 1.205)
    top = (-1.895 if tall else -1.085, 0.408)
    height = 1.68 if tall else 1.477

    def roof(u, extra=0, overhang=0):
        w = 0.878 + 0.02 * tall - 0.194 * u + 0.032 * sin(pi * u) + overhang
        back = foot[0] + (top[0] - foot[0]) * u
        front = foot[1] + (top[1] - foot[1]) * u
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
        (0.36, 0, glass, 0),
        (0.7, 0, glass, 0),
        (0.938, 0, glass, 0),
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
                pillar = j in {1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 14, 15, 16, 20, 21, 22}
                g.face(paint if pillar else m, last[j - 1], last[j], row[j], row[j - 1])
        last = row
    for a, c in zip(last, last[1:] + last[:1]):
        g.face(paint, a, c, (0, -0.27, height + 0.077), (0, -0.27, height + 0.077))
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


def drive(model, pair, offset, y0, speed, keys, modulate=False):
    car, axles = instance(model, pair)
    slope = S.mid(1) - S.mid(0)
    yaw = -atan(slope)
    roll = road_crown_roll(S.mid(y0) + offset, y0)
    car.rotation_euler.z = yaw
    car.rotation_euler.y = roll
    cos_r = max(cos(roll), 1e-6)
    phase = (y0 * 0.17 + offset * 2.3) % tau
    mod_amp, mod_w = 0.58, 0.44
    axle_ys = [axle.location.y for axle in axles]
    # Share one exact travel distance between both axles and translation.
    # Negative rotation around X cancels +Y velocity at the contact patch.
    for frame, t in keys:
        if modulate:
            travel = speed * t + mod_amp * (sin(mod_w * t + phase) - sin(phase)) / mod_w
            accel = mod_amp * mod_w * cos(mod_w * t + phase)
        else:
            travel = t * speed
            accel = 0.0
        y = y0 + travel / hypot(1, slope)
        if frame > 1:
            heave, pitch = suspension(y, speed, phase)
            pitch -= 0.011 * accel
        else:
            heave, pitch = 0.0, 0.0
        x = S.mid(y) + offset
        gz = S.ground_z(x, y)
        car.location = (x, y, gz + heave)
        car.rotation_euler.x = pitch
        car.keyframe_insert("location", frame=frame)
        car.keyframe_insert("rotation_euler", index=0, frame=frame)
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
    # Stagger the platoons. Vehicles sharing a lane keep their separation.
    for lane, (dx, speed, anchor) in enumerate(
        [
            (-3.77, 6.6, 137.6),
            (0, 8.45, 97.5),
            (3.77, 7.15, 146.5),
            (7.5, 6.1, 112.0),
        ]
    ):
        y = anchor
        queue = []
        while y > 44:
            queue.append(y)
            y -= rand.uniform(14, 32)
        y = anchor + rand.uniform(19, 31)
        while y < 1390:
            queue.append(y)
            y += rand.uniform(14, 35)
        for i, y in enumerate(queue):
            hero_taxi = not lane and not i
            model = (
                models[0] if hero_taxi else rand.choice(models + models[:2])
            )
            drive(model, pair, dx, y, speed, keys, modulate=not hero_taxi)

    # Cross streets wait at the light, clear of the striped crossings.
    for y in S.CROSS[:13]:
        for d in (-1, 1):
            gap = 17.8 + rand.random()
            for i in range(rand.randint(2, 5)):
                car, _ = instance(rand.choice(models), pair)
                cx = S.mid(y) + d * gap
                cy = y + d * (4 if y == 211 else 2.1)
                car.location = (cx, cy, S.ground_z(cx, cy))
                car.rotation_euler.z = d * pi / 2 + rand.uniform(-0.022, 0.022)
                gap += rand.uniform(5.85, 8.7)
