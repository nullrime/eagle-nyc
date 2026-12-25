"""Hero action at West 57th Street. Local lengths in metres."""

import bpy, bmesh, random
import numpy as np
from math import sin, cos, pi, tau
from mathutils import Vector, Matrix
from vendor.bl import obj, mesh
import world as W
from world import Batch, solid
from flight import FPS, GRAB, FOOD, ease, pose
from blocks import layer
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
    # The left palm is in world space at the film's single grip target.
    p = (262.68, 237.805, GROUND)
    root = node("Lunch break", p)
    root.rotation_euler.z = 0.59
    head = node("Look up", (0, 0, 1.623), root)
    g = Batch()
    skin = solid("Sienna", (0.416, 0.187, 0.109), 0.49, mode="skin")
    lips = solid("Lips", (0.24, 0.065, 0.045), 0.52)
    canvas = solid("Waxed cotton", (0.103, 0.158, 0.147), 0.69, mode="plume")
    quilt = solid("Olive parka", (0.052, 0.098, 0.084), 0.62, mode="plume")
    denim = solid("Indigo", (0.024, 0.046, 0.09), 0.78, mode="plume")
    hat = solid("Wool rust", (0.49, 0.091, 0.022), 0.86, mode="plume")
    welt = solid("Rib knit", (0.235, 0.034, 0.007), 0.77, mode="plume")
    leather = solid("Boots", (0.105, 0.049, 0.024), 0.34)
    hair = solid("Chestnut", (0.042, 0.015, 0.008), 0.83, mode="plume")
    # CC0 MakeHuman hm08 head crop. Only vertices above the collar are present.
    v, f = layer("portrait")
    v = np.asarray(v)
    x, y, z = v.T
    verts = np.column_stack([x * 0.112, -(z - 0.53) * 0.102, (y - 7.15) * 0.107])
    me = mesh("Portrait", verts, f, mat=W.M[skin])
    ob = obj(me)
    ob.parent = head
    me.materials.append(W.M[lips])
    for face in me.polygons:
        c = face.center
        if abs(c.z + 0.058) < 0.009 and abs(c.x) < 0.032 and c.y < -0.102:
            face.material_index = 1
    sub = ob.modifiers.new("Cheek contours", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    tint = solid("Smoke lenses", (0.025, 0.038, 0.045), 0.16, 0.62)
    for k in (-1, 1):
        orb(g, skin, (k * 0.078, 0, -0.013), (0.016, 0.017, 0.031))
        orb(g, tint, (k * 0.038, -0.105, 0.007), (0.034, 0.009, 0.025), 24)
        tube(
            g,
            W.black,
            [
                (k * 0.069, -0.104, 0.011),
                (k * 0.077, -0.055, 0.019),
                (k * 0.084, 0.012, 0.014),
            ],
            [0.004] * 3,
        )
        tube(
            g,
            hair,
            [
                (k * 0.078, -0.033, 0.048),
                (k * 0.074, -0.039, -0.026),
                (k * 0.056, -0.069, -0.069),
                (k * 0.027, -0.091, -0.097),
                (0, -0.099, -0.104),
            ],
            [0.012, 0.013, 0.017, 0.021, 0.022],
            16,
        )
        tube(
            g,
            hair,
            [
                (0, -0.113, -0.043),
                (k * 0.023, -0.11, -0.045),
                (k * 0.04, -0.094, -0.058),
            ],
            [0.004, 0.008, 0.003],
        )
    g.rod(W.black, (-0.011, -0.11, 0.013), (0.011, -0.11, 0.013), 0.0035)
    body(
        g,
        hat,
        [
            (0.039, 0.094, 0.113, 0, 0),
            (0.082, 0.098, 0.118, 0, 0),
            (0.118, 0.089, 0.111, 0, 0.01),
            (0.155, 0.067, 0.088, -0.005, 0.028),
            (0.177, 0.035, 0.04, -0.017, 0.047),
            (0.183, 0.001, 0.001, -0.017, 0.05),
        ],
        48,
        0.014,
    )
    body(
        g,
        welt,
        [
            (0.029, 0.09, 0.11, 0, 0),
            (0.032, 0.101, 0.121, 0, 0),
            (0.076, 0.103, 0.119, 0, 0),
            (0.079, 0.094, 0.11, 0, 0),
        ],
        48,
    )
    for i in range(88):
        a = tau * i / 88
        g.rod(
            hat,
            (0.101 * cos(a), 0.12 * sin(a), 0.034),
            (0.103 * cos(a), 0.119 * sin(a), 0.076),
            0.00186,
            6,
        )
    finish(g, "Watch cap • sunglasses", head)
    animate(
        head,
        "rotation_euler",
        [
            (12.1, (0.18, 0, 0.72)),
            (14.34, (0.12, 0, -0.42)),
            (15.15, (0.23, -0.05, -0.38)),
            (15.41, (-0.1, 0.07, -0.15)),
            (15.66, (-0.35, 0.04, 0.37)),
            (16.08, (-0.19, 0, 1.5)),
        ],
    )
    for k in (-1, 1):
        orb(g, leather, (k * 0.153, -0.046, 0.077), (0.075, 0.153, 0.067))
        orb(g, W.black, (k * 0.153, -0.05, 0.033), (0.077, 0.16, 0.033))
        body(
            g,
            denim,
            [
                (0.087, 0.072, 0.076, 0.153 * k, 0),
                (0.15, 0.093, 0.092, 0.153 * k, 0),
                (0.37, 0.072, 0.09, 0.133 * k, 0.006),
                (0.51, 0.083, 0.091, 0.125 * k, -0.045),
                (0.77, 0.105, 0.114, 0.11 * k, 0),
                (0.98, 0.108, 0.13, 0.099 * k, 0),
            ],
            18,
            0.028,
        )
    body(
        g,
        quilt,
        [
            (0.77, 0.18, 0.134, 0, 0),
            (0.8, 0.247, 0.179, 0, 0),
            (0.93, 0.22, 0.171, 0, 0),
            (1.17, 0.213, 0.169, 0, 0),
            (1.36, 0.26, 0.162, 0, 0.009),
            (1.447, 0.244, 0.134, 0, 0),
            (1.50, 0.144, 0.115, 0, 0),
            (1.53, 0.1, 0.09, 0, 0),
        ],
        48,
        0.018,
    )
    body(
        g,
        canvas,
        [
            (1.36, 0.217, 0.193, 0, 0.045),
            (1.44, 0.184, 0.174, 0, 0.03),
            (1.543, 0.116, 0.131, 0, 0.009),
            (1.54, 0.065, 0.065, 0, 0),
        ],
        36,
        0.039,
    )
    tube(
        g,
        W.steel,
        [(0, -0.177, 0.81), (0, -0.177, 1.19), (0, -0.165, 1.36), (0, -0.114, 1.51)],
        [0.006] * 4,
    )
    for k in (-1, 1):
        tube(
            g,
            leather,
            [
                (k * 0.065, -0.14, 1.48),
                (k * 0.087, -0.166, 1.4),
                (k * 0.098, -0.18, 1.245),
            ],
            [0.005] * 3,
        )
    tube(
        g,
        canvas,
        [
            (-0.18, 0, 1.441),
            (-0.265, -0.002, 1.37),
            (-0.287, -0.045, 1.135),
            (-0.212, -0.129, 0.955),
        ],
        [0.071, 0.11, 0.086, 0.055],
        20,
    )
    orb(g, skin, (-0.212, -0.13, 0.955), (0.059, 0.045, 0.089))
    # Sleeve, wrist and fingers. Fingers peel back after the tray lifts.
    q = Matrix.Rotation(-0.59, 3, "Z") @ (Vector(FOOD) - Vector(p))
    wrist = q + Vector((-0.058, 0.101, -0.115))
    sleeve = [
        (0.166, 0, 1.436),
        (0.259, -0.055, 1.384),
        (0.288, -0.184, 1.205),
        (0.287, -0.221, 1.166),
        tuple(wrist + Vector((0, 0.042, -0.018))),
        tuple(wrist),
    ]
    tube(g, canvas, sleeve, [0.096, 0.107, 0.079, 0.089, 0.068, 0.047], 24)
    tube(g, quilt, sleeve[-2:], [0.071, 0.06], 20)
    finish(g, "Work coat • denim", root)
    hand = node("Palm", tuple(wrist), root)
    orb(g, skin, (0.031, -0.059, 0.024), (0.061, 0.09, 0.041), 18)
    for i in range(4):
        x = -0.012 + i * 0.028
        tube(
            g,
            skin,
            [
                (x, -0.097, 0.033),
                (x + 0.017, -0.152, 0.049),
                (x + 0.022, -0.164, 0.084),
                (x + 0.022, -0.157, 0.102),
            ],
            [0.018, 0.015, 0.012, 0.006],
            12,
        )
    tube(
        g,
        skin,
        [(0.07, -0.038, 0.017), (0.105, -0.069, 0.043), (0.104, -0.098, 0.097)],
        [0.026, 0.018, 0.012],
        12,
    )
    finish(g, "Fingers", hand)
    animate(
        hand,
        "rotation_euler",
        [(GRAB, (0, 0, 0)), (15.36, (0.26, 0.1, 0.09)), (15.59, (-0.1, 0.04, 0.21))],
    )


def meal():
    g = Batch()
    bread = solid("Toasted brioche", (0.853, 0.389, 0.092), 0.57, mode="skin")
    crumb = solid("Crumb", (0.94, 0.704, 0.355), 0.68)
    dog = solid("Frankfurter", (0.49, 0.092, 0.036), 0.29, mode="skin")
    mustard = solid("Mustard", (0.98, 0.62, 0.007), 0.27)
    tray = solid("Paper boat", (0.9, 0.845, 0.701), 0.57)
    for k in (-1, 1):
        orb(g, bread, (0, k * 0.026, 0), (0.111, 0.026, 0.034), 32)
        orb(g, crumb, (0, k * 0.019, 0.016), (0.102, 0.014, 0.0175), 24)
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
                0.011 * sin(187 * x),
                0.044 - 0.005 * (x / 0.114) ** 2 - 0.003 * sin(187 * x) ** 2,
            )
            for x in np.linspace(-0.1, 0.1, 100)
        ],
        [0.0033] * 100,
        8,
    )
    rnd = random.Random(101)
    for i in range(63):
        x = rnd.uniform(-0.082, 0.082)
        y = rnd.choice([-1, 1]) * 0.034 + rnd.uniform(-0.007, 0.007)
        orb(
            g,
            crumb,
            (x, y, 0.033 * (1 - (x / 0.112) ** 2) ** 0.5),
            (0.0023, 0.001, 0.001),
            6,
        )

    def rect(l, w, z):
        return [(x * l, y * w, z) for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]

    finish(g, "Lunch • mustard and bun", food := node("Lunch pivot"))
    g.loft(tray, rect(0.111, 0.046, -0.036), rect(0.126, 0.059, -0.014))
    g.loft(W.red, rect(0.126, 0.059, -0.014), rect(0.128, 0.061, -0.009))
    g.face(tray, *rect(0.111, 0.046, -0.036))
    finish(g, "Deli paper", food, False)
    return food


