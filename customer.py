"""One continuous scanned surface for the customer. See DATA.md for credits."""

from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Matrix
from vendor.bl import material, obj
from world import Batch, solid
from action import GROUND, finish, orb, tube, node, animate, tray_pose
from flight import ease
from timing import physical, FPS

DATA = Path(__file__).resolve().parent / "data"
ORIGIN = (262.784, 237.711, GROUND)
TURN = 0.68
GRIP_OFFSET = Vector((0.058, -0.101, 0.104))


def gaze(n, base):
    """Iris and lid detail on the deforming scan in rest-pose metres."""
    eye = n.n("ShaderNodeAttribute", attribute_name="Orbital detail").outputs["Vector"]
    x, z, front = n.n("ShaderNodeSeparateXYZ", {0: eye}).outputs[:]

    def distance(u, v):
        q = n.n("ShaderNodeCombineXYZ", {0: u, 1: v})
        return n.n("ShaderNodeVectorMath", {0: q}, operation="LENGTH").outputs["Value"]

    def key(values):
        v = n.n("ShaderNodeValue").outputs[0]
        for frame, value in values:
            v.default_value = value
            v.keyframe_insert("default_value", frame=frame)
        return v

    # He follows his lunch, then looks up and squints as the talons pass.
    openness = key(
        [
            (395, 0.65),
            (468, 0.68),
            (477, 1.0),
            (482, 0.89),
            (486, 0.14),
            (490, 0.12),
            (498, 0.85),
        ]
    )
    gaze_x = key(
        [(395, -0.0012), (465, -0.0012), (475, 0.0022), (484, 0.0035), (492, 0.006)]
    )
    gaze_z = key(
        [(395, -0.0018), (465, -0.0017), (475, 0.0007), (484, 0.0025), (492, 0.003)]
    )
    a = n.m("DIVIDE", x, 0.0152)
    height = n.m("MULTIPLY", openness, 0.0057)
    contour = n.m(
        "ADD", n.m("MULTIPLY", a, a), n.m("DIVIDE", n.m("ABSOLUTE", z), height)
    )
    iris_x = n.m("SUBTRACT", x, gaze_x)
    iris_z = n.m("SUBTRACT", z, gaze_z)
    r = distance(iris_x, iris_z)
    eye_color = n.ramp(
        n.m("MULTIPLY", r, 100),
        [
            (0, (0.003, 0.002, 0.001)),
            (0.23, (0.006, 0.004, 0.002)),
            (0.33, (0.065, 0.038, 0.019)),
            (0.47, (0.036, 0.022, 0.015)),
            (0.525, (0.009, 0.006, 0.003)),
            (0.57, (0.285, 0.218, 0.179)),
            (1, (0.29, 0.21, 0.17)),
        ],
    )
    shine = distance(n.m("ADD", iris_x, 0.0017), n.m("SUBTRACT", iris_z, 0.0017))
    catchlight = n.rng(shine, 0.0004, 0.00142, 1, 0, True)
    eye_color = n.mix(catchlight, eye_color, (1.24, 1.11, 0.92, 1))
    out = n.mix(
        n.m("MULTIPLY", front, n.rng(contour, 0.89, 1.58, 1, 0, True)),
        base,
        (0.03, 0.012, 0.007, 1),
    )
    return n.mix(
        n.m("MULTIPLY", front, n.rng(contour, 0.68, 1.03, 1, 0, True)), out, eye_color
    )


