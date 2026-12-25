"""One continuous scanned surface for the customer. See DATA.md for credits."""

from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Matrix
from vendor.bl import material, obj
from world import Batch, solid
from action import GROUND, finish, orb, tube, node, animate
from flight import FOOD, GRAB

DATA = Path(__file__).resolve().parent / "data"
ORIGIN = (262.68, 237.805, GROUND)
TURN = 0.46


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
    r, _, b = n.n("ShaderNodeSeparateXYZ", {0: color}).outputs[:]
    warm = n.m("GREATER_THAN", r, b)
    coord = n.n("ShaderNodeTexCoord").outputs["Generated"]
    grain = n.n(
        "ShaderNodeTexNoise", {"Vector": coord, "Scale": 670, "Detail": 2.5}
    ).outputs["Fac"]
    normal = n.n(
        "ShaderNodeBump", {"Height": grain, "Distance": 0.00029, "Strength": 0.23}
    )
    surface = n.n(
        "ShaderNodeBsdfPrincipled",
        {
            "Base Color": color,
            "Roughness": n.m("MULTIPLY_ADD", warm, -0.25, 0.78),
            "Normal": normal,
            "Subsurface Weight": n.m("MULTIPLY", warm, 0.075),
            "Subsurface Scale": 0.005,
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
    jaw = smooth(1.65, 1.625, z) * smooth(1.55, 1.6, z) * cheek
    body.shape_key_add(name="Rest")
    key = body.shape_key_add(name="Notice the eagle")
    altered = xyz.copy()
    altered[:, 2] += 0.004 * brow - 0.009 * corners - 0.004 * jaw
    altered[:, 0] -= 0.004 * corners * np.sign(x - 0.011)
    key.data.foreach_set("co", altered.ravel())
    animate(
        key,
        "value",
        [(13.94, 0.17), (14.43, 0.32), (14.88, 0.84), (15.11, 1.0), (15.49, 0.81)],
    )


def crown(upper, head):
    # The scanner missed the top of the head. Close the crown beneath
    # the rim of the original texture, following the neck and spine.
    g = Batch()
    sun = solid("Crown", (0.251, 0.114, 0.066), 0.54, mode="skin")
    orb(g, sun, (0.011, 0.015, 1.715), (0.080, 0.094, 0.106), 56)
    patch = finish(g, "Crown repair", upper)
    turn = patch.constraints.new("COPY_ROTATION")
    turn.target = head
    turn.owner_space = turn.target_space = "LOCAL"
    # Rotate about the neck rather than the feet.
    patch.location = head.location
    patch.data.transform(Matrix.Translation(-head.location))


def costume(root, waist, head):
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
    me.materials.append(fabric_and_skin())
    me.update()
    body = obj(me)
    body.parent = root
    reaction(body, xyz)
    x, y, z = xyz.T
    # Neck moves first. The waist carries both the head and the shoulders.
    bend(body, head, smooth(1.495, 1.605, z) * smooth(0.18, 0.108, np.abs(x)))
    bend(body, waist, smooth(0.83, 1.185, z))
    return body


def serving_arm(upper, wrist):
    g = Batch()
    skin = solid("Hand", (0.312, 0.179, 0.118), 0.52, mode="skin")
    # Upper arm emerges under the short sleeve. Offset the belly of the
    # flexors toward the elbow and narrow the twin tendons into the wrist.
    curve = [
        (0.272, -0.082, 1.337, 0.043),
        (0.281, -0.072, 1.28, 0.049),
        (0.289, -0.090, 1.205, 0.053),
        (0.292, -0.119, 1.145, 0.056),
        (0.295, -0.141, 1.119, 0.052),
        (0.298, -0.171, 1.117, 0.048),
        (0.305, -0.205, 1.127, 0.054),
        (0.315, -0.249, 1.145, 0.052),
        (0.323, -0.316, 1.17, 0.043),
        (0.325, -0.39, 1.197, 0.033),
        (*wrist, 0.031),
        (*tuple(wrist + Vector((0.008, -0.025, 0.012))), 0.027),
    ]
    piping(g, skin, [p[:3] for p in curve], [p[3] for p in curve], 32)
    finish(g, "Forearm", upper)
    # The original scan has a watch. Rebuild the band on the posed wrist.
    strap = solid("Watch strap", (0.021, 0.013, 0.008), 0.56)
    steel = solid("Watch bezel", (0.42, 0.43, 0.45), 0.23, 0.87)
    dial = solid("Dial", (0.007, 0.012, 0.02), 0.2, 0.35)
    centre = wrist + Vector((-0.002, 0.032, -0.012))
    axis = Vector((0.024, -1, 0.37)).normalized()
    side = axis.cross(Vector((0, 0, 1))).normalized()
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
    for arm in [side * 0.014, axis * 0.010]:
        base = centre + 0.041 * down
        g.rod(steel, base, base + arm, 0.0008, 6)
    finish(g, "Wristwatch", upper)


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


def palm(upper, wrist):
    g = Batch()
    skin = solid("Hand", (0.312, 0.179, 0.118), 0.52, mode="skin")
    nail = solid("Nails", (0.606, 0.316, 0.207), 0.37)
    hand = node("Bend wrist", wrist, upper)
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
    head = node("Follow the bird", (0.007, 0.016, 1.563), root)
    costume(root, waist, head)
    crown(upper, head)
    food = Matrix.Rotation(-TURN, 3, "Z") @ (Vector(FOOD) - Vector(ORIGIN))
    wrist = food + Vector((-0.058, 0.101, -0.104))
    serving_arm(upper, wrist)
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
            (14.35, (0.062, -0.021, -0.251)),
            (14.84, (0.064, -0.046, -0.154)),
            (15.06, (0.082, -0.019, -0.078)),
            (15.17, (0.073, 0.015, 0.131)),
            (15.27, (0.039, 0.061, 0.55)),
            (15.63, (-0.169, 0.05, 1.129)),
            (16.11, (-0.247, 0.01, 1.218)),
        ],
    )
