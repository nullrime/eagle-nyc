"""Hero action at West 57th Street. Local lengths in metres."""

import bpy, bmesh, random
import numpy as np
from math import sin, cos, pi, tau, exp, atan2, hypot
from mathutils import Vector, Matrix
import world as W
from world import Batch, solid
from flight import FPS, GRAB, FOOD, ease, pose, dynamics
from timing import screen, physical

GROUND = 14.93


def node(name, xyz=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.location = xyz
    return ob


def finish(g, name, root=None, smooth=True):
    o = g.done(name)
    o.parent = root
    if smooth:
        # Batch emits independent face corners for hard-surface scenery.
        # Weld only these organic meshes so normals flow across adjacent faces.
        bm = bmesh.new()
        try:
            bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.000002)
            bm.to_mesh(o.data)
        finally:
            bm.free()
        o.data.update()
        o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool))
    return o


def orb(g, m, p, axes, n=14, rot=None):
    a, b, c = axes
    last = None
    for j in range(1 + n // 2):
        u = pi * (2 * j / n - 0.5)
        ring = []
        for i in range(n):
            v = Vector(
                (
                    a * cos(u) * cos(tau * i / n),
                    b * cos(u) * sin(tau * i / n),
                    c * sin(u),
                )
            )
            if rot is not None:
                v = rot @ v
            ring.append(tuple(Vector(p) + v))
        if last:
            g.loft(m, last, ring)
        last = ring


def tube(g, m, points, rr, n=10):
    last = None
    for i, p in enumerate(points):
        tangent = (
            Vector(points[min(i + 1, len(points) - 1)]) - Vector(points[max(i - 1, 0)])
        ).normalized()
        if i == 0:
            normal = tangent.orthogonal().normalized()
        else:
            normal = (normal - tangent * normal.dot(tangent)).normalized()
        bit = tangent.cross(normal)
        ring = [
            tuple(
                Vector(p) + rr[i] * (normal * cos(tau * j / n) + bit * sin(tau * j / n))
            )
            for j in range(n)
        ]
        if last:
            g.loft(m, last, ring)
        last = ring


def body(g, m, sections, n=28, fold=0.0):
    last = None
    for z, a, b, x, y in sections:
        ring = []
        for i in range(n):
            u = i * tau / n
            k = 1 + fold * (
                sin(u * 9 + z * 28)
                + 0.75 * sin(u * 13 - z * 14)
                + 0.46 * cos(u * 21 + z * 27)
            )
            ring.append((x + a * k * cos(u), y + b * k * sin(u), z))
        if last:
            g.loft(m, last, ring)
        last = ring


def animate(o, attr, values):
    for t, v in values:
        setattr(o, attr, v)
        o.keyframe_insert(attr, frame=screen(t) * FPS + 1)


def man():
    from customer import man as build_customer

    return build_customer()


def meal(tray_pivot):
    g = Batch()
    bread = solid("Toasted brioche", (0.853, 0.389, 0.092), 0.57, mode="roll")
    crumb = solid("Crumb", (0.94, 0.704, 0.355), 0.68)
    dog = solid("Frankfurter", (0.49, 0.092, 0.036), 0.29, mode="grilled")
    mustard = solid("Mustard", (0.98, 0.62, 0.007), 0.27)
    tray = solid("Paper boat", (0.9, 0.845, 0.701), 0.57, mode="paper")
    for k in (-1, 1):
        # A soft roll has a flat bottom and nearly straight sides between
        # the two pinched ends. Vary the crust radius along the split.
        last = None
        for j in range(65):
            t = 2 * j / 64 - 1
            r = (1 - 0.9999 * t**6) ** 0.41
            ring = []
            for l in range(32):
                phi = tau * l / 32
                corrugation = 0.00068 * sin(32 * t + 2 * phi) + 0.0004 * cos(
                    41 * t - phi
                )
                y = 0.026 * k + (0.0265 + corrugation) * r * cos(phi)
                z = max(-0.034, (0.038 + corrugation) * r * sin(phi)) - 0.001
                ring.append((0.111 * t, y, z))
            if last:
                g.loft(bread, last, ring)
            last = ring
        orb(g, crumb, (0, k * 0.016, 0.017), (0.103, 0.013, 0.0175), 28)
    tube(
        g,
        dog,
        [
            (x, 0, 0.025 - 0.005 * (x / 0.114) ** 2)
            for x in np.linspace(-0.114, 0.114, 13)
        ],
        [0.013] + [0.019] * 11 + [0.013],
        20,
    )
    for k in (-1, 1):
        orb(g, dog, (k * 0.112, 0, 0.02), (0.011, 0.015, 0.015), 16)
    tube(
        g,
        mustard,
        [
            (
                x,
                0.0105 * sin(170 * x + 0.29 * cos(72 * x)),
                0.044
                - 0.005 * (x / 0.114) ** 2
                - 0.0028 * sin(170 * x + 0.29 * cos(72 * x)) ** 2,
            )
            for x in np.linspace(-0.1, 0.1, 100)
        ],
        [0.00335 + 0.0007 * cos(j * 0.28) for j in range(100)],
        8,
    )
    rnd = random.Random(101)
    for i in range(63):
        x = rnd.uniform(-0.082, 0.082)
        y = rnd.choice([-1, 1]) * 0.035 + rnd.uniform(-0.009, 0.009)
        orb(
            g,
            crumb,
            (
                x,
                y,
                0.0374
                * ((1 - (x / 0.112) ** 6) ** 0.82 - ((abs(y) - 0.026) / 0.0265) ** 2)
                ** 0.5,
            ),
            (0.0023, 0.001, 0.001),
            6,
        )

    def boat_ring(l, w, z, nx=6, ny=3):
        pts = []
        for i in range(nx):
            pts.append(((-1 + 2 * i / nx) * l, -w, z))
        for j in range(ny):
            pts.append((l, (-1 + 2 * j / ny) * w, z))
        for i in range(nx):
            pts.append(((1 - 2 * i / nx) * l, w, z))
        for j in range(ny):
            pts.append((-l, (1 - 2 * j / ny) * w, z))
        return pts

    finish(g, "Lunch • mustard and bun", food := node("Lunch pivot"))
    base_ring = boat_ring(0.111, 0.046, -0.036)
    mid_ring = boat_ring(0.126, 0.059, -0.014)
    lip_ring = boat_ring(0.128, 0.061, -0.009)
    g.loft(tray, base_ring, mid_ring)
    g.loft(W.red, mid_ring, lip_ring)
    # Tile 6x3 quad grid across the paper boat floor (Batch.face expects 4-vertex quads)
    nx, ny = 6, 3
    for i in range(nx):
        x0 = (-1 + 2 * i / nx) * 0.111
        x1 = (-1 + 2 * (i + 1) / nx) * 0.111
        for j in range(ny):
            y0 = (-1 + 2 * j / ny) * 0.046
            y1 = (-1 + 2 * (j + 1) / ny) * 0.046
            g.face(tray, (x0, y0, -0.036), (x1, y0, -0.036), (x1, y1, -0.036), (x0, y1, -0.036))
    # A few crumbs and a streak of mustard remain on the paper.
    for i in range(13):
        x = rnd.uniform(-0.088, 0.086)
        y = rnd.uniform(-0.033, 0.035)
        orb(g, crumb, (x, y, -0.035), (0.0023, 0.0013, 0.0009), 8)
    for i in range(4):
        orb(
            g,
            mustard,
            (0.059 - i * 0.006, 0.023 - i * 0.002, -0.035),
            (0.008 - i * 0.0015, 0.003 - i * 0.0005, 0.0011),
            10,
        )
    deli = finish(g, "Deli paper", tray_pivot, False)
    # Procedural rim pinch/crumple shape key during snatch recoil (frames 481-484)
    deli.shape_key_add(name="Basis", from_mix=False)
    pinch = deli.shape_key_add(name="SnatchPinch", from_mix=False)
    for v in pinch.data:
        x, y, z = v.co.x, v.co.y, v.co.z
        if z <= -0.0345:
            continue
        rim = min(1.0, max(0.0, (z + 0.036) / 0.027)) ** 1.35
        # Fingertip pinch near center of long walls + asymmetric corner buckle
        center_focus = exp(-((x / 0.065) ** 2))
        y_inward = -y * (0.19 * center_focus + 0.04) * rim
        corner_flare = 0.0055 * (1.0 - center_focus) * rim * (1 if y >= 0 else -1)
        crease_z = (
            -0.0042 * center_focus
            + 0.0032 * sin(x * 42.0 + (0.7 if y >= 0 else -0.4))
        ) * rim
        x_tuck = -x * 0.025 * (1.0 - center_focus) * rim
        v.co.x = x + x_tuck
        v.co.y = y + y_inward + corner_flare
        v.co.z = z + crease_z
    for frame, val in ((479, 0.0), (481, 0.38), (484, 1.0), (495, 0.78)):
        pinch.value = val
        pinch.keyframe_insert("value", frame=frame)
    return food


def tray_pose(t):
    # He is still lifting the food when it is snatched. The empty tray
    # follows his startled hand down against his shirt after release.
    lift = ease(t, 14.33, 15.28)
    end = ease(GRAB, 14.33, 15.28)
    recoil = ease(t, 15.219, 15.404)
    settle = ease(t, 15.404, 15.77)
    offset = np.array([0.124, -0.012, -0.342]) * (1 - min(lift, end) / end)
    offset += (
        np.array([-0.103, 0.019, -0.234]) * recoil
        + np.array([0.039, -0.041, -0.111]) * settle
    )
    angles = (
        0.03 * lift - 0.34 * recoil + 0.23 * settle,
        0.21 * lift - 0.23 * recoil,
        0.28 - 0.32 * lift + 0.55 * recoil,
    )
    if t > GRAB:
        dt = t - GRAB
        impulse = (dt * 14.0) * exp(-9.5 * dt)
        osc = exp(-7.2 * dt) * sin(27.5 * dt) * min(1.0, dt / 0.025)
        offset = offset + np.array([0.014, -0.009, -0.038]) * impulse
        offset = offset + np.array([0.007, 0.005, 0.012]) * osc
        angles = (
            angles[0] + 0.22 * impulse - 0.11 * osc,
            angles[1] + 0.13 * impulse + 0.08 * osc,
            angles[2] - 0.26 * impulse + 0.14 * osc,
        )
    return FOOD + offset, angles


def catch_pose(t):
    p, R, _, _ = pose(t)
    # Extend from beneath the body with bounded reach. The toes do not
    # follow the bun during the approach. Lift the bun clear of the tray.
    extension = ease(t, 14.87, GRAB)
    tuck = ease(t, GRAB + 0.035, GRAB + 0.365)
    grip = FOOD - pose(GRAB)[0]
    rest = np.array([-0.112, -0.235, -0.367])
    unfolded = extension * (1 - tuck)
    clawpos = p + rest * (1 - unfolded) + grip * unfolded
    # The foot retracts backwards as the meal clears the hand.
    clawpos[1] -= 0.113 * ease(t, GRAB, GRAB + 0.055) * (1 - tuck)
    clawpos[2] += 0.067 * ease(t, GRAB, GRAB + 0.026) * (1 - tuck)
    mealpos = tray_pose(t)[0] if t < GRAB else clawpos.copy()
    return mealpos, clawpos


def grab(tray):
    food = meal(tray)
    amber = solid("Tarsus", (0.37, 0.157, 0.011), 0.54, mode="plume")
    claw = solid("Horn", (0.013, 0.010, 0.009), 0.31)
    g = Batch()
    foot = node("Grip")
    # Taper from the feathered leg into the exposed, scaled tarsus.
    plumage = [
        solid(
            "Leg feathers " + str(i),
            (0.031 + 0.009 * i, 0.017 + 0.005 * i, 0.009 + 0.003 * i),
            0.76,
            mode="plume",
        )
        for i in range(4)
    ]
    tube(
        g,
        plumage[0],
        [
            (-0.211, -0.725, -0.097),
            (-0.169, -0.563, -0.067),
            (-0.131, -0.45, -0.044),
            (-0.135, -0.29, -0.078),
            (-0.118, -0.235, -0.04),
            (-0.106, -0.204, -0.009),
        ],
        [0.077, 0.069, 0.060, 0.047, 0.039, 0.028],
        24,
    )
    rng = random.Random(920)
    axis = Vector((0.35, 0.78, 0.56)).normalized()
    across = Vector((1, -0.35 / 0.78, 0)).normalized()
    up = across.cross(axis)
    for tier in range(3):
        for j in range(19):
            a = tau * (j + 0.41 * tier) / 19
            d = across * cos(a) + up * sin(a)
            origin = Vector((-0.131, -0.286, -0.074)) + axis * (0.029 * tier)
            length = rng.uniform(0.069, 0.092)
            tangent = axis.cross(d).normalized()
            rot = Matrix([tangent, axis, d]).transposed()
            orb(
                g,
                rng.choice(plumage),
                origin + axis * (length * 0.49) + d * (0.044 - 0.005 * tier),
                (0.012, length * 0.55, 0.006),
                14,
                rot,
            )
    tube(
        g,
        amber,
        [
            (-0.125, -0.26, -0.063),
            (-0.105, -0.206, -0.009),
            (-0.080, -0.153, 0.038),
            (-0.046, -0.099, 0.070),
            (-0.023, -0.059, 0.087),
            (0, -0.02, 0.079),
        ],
        [0.026, 0.023, 0.020, 0.019, 0.019, 0.025],
        22,
    )
    orb(g, amber, (0, -0.012, 0.077), (0.047, 0.036, 0.018), 24)
    scales = [
        solid(
            "Scute " + str(i),
            (0.45 + 0.047 * i, 0.202 + 0.032 * i, 0.021 + 0.005 * i),
            0.48,
            mode="plume",
        )
        for i in range(4)
    ]
    # Broad overlapping scales on the front and narrow lateral plates.
    for a, b, ra, rb, rows in [
        ((-0.107, -0.206, -0.009), (-0.080, -0.153, 0.038), 0.023, 0.020, 10),
        ((-0.080, -0.153, 0.038), (-0.046, -0.099, 0.070), 0.020, 0.019, 10),
        ((-0.046, -0.099, 0.070), (-0.023, -0.059, 0.087), 0.019, 0.019, 7),
    ]:
        axis = (Vector(b) - Vector(a)).normalized()
        across = axis.cross(Vector((0, 0, 1))).normalized()
        up = across.cross(axis)
        for j in range(rows):
            t = j / rows
            p = Vector(a).lerp(Vector(b), t)
            for theta in [-1.25, 0, 1.25]:
                d = up * cos(theta) + across * sin(theta)
                rot = Matrix([axis.cross(d), axis, d]).transposed()
                orb(
                    g,
                    rng.choice(scales),
                    p + d * ((1 - t) * ra + t * rb) * 0.89,
                    (0.013, 0.0057, 0.0045),
                    12,
                    rot,
                )
    finish(g, "Scaled ankle", foot)
    from plumage import leggings

    leggings(foot, plumage + [solid("Sunlit down", (0.155, 0.084, 0.039), 0.69)])
    for x, s in [(-0.038, 1), (0.001, 1), (0.04, 1), (-0.013, -1)]:
        digit = node("Flexing toe", (x, 0, 0.078), foot)
        tube(
            g,
            amber,
            [
                (0, 0, 0),
                (x * 0.13, s * 0.026, -0.008),
                (x * 0.17, s * 0.046, -0.024),
                (x * 0.13, s * 0.053, -0.044),
            ],
            [0.015, 0.012, 0.012, 0.009],
            12,
        )
        # Digital pads over the knuckles and a darker keratin sheath.
        for j in range(7):
            t = j / 7
            orb(
                g,
                rng.choice(scales),
                (
                    x * 0.155 * t,
                    s * (0.004 + 0.044 * t),
                    0.011 - 0.021 * t * t - 0.004 * t,
                ),
                (0.012 - 0.003 * t, 0.006, 0.004),
                12,
            )
        orb(g, claw, (x * 0.13, s * 0.053, -0.044), (0.010, 0.009, 0.010), 14)
        tube(
            g,
            claw,
            [
                (x * 0.13, s * 0.053, -0.043),
                (0, s * 0.056, -0.059),
                (0, s * 0.049, -0.08),
                (0, s * 0.032, -0.091),
            ],
            [0.009, 0.008, 0.004, 0.0002],
            12,
        )
        finish(g, "Curved talon", digit)
        animate(
            digit,
            "rotation_euler",
            [(14.88, (s * 1.1, 0, 0)), (15.18, (s * 0.75, 0, 0)), (15.23, (0, 0, 0))],
        )
    grab_angle = tray_pose(GRAB)[1]
    for frame in range(395, 535):
        t = float(physical((frame - 1) / FPS))
        a, b = catch_pose(t)
        if t <= GRAB:
            angle = tray_pose(t)[1]
            food.rotation_euler = angle
            foot.rotation_euler = angle
        else:
            dt = t - GRAB
            _, v, _ = dynamics(t)
            drag_ramp = ease(t, GRAB, GRAB + 0.42)
            swing = exp(-3.4 * dt) * sin(9.8 * dt) * min(1.0, dt / 0.04)
            air_pitch = atan2(-v[2], hypot(v[0], v[1]))
            food.rotation_euler = (
                grab_angle[0] + drag_ramp * (0.55 * air_pitch) + 0.18 * swing,
                grab_angle[1] + 0.09 * swing + 0.06 * drag_ramp,
                grab_angle[2] + drag_ramp * 0.14 - 0.07 * swing,
            )
            foot.rotation_euler = grab_angle
        food.keyframe_insert("rotation_euler", frame=frame)
        foot.keyframe_insert("rotation_euler", frame=frame)
        for o, pos in ((food, a), (foot, b)):
            o.location = pos
            o.keyframe_insert("location", frame=frame)
    animate(
        foot,
        "scale",
        [
            (14.71, (0.00001,) * 3),
            (14.81, (1.0,) * 3),
            (15.60, (1.0,) * 3),
            (15.69, (0.00001,) * 3),
        ],
    )
    animate(
        food,
        "scale",
        [
            (-2.1, (0.00001,) * 3),
            (-2.0, (1.0,) * 3),
            (GRAB, (1.0,) * 3),
            (GRAB + 0.018, (1.03, 0.94, 0.95)),
            (GRAB + 0.11, (1.01, 0.97, 0.98)),
            (15.60, (1.01, 0.97, 0.98)),
            (15.69, (0.00001,) * 3),
        ],
    )


def stage():
    grab(man())