def eyewear(g):
    rim = solid("Havana frames", (0.035, 0.017, 0.007), 0.21, 0.21)
    gold = solid("Hinge pins", (0.39, 0.272, 0.149), 0.26, 0.78)
    for k in (-1, 1):
        cx = 0.005 + k * 0.0325
        z = 1.711 - 0.002 * k

        def point(a):
            x = 0.0275 * np.sign(np.cos(a)) * abs(np.cos(a)) ** 0.81
            y = -0.113 + 0.005 * k * x / 0.0275
            v = np.sin(a)
            return (cx + x, y, z + 0.0208 * np.sign(v) * abs(v) ** 0.83 - 0.05 * x)

        pts = [point(i * np.pi / 28) for i in range(57)]
        tube(
            g,
            rim,
            pts,
            [
                0.00145 + 0.00092 * max(0, float(np.sin(i * np.pi / 28)))
                for i in range(57)
            ],
            8,
        )
        piping(
            g,
            rim,
            [
                (cx + k * 0.026, -0.108, z + 0.007),
                (0.005 + k * 0.065, -0.107, z + 0.008),
                (0.005 + k * 0.076, -0.073, z + 0.006),
                (0.008 + k * 0.088, -0.003, z - 0.001),
                (0.008 + k * 0.089, 0.017, z - 0.019),
            ],
            0.0024,
        )
        orb(g, gold, (cx + k * 0.029, -0.111, z + 0.008), (0.002, 0.0008, 0.0012), 10)
    piping(
        g,
        rim,
        [
            (-0.002, -0.116, 1.716),
            (0.001, -0.121, 1.719),
            (0.009, -0.121, 1.719),
            (0.012, -0.116, 1.715),
        ],
        0.0019,
    )


def fabric_and_skin():
    mat, n = material("Lunch break • adapted from De Artis Digitale")
    if n is None:
        return mat
    texture = bpy.data.images.load(str(DATA / "lunch.jpg"), check_existing=True)
    texture.pack()
    base = n.n("ShaderNodeTexImage", image=texture).outputs["Color"]
    # The source texture contains cool ambient light. Warm it for Cycles
    # and keep the shirt rougher than skin under the overcast sky.
    color = n.n(
        "ShaderNodeVectorMath", {0: base, 1: (1.75, 1.08, 0.90)}, operation="MULTIPLY"
    )
    # The source texture contains a fixed row of bright teeth. As the jaw
    # drops, shade the opening between the lips in the scan's rest coordinates.
    mouth = n.n("ShaderNodeAttribute", attribute_name="Lip coordinates").outputs[
        "Vector"
    ]
    span = n.n("ShaderNodeVectorMath", {0: mouth}, operation="LENGTH").outputs["Value"]
    shade = n.rng(span, 0.71, 1.08, 1.0, 0.0, True)
    depth = n.mix(
        n.rng(span, 0.2, 0.96), (0.009, 0.0015, 0.0017, 1), (0.063, 0.011, 0.008, 1)
    )
    color = gaze(n, n.mix(shade, color, depth))
    r, _, b = n.n("ShaderNodeSeparateXYZ", {0: color}).outputs[:]
    warm = n.m("GREATER_THAN", r, b)
    coord = n.n("ShaderNodeTexCoord").outputs["Generated"]
    grain = n.n(
        "ShaderNodeTexNoise", {"Vector": coord, "Scale": 670, "Detail": 2.5}
    ).outputs["Fac"]
    skin_rough = n.rng(grain, 0.18, 0.82, 0.38, 0.56, True)
    rough = n.m("MULTIPLY_ADD", warm, n.m("SUBTRACT", skin_rough, 0.85), 0.85)
    normal = n.n(
        "ShaderNodeBump", {"Height": grain, "Distance": 0.00029, "Strength": 0.23}
    )
    surface = n.n(
        "ShaderNodeBsdfPrincipled",
        {
            "Base Color": color,
            "Roughness": rough,
            "Normal": normal,
            "Subsurface Weight": n.m("MULTIPLY", warm, 0.15),
            "Subsurface Scale": 0.007,
            "Subsurface Radius": (1.0, 0.38, 0.22),
            "Coat Weight": n.m("MULTIPLY", warm, 0.09),
            "Coat Roughness": 0.34,
            "Sheen Weight": n.m("MULTIPLY", n.m("SUBTRACT", 1.0, warm), 0.32),
            "Sheen Roughness": 0.65,
        },
    )
    n.n("ShaderNodeOutputMaterial", {"Surface": surface})
    return mat


