"""The man with the hot dog: a CC0 MakeHuman body, dressed, aged and animated here. See DATA.md."""

from pathlib import Path
import functools
import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector
from vendor.bl import material, mesh, obj
from world import Batch, solid
from action import GROUND, finish, orb, tube, node, tray_pose
from flight import ease, pose
from timing import physical, screen, FPS

DATA = Path(__file__).resolve().parent / "data"
ORIGIN = (262.765, 237.734, GROUND)
TURN = 0.68
GRIP_OFFSET = Vector((0.058, -0.101, 0.104))
FRAMES = range(395, 535)
HIP = Vector((0, 0, 0.973))
CONTROLS = ["waist", "head", "upper", "fore", "twist", "hand", "eye left", "eye right"]


@functools.lru_cache(None)
def source():
    with np.load(DATA / "man.npz", allow_pickle=False) as z:
        d = {k: z[k] for k in z.files}
    d["uv"] = d["uv"].astype(np.float32) / 65535
    w = d["weight"].astype(np.float32) / 255
    total = w.sum(1, keepdims=True)
    # Legs carry no control and stay planted.
    d["weight"] = np.where(total > 1, w / np.maximum(total, 1e-6), w)
    d["face"] = {k[5:]: d[k].astype(np.float32) / 1e5 for k in d if k.startswith("face ")}
    d["joint"] = {str(k): Vector(v.tolist()) for k, v in zip(d["joint_names"], d["joint"])}
    return d


def image(name, data=False):
    im = bpy.data.images.load(str(DATA / name), check_existing=True)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    im.pack()
    return im


def principled(n, **inputs):
    b = n.n("ShaderNodeBsdfPrincipled", {k.replace("_", " "): v for k, v in inputs.items()})
    n.n("ShaderNodeOutputMaterial", {"Surface": b})
    return b


def skin():
    mat, n = material("Man • skin")
    if n is None:
        return mat
    tex = n.n("ShaderNodeTexImage", image=image("man_skin.jpg")).outputs["Color"]
    where = n.n("ShaderNodeTexCoord").outputs["UV"]
    # The photographed skin is evenly lit. Add blood at the nose, cheeks and knuckles, and pores.
    blotch = n.noise(where, 46, 4, 0.62)
    warm = n.mix(n.rng(blotch, 0.40, 0.72, 0.0, 0.42, True), tex, (0.60, 0.20, 0.13, 1), "MULTIPLY")
    tone = n.n("ShaderNodeVectorMath", {0: warm, 1: (0.66, 0.50, 0.43)}, operation="MULTIPLY").outputs[0]
    flush = n.n("ShaderNodeAttribute", attribute_name="flush").outputs["Fac"]
    tone = n.mix(n.m("MULTIPLY", flush, 0.55), tone, (0.40, 0.125, 0.085, 1))
    stubble = n.n("ShaderNodeAttribute", attribute_name="stubble").outputs["Fac"]
    tone = n.mix(n.m("MULTIPLY", stubble, 0.34), tone, (0.115, 0.085, 0.070, 1))
    pores = n.n("ShaderNodeTexVoronoi", {"Vector": where, "Scale": 900}).outputs["Distance"]
    lines = n.noise(where, 330, 5, 0.7)
    height = n.m("ADD", n.m("MULTIPLY", pores, 0.6), lines)
    bump = n.bump(height, 0.00030, 0.55)
    rough = n.rng(n.noise(where, 95, 3), 0.30, 0.70, 0.36, 0.56, True)
    principled(
        n,
        Base_Color=tone,
        Roughness=rough,
        Normal=bump,
        Subsurface_Weight=0.24,
        Subsurface_Scale=0.006,
        Subsurface_Radius=(1.0, 0.36, 0.20),
        Coat_Weight=0.10,
        Coat_Roughness=0.32,
    )
    return mat