def catch_pose(t):
    p, R, _, _ = pose(t)
    # Extend from beneath the body with bounded reach. The toes do not
    # track the stationary bun from metres away. Load the grip at contact.
    extension = ease(t, 14.87, GRAB)
    tuck = ease(t, GRAB + 0.035, GRAB + 0.365)
    grip = FOOD - pose(GRAB)[0]
    rest = np.array([-0.112, -0.235, -0.367])
    unfolded = extension * (1 - tuck)
    clawpos = p + rest * (1 - unfolded) + grip * unfolded
    # The foot retracts backwards as the meal clears the hand.
    clawpos[1] -= 0.113 * ease(t, GRAB, GRAB + 0.055) * (1 - tuck)
    mealpos = FOOD.copy() if t < GRAB else clawpos.copy()
    return mealpos, clawpos


def grab():
    food = meal()
    amber = solid("Tarsus", (0.72, 0.31, 0.026), 0.54, mode="plume")
    claw = solid("Horn", (0.029, 0.023, 0.021), 0.31)
    g = Batch()
    foot = node("Grip")
    tube(
        g,
        amber,
        [
            (-0.131, -0.45, -0.044),
            (-0.135, -0.29, -0.078),
            (-0.08, -0.153, 0.038),
            (-0.023, -0.059, 0.087),
            (0, -0.02, 0.079),
        ],
        [0.052, 0.037, 0.024, 0.021, 0.025],
        16,
    )
    orb(g, amber, (0, -0.015, 0.077), (0.042, 0.034, 0.016))
    for j in range(19):
        u = j / 19
        orb(
            g,
            amber,
            (-0.089 + 0.058 * u, -0.164 + 0.097 * u, 0.014 + 0.063 * u),
            (0.026, 0.013, 0.016),
            12,
        )
    finish(g, "Scaled ankle", foot)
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
    for frame in range(421, 535):
        t = float(physical((frame - 1) / FPS))
        a, b = catch_pose(t)
        for o, pos in ((food, a), (foot, b)):
            o.location = pos
            o.keyframe_insert("location", frame=frame)
    # Hide before extension and after the foot folds under the breast.
    for o, t1 in [(foot, 14.81), (food, -2)]:
        animate(
            o,
            "scale",
            [
                (t1 - 0.1, (0.00001,) * 3),
                (t1, (1.0,) * 3),
                (15.60, (1.0,) * 3),
                (15.69, (0.00001,) * 3),
            ],
        )


def stage():
    man()
    grab()