def smooth(a, b, z):
    w = np.clip((z - a) / (b - a), 0, 1)
    return w * w * (3 - 2 * w)


def bend(body, controller, weight):
    group = body.vertex_groups.new(name=controller.name)
    levels = np.rint(weight * 128).astype(int)
    for level in np.unique(levels[levels > 0]):
        group.add(
            np.flatnonzero(levels == level).tolist(), float(level) / 128, "REPLACE"
        )
    mod = body.modifiers.new(controller.name, "HOOK")
    mod.object = controller
    mod.vertex_group = group.name
    # Controllers and surface share the same root. Binding in rest space
    # keeps the origin independent of the street's large world coordinates.
    mod.matrix_inverse = Matrix.Translation(-controller.location)
    mod.falloff_type = "NONE"


def reaction(body, xyz):
    """Raise the brows and relax the scanned grin as the bird comes into view."""
    x, y, z = xyz.T
    mid = np.abs(x - 0.011)
    cheek = smooth(-0.04, -0.09, y)
    corners = (
        np.exp(-(((mid - 0.031) / 0.021) ** 2) - ((z - 1.639) / 0.023) ** 2) * cheek
    )
    brow = np.exp(-(((mid - 0.034) / 0.025) ** 2) - ((z - 1.732) / 0.017) ** 2) * cheek
    jaw = (
        smooth(1.637, 1.619, z)
        * smooth(1.55, 1.60, z)
        * smooth(0.069, 0.018, np.abs(x - 0.003))
        * cheek
    )
    # Softened aperture falloff below the upper-lip seam so no scan tab dips into the mouth.
    aperture = (
        np.exp(-(((x - 0.003) / 0.022) ** 2) - ((z - 1.632) / 0.010) ** 2) * cheek
    )
    body.shape_key_add(name="Rest")
    key = body.shape_key_add(name="Notice the eagle")
    altered = xyz.copy()
    altered[:, 2] += 0.006 * brow - 0.009 * corners - 0.011 * jaw
    altered[:, 0] -= 0.004 * corners * np.sign(x - 0.011)
    altered[:, 1] += 0.0032 * aperture + 0.002 * jaw
    key.data.foreach_set("co", altered.ravel())
    animate(
        key,
        "value",
        [(13.94, 0.10), (15.075, 0.16), (15.22, 1.0), (15.49, 0.89)],
    )
    # Post-snatch startle jaw drop and brow flinch (frames 482-490).
    # Keep the extra mandible drop strictly below the upper-lip seam (z < 1.628)
    # with zero extra aperture pull so no upper-lip scan sliver stretches across the mouth.
    chin_jaw = (
        smooth(1.628, 1.608, z)
        * smooth(1.545, 1.595, z)
        * smooth(0.068, 0.022, np.abs(x - 0.003))
        * cheek
    )
    flinch_key = body.shape_key_add(name="Snatch flinch")
    flinched = xyz.copy()
    flinched[:, 2] += 0.005 * brow - 0.004 * corners - 0.007 * chin_jaw
    flinched[:, 0] -= 0.002 * corners * np.sign(x - 0.011)
    flinched[:, 1] += 0.002 * chin_jaw
    flinch_key.data.foreach_set("co", flinched.ravel())
    animate(
        flinch_key,
        "value",
        [(15.200, 0.0), (15.208, 0.32), (15.222, 1.0), (15.255, 0.82), (15.32, 0.45)],
    )