def suit():
    """Photographed denim below the waist. The shirt above it is plain brushed cotton."""
    mat, n = material("Man • shirt and jeans")
    if n is None:
        return mat
    where = n.n("ShaderNodeTexCoord").outputs["UV"]
    photo = n.n("ShaderNodeTexImage", image=image("man_suit.jpg")).outputs["Color"]
    mask = n.n("ShaderNodeTexImage", image=image("man_mask.png", True)).outputs["Color"]
    denim, button, _ = n.n("ShaderNodeSeparateXYZ", {0: mask}).outputs[:]
    wear = n.noise(where, 7, 5, 0.6)
    thread = n.noise(n.scl(where, (1.0, 0.09, 1.0)), 1500, 2)
    cross = n.noise(n.scl(where, (0.09, 1.0, 1.0)), 1500, 2)
    weave = n.m("ADD", thread, cross)
    cloth = n.mix(n.rng(weave, 0.72, 1.28), (0.034, 0.037, 0.024, 1), (0.088, 0.090, 0.062, 1))
    cloth = n.mix(n.rng(wear, 0.35, 0.75, 0.0, 0.35), cloth, (0.024, 0.025, 0.017, 1))
    cloth = n.mix(button, cloth, (0.085, 0.07, 0.05, 1))
    jeans = n.n("ShaderNodeVectorMath", {0: photo, 1: (0.30, 0.33, 0.38)}, operation="MULTIPLY").outputs[0]
    color = n.mix(denim, cloth, jeans)
    folds = n.n(
        "ShaderNodeNormalMap",
        {"Color": n.n("ShaderNodeTexImage", image=image("man_suit_normal.jpg", True)).outputs["Color"], "Strength": 1.25},
    ).outputs[0]
    fine = n.bump(weave, 0.00035, 0.5, folds)
    principled(
        n,
        Base_Color=color,
        Roughness=n.m("SUBTRACT", 0.86, n.m("MULTIPLY", button, 0.55)),
        Normal=fine,
        Sheen_Weight=0.30,
        Sheen_Roughness=0.6,
    )
    return mat


def simple(name, texture=None, tint=(1, 1, 1), color=(0.5, 0.5, 0.5), rough=0.5, alpha=None, **more):
    mat, n = material("Man • " + name)
    if n is None:
        return mat
    base = (*color, 1)
    if texture:
        base = n.n("ShaderNodeTexImage", image=image(texture)).outputs["Color"]
        base = n.n("ShaderNodeVectorMath", {0: base, 1: tint}, operation="MULTIPLY").outputs[0]
    if alpha:
        more["Alpha"] = n.n("ShaderNodeTexImage", image=image(alpha, True)).outputs["Color"]
    principled(n, Base_Color=base, Roughness=rough, **more)
    return mat


def clear():
    """Cornea and spectacle lenses: reflections without blocking the light behind them."""
    mat, n = material("Man • clear surface")
    if n is None:
        return mat
    facing = n.n("ShaderNodeFresnel", {"IOR": 1.42}).outputs[0]
    glass = n.n("ShaderNodeBsdfTransparent")
    shine = n.n("ShaderNodeBsdfGlossy", {"Roughness": 0.02})
    n.n("ShaderNodeOutputMaterial", {"Surface": n.n("ShaderNodeMixShader", {0: facing, 1: glass, 2: shine})})
    return mat


def bind(o, weights, rig):
    """Attach a mesh to the controls. Weights are (vertices, controls)."""
    for k, name in enumerate(CONTROLS):
        w = np.rint(weights[:, k] * 100).astype(int)
        if not w.any():
            continue
        group = o.vertex_groups.new(name=name)
        for level in np.unique(w[w > 0]):
            group.add(np.flatnonzero(w == level).tolist(), float(level) / 100, "REPLACE")
    # Whatever is left over holds still.
    rest = np.rint(100 - np.rint(weights * 100).sum(1)).astype(int)
    group = o.vertex_groups.new(name="still")
    for level in np.unique(rest[rest > 0]):
        group.add(np.flatnonzero(rest == level).tolist(), float(level) / 100, "REPLACE")
    mod = o.modifiers.new("Rig", "ARMATURE")
    mod.object = rig
    mod.use_deform_preserve_volume = True


# Seconds of flight. The grab is at 15.2.
ACTING = {
    "Startled": [(14.90, 0.0), (15.10, 0.06), (15.20, 0.85), (15.30, 1.0), (15.75, 0.8)],
    "Mouth open": [(14.45, 0.0), (14.80, 0.10), (15.08, 0.52), (15.17, 0.44), (15.25, 0.86), (15.45, 0.70), (15.9, 0.42)],
    "Flinch": [(15.195, 0.0), (15.222, 0.72), (15.262, 0.55), (15.32, 0.0)],
    "Lids down": [(14.0, 0.62), (14.85, 0.50), (15.06, 0.30), (15.13, 0.0)],
}


def express(o, xyz, moves):
    o.shape_key_add(name="Rest")
    for name, offset in moves.items():
        key = o.shape_key_add(name=name)
        key.data.foreach_set("co", (xyz + offset).astype(np.float32).ravel())
        for t, v in ACTING[name]:
            key.value = v
            key.keyframe_insert("value", frame=screen(t) * FPS + 1)


def body(rig):
    d = source()
    xyz, quad, uv = d["xyz"], d["quad"].astype(int), d["uv"]
    three = quad[:, 0] == quad[:, 3]
    me = bpy.data.meshes.new("Customer")
    me.from_pydata(xyz.tolist(), [], [q[:3] if t else q for q, t in zip(quad.tolist(), three)])
    flat = np.concatenate([u[:3] if t else u for u, t in zip(uv, three)])
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", flat.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(quad), bool))
    looks = {
        "skin": skin,
        "suit": suit,
        "shoes": lambda: simple("shoes", "man_shoes.jpg", (0.55, 0.5, 0.46), rough=0.42),
        "teeth": lambda: simple("teeth", color=(0.50, 0.42, 0.29), rough=0.25, Subsurface_Weight=0.1, Subsurface_Scale=0.002),
        "tongue": lambda: simple("tongue", color=(0.30, 0.075, 0.065), rough=0.35),
        "lashes": lambda: simple("lashes", color=(0.022, 0.016, 0.012), alpha="man_lashes.jpg"),
        "brows": lambda: simple("brows", color=(0.05, 0.04, 0.03), Alpha=0.0),
        "eyes": lambda: simple("eyes", "man_eye.jpg", (0.72, 0.66, 0.62), rough=0.22),
        "cornea": clear,
    }
    for name in d["mat_names"]:
        me.materials.append(looks[str(name)]())
    me.polygons.foreach_set("material_index", d["mat"].astype(np.int32))
    # Redder nose, cheeks, ears and knuckles on a cold day.
    x, y, z = xyz.T
    flush = 0.8 * np.exp(-(x**2) / 0.00022 - ((z - 1.668) / 0.014) ** 2) * (y < -0.15)
    flush += 0.42 * np.exp(-(((np.abs(x) - 0.044) / 0.019) ** 2) - ((z - 1.668) / 0.017) ** 2) * (y < -0.10)
    flush += 0.7 * ((np.abs(x) > 0.079) & (z > 1.62))
    flush += 0.22 * d["weight"][:, 5]
    at = me.attributes.new("flush", "FLOAT", "POINT")
    at.data.foreach_set("value", np.clip(flush, 0, 1).astype(np.float32))
    line = 1.650 + 0.62 * np.clip(y + 0.135, 0, 0.1)
    jaw = np.clip((line - z) / 0.022, 0, 1) * np.clip((z - 1.578) / 0.012, 0, 1) * (y < -0.04)
    jaw *= ((x / 0.031) ** 2 + ((z - 1.6335) / 0.013) ** 2) > 1
    at = me.attributes.new("stubble", "FLOAT", "POINT")
    at.data.foreach_set("value", jaw.astype(np.float32))
    me.validate()
    me.update()
    o = obj(me)
    o.parent = rig.parent
    express(o, xyz, d["face"])
    bind(o, d["weight"], rig)
    smooth = o.modifiers.new("Smooth", "SUBSURF")
    smooth.levels, smooth.render_levels = 0, 2
    return o