def crown(upper, head):
    # The scanner missed the top of the head. Close the crown beneath
    # the rim of the original texture, following the neck and spine.
    g = Batch()
    sun = solid("Crown", (0.251, 0.114, 0.066), 0.54, mode="skin")
    yarn = solid("Watch cap • navy", (0.019, 0.032, 0.048), mode="knit")
    seam = solid("Watch cap • turned hem", (0.035, 0.05, 0.077), mode="knit")
    # Knit crown with a rolled cuff, worn high above the eyebrows.
    last = None
    for z, rx, ry, m in [
        (1.744, 0.078, 0.096, seam),
        (1.746, 0.092, 0.109, seam),
        (1.753, 0.095, 0.114, seam),
        (1.784, 0.094, 0.112, seam),
        (1.791, 0.091, 0.109, seam),
        (1.791, 0.085, 0.104, seam),
        (1.798, 0.084, 0.103, yarn),
        (1.82, 0.077, 0.096, yarn),
        (1.843, 0.064, 0.078, yarn),
        (1.858, 0.042, 0.062, yarn),
        (1.868, 0.023, 0.04, yarn),
        (1.868, 0.005, 0.006, yarn),
        (1.866, 0.0, 0.0, yarn),
    ]:
        row = []
        for i in range(96):
            a = 2 * np.pi * i / 96
            fold = 1 + 0.027 * np.cos(5 * a + 11 * z) + 0.011 * np.sin(12 * a + 51 * z)
            row.append(
                (
                    0.01 + rx * np.cos(a) * fold,
                    0.012 + ry * np.sin(a) * fold + (z - 1.744) * 0.13,
                    z - 0.017 * np.sin(a) + 0.0023 * np.sin(4 * a + 12 * z),
                )
            )
        if last:
            g.loft(m, last, row)
        last = row
    orb(g, sun, (0.011, 0.015, 1.715), (0.080, 0.094, 0.106), 56)
    eyewear(g)
    patch = finish(g, "Crown repair", upper)
    turn = patch.constraints.new("COPY_ROTATION")
    turn.target = head
    turn.owner_space = turn.target_space = "LOCAL"
    # Rotate about the neck rather than the feet.
    patch.location = head.location
    patch.data.transform(Matrix.Translation(-head.location))


def costume(root, waist, head, sleeve):
    with np.load(DATA / "lunch.npz", allow_pickle=False) as data:
        xyz = data["xyz"].astype(np.float32) / 10000
        tri = data["tri"]
        uv = data["uv"].astype(np.float32) / 65535
    # Tuck the broken scan boundary just under the crown repair.
    xyz[:, 2] -= 0.012 * smooth(1.78, 1.813, xyz[:, 2])
    me = bpy.data.meshes.new("Customer scan")
    me.from_pydata(xyz.tolist(), [], tri.tolist())
    me.uv_layers.new().data.foreach_set("uv", uv.ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(tri), bool))
    local = me.attributes.new("Lip coordinates", "FLOAT_VECTOR", "POINT")
    lip = (xyz - np.array([0.003, -0.106, 1.635])) / np.array([0.026, 0.026, 0.0065])
    local.data.foreach_set("vector", lip.astype(np.float32).ravel())
    coords = me.attributes.new("Orbital detail", "FLOAT_VECTOR", "POINT")
    x, y, z = xyz.T
    k = np.where(x < 0.005, -1.0, 1.0)
    dx = x - 0.005 - k * 0.0325
    orbital = np.column_stack(
        [dx, z - 1.711 + k * 0.002 + 0.115 * k * dx, smooth(-0.04, -0.075, y)]
    )
    coords.data.foreach_set("vector", orbital.astype(np.float32).ravel())
    me.materials.append(fabric_and_skin())
    me.update()
    body = obj(me)
    body.parent = root
    reaction(body, xyz)
    x, y, z = xyz.T
    # Neck moves first. The waist carries both the head and the shoulders.
    bend(
        body,
        sleeve,
        smooth(0.145, 0.26, x) * smooth(1.151, 1.255, z) * smooth(1.545, 1.305, z),
    )
    bend(body, head, smooth(1.495, 1.605, z) * smooth(0.18, 0.108, np.abs(x)))
    bend(body, waist, smooth(0.83, 1.185, z))
    return body


def make_arm():
    # Build each limb in bone coordinates, with the local Z axis along the bone.
    skin = solid("Hand", (0.312, 0.179, 0.118), 0.52, mode="skin")
    g = Batch()
    arm = node("Upper arm")
    fore = node("Elbow")
    for parent, label, rings in [
        (
            arm,
            "Biceps",
            [
                (0.083, 0.012),
                (0.125, 0.031),
                (0.179, 0.049),
                (0.236, 0.052),
                (0.297, 0.047),
                (0.316, 0.0465),
            ],
        ),
        (
            fore,
            "Forearm",
            [
                (0, 0.0465),
                (0.058, 0.051),
                (0.112, 0.051),
                (0.194, 0.041),
                (0.26, 0.033),
                (0.295, 0.031),
                (0.316, 0.025),
            ],
        ),
    ]:
        piping(g, skin, [(0, 0, z) for z, r in rings], [r for z, r in rings], 32)
        if parent == fore:
            orb(g, skin, (0, 0, 0), (0.0465, 0.0465, 0.0465), 32)
            orb(g, skin, (0, 0, 0.298), (0.033, 0.032, 0.032), 20)
        finish(g, label, parent)
    wrist = Vector((0, 0, 0.298))
    # The original scan has a watch. Rebuild the band on the posed wrist.
    strap = solid("Watch strap", (0.021, 0.013, 0.008), 0.56)
    steel = solid("Watch bezel", (0.42, 0.43, 0.45), 0.23, 0.87)
    dial = solid("Dial", (0.007, 0.012, 0.02), 0.2, 0.35)
    centre = wrist + Vector((0, 0, -0.038))
    axis = Vector((0, 0, 1))
    side = Vector((1, 0, 0))
    down = axis.cross(side).normalized()
    g.rod(strap, centre - 0.012 * axis, centre + 0.012 * axis, 0.0365, 48)
    g.rod(steel, centre + 0.032 * down, centre + 0.039 * down, 0.021, 48)
    orb(
        g,
        dial,
        centre + 0.039 * down,
        (0.0195, 0.0195, 0.002),
        32,
        Matrix([side, axis, down]).transposed(),
    )
    for needle in [side * 0.014, axis * 0.010]:
        base = centre + 0.041 * down
        g.rod(steel, base, base + needle, 0.0008, 6)
    finish(g, "Wristwatch", fore)
    return arm, fore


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


def palm():
    g = Batch()
    skin = solid("Hand", (0.312, 0.179, 0.118), 0.52, mode="skin")
    nail = solid("Nails", (0.606, 0.316, 0.207), 0.37)
    hand = node("Bend wrist")
    orb(g, skin, (0.032, -0.062, 0.031), (0.047, 0.079, 0.031), 24)
    piping(
        g,
        skin,
        [(0.0, 0.022, -0.008), (0.002, 0, 0.003), (0.017, -0.037, 0.021)],
        [0.027, 0.031, 0.035],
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
            (0.09, -0.043, 0.044),
            (0.106, -0.047, 0.072),
            (0.118, -0.053, 0.091),
            (0.120, -0.052, 0.097),
        ],
        [0.024, 0.018, 0.014, 0.009, 0.001],
        14,
    )
    finish(g, "Fingers and thumb", hand)
    return hand


def orient(bone, origin, axis, frame):
    bone.location = origin
    bone.rotation_mode = "QUATERNION"
    q = axis.to_track_quat("Z", "Y")
    q.make_compatible(bone.rotation_quaternion)
    bone.rotation_quaternion = q
    bone.keyframe_insert("location", frame=frame)
    bone.keyframe_insert("rotation_quaternion", frame=frame)