def strands(rig):
    """A short grey beard, moustache and brows, one tapering blade per hair."""
    d = source()
    rng = np.random.default_rng(55)
    quad = d["quad"].astype(int)[d["mat"] == 0]
    P = d["xyz"][quad]
    middle = P.mean(1)
    quad, P = quad[middle[:, 2] > 1.55], P[middle[:, 2] > 1.55]
    a, b = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    c = P[:, 3] - P[:, 0]
    normal = np.cross(a, b) + np.cross(b, c)
    area = np.linalg.norm(normal, axis=1)
    normal /= np.maximum(area, 1e-12)[:, None]
    # Bilinear positions on random faces, by area.
    n = 520000
    f = rng.choice(len(quad), n, p=area / area.sum())
    u, v = rng.random((2, n))
    three = quad[f, 0] == quad[f, 3]
    k = np.stack([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], 1)
    k[three] = np.stack([1 - np.maximum(u, v), np.maximum(u, v) - np.minimum(u, v), np.minimum(u, v), 0 * u], 1)[three]
    root = np.einsum("ij,ijk->ik", k, P[f])
    N = normal[f]
    x, y, z = root.T
    side = np.abs(x)
    front = y < -0.035
    line = 1.652 + 0.62 * np.clip(y + 0.135, 0, 0.1) + 0.003 * np.sin(side * 400)
    beard = front & (z < line) & (z > 1.578 + 0.10 * np.clip(side - 0.03, 0, 1)) & (N[:, 2] > -0.93)
    moustache = (z > 1.6435) & (z < 1.6565) & (side < 0.036) & (y < -0.135) & (side > 0.0015)
    lips = (side / 0.029) ** 2 + ((z - 1.6335) / 0.0108) ** 2 < 1
    inside = (y > -0.150) & (side < 0.024) & (z > 1.612) & (z < 1.655)
    face = (beard | moustache) & ~lips & ~inside
    along = np.clip((side - 0.012) / 0.040, 0, 1)
    arch = 1.7155 + 0.0062 * np.sin(along * 2.1) - 0.0035 * along
    brow = (side > 0.0105) & (side < 0.054) & (np.abs(z - arch) < 0.0036 - 0.0014 * along) & (y < -0.10)
    # Thin the beard towards its edges and the cheeks.
    density = np.where(brow, 0.9, np.clip((line - z) / 0.022, 0.0, 1) ** 1.5 * 0.55)
    pick = (face | brow) & (rng.random(n) < density)
    root, N, f, k, brow, side, x = root[pick], N[pick], f[pick], k[pick], brow[pick], side[pick], x[pick]
    m = len(root)
    sign = np.sign(x)
    comb = np.where(brow[:, None], np.column_stack([sign * 0.9, 0 * x, 0.55 - 9 * side]),
                    np.column_stack([sign * 0.18, -0.12 + 0 * x, -1.0 + 0 * x]))
    comb += rng.normal(0, 0.26, (m, 3))
    comb -= N * (comb * N).sum(1, keepdims=True)
    comb /= np.linalg.norm(comb, axis=1, keepdims=True)
    length = np.where(brow, rng.uniform(0.005, 0.0095, m), rng.uniform(0.0025, 0.0068, m))
    wide = np.where(brow, 0.000095, 0.000095)
    first = N * 0.75 + comb * 0.65
    last = N * np.where(brow, 0.16, 0.34)[:, None] + comb
    across = np.cross(N, comb) + rng.normal(0, 0.5, (m, 3))
    across /= np.linalg.norm(across, axis=1, keepdims=True)
    p0 = root - N * 0.0004
    p1 = p0 + first * (length * 0.45)[:, None]
    p2 = p1 + last * (length * 0.60)[:, None]
    w = across * wide[:, None]
    pts = np.stack([p0 - w, p0 + w, p1 + w * 0.8, p1 - w * 0.8, p2 + w * 0.12, p2 - w * 0.12], 1)
    base = np.arange(m)[:, None] * 6
    faces = np.concatenate([base + [0, 1, 2, 3], base + [3, 2, 4, 5]])
    me = mesh("Beard and brows", pts.reshape(-1, 3), faces)
    grey = rng.random(m)
    shade = np.where(brow, (grey > 0.55).astype(int), (grey > 0.42).astype(int) + (grey > 0.80))
    for name, c in (("brown hair", (0.040, 0.024, 0.014)), ("grey hair", (0.19, 0.165, 0.14)), ("white hair", (0.42, 0.39, 0.35))):
        me.materials.append(simple(name, color=c, rough=0.42))
    me.polygons.foreach_set("material_index", np.tile(shade, 2).astype(np.int32))
    o = obj(me)
    o.parent = rig.parent
    follow = lambda values: np.repeat(np.einsum("ij,ijk->ik", k, values[quad[f]]), 6, 0)
    express(o, pts.reshape(-1, 3), {q: follow(v) for q, v in d["face"].items()})
    bind(o, follow(d["weight"]), rig)
    return o


def spline(points, steps=4):
    # Interpolate centre lines with one-sided end tangents.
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
    data = list(spline([(*p, r if np.isscalar(r) else r[i]) for i, p in enumerate(points)], 3))
    tube(g, mat, [tuple(row[:3]) for row in data], [max(0.00008, float(row[3])) for row in data], n)


def eyewear(g):
    rim = solid("Havana frames", (0.035, 0.017, 0.007), 0.21, 0.21)
    gold = solid("Hinge pins", (0.39, 0.272, 0.149), 0.26, 0.78)
    eye = source()["joint"]["eye left"]
    front, z = eye.y - 0.036, eye.z - 0.002
    for k in (-1, 1):
        cx = k * 0.0335

        def point(a):
            c, v = np.cos(a), np.sin(a)
            x = 0.0265 * np.sign(c) * abs(c) ** 0.81
            return (cx + x, front + 0.006 * k * x / 0.0265 + 0.002, z + 0.0205 * np.sign(v) * abs(v) ** 0.83)

        pts = [point(i * np.pi / 28) for i in range(57)]
        tube(g, rim, pts, [0.00145 + 0.00092 * max(0, float(np.sin(i * np.pi / 28))) for i in range(57)], 8)
        piping(
            g,
            rim,
            [
                (k * 0.0595, front + 0.007, z + 0.007),
                (k * 0.0730, front + 0.012, z + 0.008),
                (k * 0.0800, front + 0.040, z + 0.007),
                (k * 0.0855, front + 0.110, z + 0.003),
                (k * 0.0850, front + 0.135, z - 0.012),
            ],
            0.0022,
        )
        orb(g, gold, (k * 0.0625, front + 0.004, z + 0.008), (0.002, 0.0008, 0.0012), 10)
    piping(
        g,
        rim,
        [(-0.0072, front, z + 0.004), (-0.003, front - 0.003, z + 0.007), (0.003, front - 0.003, z + 0.007), (0.0072, front, z + 0.004)],
        0.0018,
    )


def crown(rig):
    """Knit cap and glasses, carried by the head."""
    g = Batch()
    yarn = solid("Watch cap • navy", (0.019, 0.032, 0.048), mode="knit")
    seam = solid("Watch cap • turned hem", (0.035, 0.05, 0.077), mode="knit")
    hem = [
        (1.741, 0.074, 0.103),
        (1.743, 0.082, 0.112),
        (1.750, 0.085, 0.116),
        (1.781, 0.084, 0.114),
        (1.788, 0.081, 0.111),
        (1.788, 0.077, 0.107),
    ]
    top = [
        (1.795, 0.076, 0.106),
        (1.812, 0.069, 0.097),
        (1.829, 0.057, 0.080),
        (1.8405, 0.040, 0.057),
        (1.846, 0.022, 0.032),
        (1.848, 0.009, 0.013),
        (1.848, 0.0, 0.0),
    ]
    last = None
    for z, rx, ry, m in [(*p, seam) for p in spline(hem, 4)] + [(*p, yarn) for p in spline(top, 4)]:
        row = []
        for i in range(96):
            a = 2 * np.pi * i / 96
            fold = 1 + 0.018 * np.cos(5 * a + 11 * z) + 0.009 * np.sin(12 * a + 51 * z)
            row.append(
                (
                    rx * np.cos(a) * fold,
                    -0.052 + ry * np.sin(a) * fold + (z - 1.744) * 0.16,
                    # Lower at the nape than on the forehead.
                    z - (0.017 * np.sin(a) - 0.0023 * np.sin(4 * a + 12 * z)) * min(1, rx / 0.07),
                )
            )
        if last:
            g.loft(m, last, row)
        last = row
    eyewear(g)
    o = finish(g, "Cap and glasses", rig.parent)
    w = np.zeros((len(o.data.vertices), len(CONTROLS)))
    w[:, 1] = 1
    bind(o, w, rig)
    # Thin lenses with a slight curve.
    eye = source()["joint"]["eye left"]
    v, f = [], []
    for k in (-1, 1):
        for i in range(9):
            for j in range(9):
                s, t = i / 4 - 1, j / 4 - 1
                s, t = s * (1 - t * t / 2) ** 0.5, t * (1 - s * s / 2) ** 0.5
                v.append((k * 0.0335 + 0.0262 * s, eye.y - 0.0345 + 0.006 * k * s + 0.0015 * (s * s + t * t), eye.z - 0.002 + 0.0202 * t))
                if i and j:
                    q = len(v) - 1
                    f.append((q, q - 1, q - 10, q - 9))
    lens = obj(mesh("Spectacle lenses", v, f, mat=clear()))
    lens.parent = rig.parent
    w = np.zeros((len(v), len(CONTROLS)))
    w[:, 1] = 1
    bind(lens, w, rig)