def man():
    # Both feet stay fixed. Only the shirt sleeve follows the upper arm.
    root = node("Lunch break", ORIGIN)
    root.rotation_euler.z = TURN
    waist = node("Weight transfer", (0, 0, 0.973), root)
    upper = node("Shoulders", (0, 0, -0.973), waist)
    head = node("Follow the bird", (0.007, 0.016, 1.563), root)
    shoulder = Vector((0.251, -0.039, 1.424))
    sleeve = node("Moving sleeve", shoulder, root)
    costume(root, waist, head, sleeve)
    crown(upper, head)
    arm, fore = make_arm()
    wrist = palm()
    tray = node("Paper boat")
    rot = Matrix.Rotation(TURN, 3, "Z")
    for frame in range(395, 535):
        t = float(physical((frame - 1) / FPS))
        bite = ease(t, 14.34, 15.12)
        alarm = ease(t, 15.1, 15.285)
        pull = ease(t, 15.215, 15.458)
        turn = ease(t, 15.32, 15.83)
        # Crisp startle flinch and shoulder pull-back across frames 482-490.
        recoil = ease(t, 15.205, 15.235) * (1.0 - 0.35 * ease(t, 15.265, 15.36))
        # His gaze follows the food until the last fraction of a second.
        head.rotation_euler = (
            0.39 + 0.174 * bite - 0.68 * alarm - 0.09 * pull - 0.16 * recoil,
            -0.08 + 0.13 * alarm + 0.075 * recoil,
            0.27 - 0.17 * bite + 0.20 * alarm + 0.49 * pull + 0.26 * turn,
        )
        waist.rotation_euler = (
            0.031 + 0.072 * bite - 0.19 * alarm - 0.055 * recoil,
            -0.026 + 0.057 * bite - 0.125 * pull,
            -0.052 - 0.042 * bite + 0.19 * pull + 0.24 * turn + 0.045 * recoil,
        )
        for ctl in (head, waist):
            ctl.keyframe_insert("rotation_euler", frame=frame)
        center, angle = tray_pose(t)
        tray.location = center
        tray.rotation_euler = angle
        tray.keyframe_insert("location", frame=frame)
        tray.keyframe_insert("rotation_euler", frame=frame)
        hand_rotation = tray.rotation_euler.to_matrix() @ Matrix.Rotation(0.46, 3, "Z")
        wrist.rotation_mode = "QUATERNION"
        wrist.rotation_quaternion = hand_rotation.to_quaternion()
        wrist.location = Vector(center) - hand_rotation @ GRIP_OFFSET
        wrist.keyframe_insert("location", frame=frame)
        wrist.keyframe_insert("rotation_quaternion", frame=frame)
        # Two-bone inverse kinematics. Both lengths stay fixed as the wrist
        # comes up toward the mouth and snaps away with the empty paper.
        torso = waist.rotation_euler.to_matrix()
        pivot = Vector(ORIGIN) + rot @ (
            waist.location + torso @ (shoulder - waist.location)
        )
        span = wrist.location - pivot
        length = span.length
        axis = span.normalized()
        a, b = 0.316, 0.298
        assert abs(a - b) < length < a + b, (frame, length)
        pole = rot @ Vector((0.49, -0.41, -1.0))
        pole = (pole - axis * pole.dot(axis)).normalized()
        along = (length**2 + a * a - b * b) / (2 * length)
        elbow = pivot + axis * along + pole * (a * a - along * along) ** 0.5
        orient(arm, pivot, elbow - pivot, frame)
        orient(fore, elbow, wrist.location - elbow, frame)
        rest = Vector((0.038, -0.051, -0.302))
        sleeve.rotation_mode = "QUATERNION"
        sleeve.rotation_quaternion = rest.rotation_difference(
            torso.transposed() @ rot.transposed() @ (elbow - pivot)
        )
        sleeve.keyframe_insert("rotation_quaternion", frame=frame)
    return tray