def skeleton(root):
    data = bpy.data.armatures.new("Customer rig")
    rig = bpy.data.objects.new("Customer rig", data)
    bpy.context.scene.collection.objects.link(rig)
    rig.parent = root
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name in [*CONTROLS, "still"]:
        b = data.edit_bones.new(name)
        b.head, b.tail = (0, 0, 0), (0, 0, 0.1)
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in rig.pose.bones:
        b.rotation_mode = "QUATERNION"
    rig.hide_render = True
    return rig


def about(point, rotation):
    return Matrix.Translation(point) @ rotation.to_matrix().to_4x4() @ Matrix.Translation(-point)


def moved(here, there, rotation):
    """Carry a point to a new place while turning about it."""
    return Matrix.Translation(there) @ rotation.to_matrix().to_4x4() @ Matrix.Translation(-here)


def man():
    J = source()["joint"]
    root = node("Lunch break", ORIGIN)
    root.rotation_euler.z = TURN
    rig = skeleton(root)
    body(rig)
    strands(rig)
    crown(rig)
    tray, wrist = node("Paper boat"), node("Bend wrist")
    marks = [node(name) for name in ("Upper arm", "Elbow", "Palm heel")]
    wrist.rotation_mode = "QUATERNION"
    # The resting hand, described by its fingers, thumb side and palm.
    fingers = (J["knuckle3"] - J["wrist"]).normalized()
    thumb = J["knuckle2"] - J["knuckle5"]
    thumb = (thumb - fingers * thumb.dot(fingers)).normalized()
    rest_hand = Matrix([thumb, -fingers, thumb.cross(-fingers)]).transposed()
    # Palm nearly flat, fingertips curling up to the bottom of the boat.
    cup = Matrix.Rotation(0.05, 3, "X")
    upper_length = (J["elbow"] - J["shoulder"]).length
    fore_length = (J["wrist"] - J["elbow"]).length
    into = (Matrix.Translation(ORIGIN) @ Matrix.Rotation(TURN, 4, "Z")).inverted()
    turn_in = into.to_3x3()
    lens = [Vector(pose(float(physical((f - 1) / FPS)))[0]) for f in FRAMES]
    memory = {}
    for frame, camera in zip(FRAMES, lens):
        t = float(physical((frame - 1) / FPS))
        bite = ease(t, 14.34, 15.12)
        alarm = ease(t, 15.1, 15.285)
        pull = ease(t, 15.215, 15.458)
        turn = ease(t, 15.32, 15.83)
        # Crisp startle flinch and shoulder pull-back across frames 482-490.
        recoil = ease(t, 15.205, 15.235) * (1.0 - 0.35 * ease(t, 15.265, 15.36))
        # His gaze follows the food until the last fraction of a second.
        neck = Euler(
            (
                0.39 + 0.174 * bite - 0.68 * alarm - 0.09 * pull - 0.16 * recoil,
                -0.08 + 0.13 * alarm + 0.075 * recoil,
                0.27 - 0.17 * bite + 0.20 * alarm + 0.49 * pull + 0.26 * turn,
            )
        ).to_quaternion()
        lean = Euler(
            (
                0.031 + 0.072 * bite - 0.19 * alarm - 0.055 * recoil,
                -0.026 + 0.057 * bite - 0.125 * pull,
                -0.052 - 0.042 * bite + 0.19 * pull + 0.24 * turn + 0.045 * recoil,
            )
        ).to_quaternion()
        D = {"waist": about(HIP, lean)}
        D["head"] = D["waist"] @ about(J["neck"], neck)

        center, angle = tray_pose(t)
        tray.location, tray.rotation_euler = center, angle
        hand_rotation = tray.rotation_euler.to_matrix() @ Matrix.Rotation(0.46, 3, "Z")
        wrist.rotation_quaternion = hand_rotation.to_quaternion()
        wrist.location = Vector(center) - hand_rotation @ GRIP_OFFSET
        tray.keyframe_insert("location", frame=frame)
        tray.keyframe_insert("rotation_euler", frame=frame)
        wrist.keyframe_insert("location", frame=frame)
        wrist.keyframe_insert("rotation_quaternion", frame=frame)

        # Two-bone inverse kinematics, in the man's own axes.
        # The palm sits under the middle of the boat.
        palm = into @ (wrist.location + hand_rotation @ Vector((0.042, 0.014, 0.002)))
        shoulder = D["waist"] @ J["shoulder"]
        axis = (palm - shoulder).normalized()
        # At full stretch the shoulder blade follows the arm.
        shoulder += axis * max(0.0, (palm - shoulder).length - 0.985 * (upper_length + fore_length))
        span = (palm - shoulder).length
        assert abs(upper_length - fore_length) < span < upper_length + fore_length, (frame, span)
        pole = Vector((0.55, -0.12, -1.0))
        pole = (pole - axis * pole.dot(axis)).normalized()
        along = (span**2 + upper_length**2 - fore_length**2) / (2 * span)
        elbow = shoulder + axis * along + pole * (upper_length**2 - along * along) ** 0.5

        upper = lean
        reach = (upper @ (J["elbow"] - J["shoulder"])).rotation_difference(elbow - shoulder)
        upper = reach @ upper
        D["upper"] = moved(J["shoulder"], shoulder, upper)
        fore = (upper @ (J["wrist"] - J["elbow"])).rotation_difference(palm - elbow) @ upper
        hand = ((turn_in @ hand_rotation @ cup) @ rest_hand.transposed()).to_quaternion()
        D["hand"] = moved(J["wrist"], palm, hand)
        # Share the wrist's twist along the forearm.
        line = (palm - elbow).normalized()
        spin = hand @ fore.inverted()
        if spin.w < 0:
            spin.negate()
        twist = 2 * np.arctan2(Vector((spin.x, spin.y, spin.z)).dot(line), spin.w)
        D["fore"] = moved(J["elbow"], elbow, Quaternion(line, 0.30 * twist) @ fore)
        D["twist"] = moved(J["elbow"], elbow, Quaternion(line, 0.72 * twist) @ fore)

        # Eyes: the food first, then straight at the bird.
        watch = (into @ Vector(center)).lerp(into @ camera, alarm)
        for name in ("eye left", "eye right"):
            aim = D["head"].inverted() @ watch - J[name]
            yaw = float(np.clip(np.arctan2(aim.x, -aim.y), -0.55, 0.55))
            pitch = float(np.clip(np.arctan2(aim.z, np.hypot(aim.x, aim.y)), -0.42, 0.38))
            D[name] = D["head"] @ about(J[name], Euler((-pitch, 0, yaw)).to_quaternion())

        for name, M in D.items():
            b = rig.pose.bones[name]
            still = b.bone.matrix_local
            basis = still.inverted() @ M @ still
            place, q, _ = basis.decompose()
            if name in memory:
                q.make_compatible(memory[name])
            memory[name] = q
            b.location, b.rotation_quaternion = place, q
            b.keyframe_insert("location", frame=frame)
            b.keyframe_insert("rotation_quaternion", frame=frame)
        for mark, p in zip(marks, (shoulder, elbow, palm)):
            mark.location = into.inverted() @ p
            mark.keyframe_insert("location", frame=frame)
    return tray
