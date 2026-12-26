"""Autumn trees built from individual leaves, and the leaves they have dropped."""

import random
import numpy as np
from math import cos, sin, tau
from mathutils import Vector
from vendor.bl import material, mesh, obj

# Main leaf color, a second color mixed in, and the share of the second.
TREES = [
    ((0.060, 0.092, 0.018), (0.150, 0.150, 0.028), 0.25),
    ((0.098, 0.118, 0.022), (0.300, 0.215, 0.030), 0.35),
    ((0.330, 0.225, 0.028), (0.140, 0.140, 0.026), 0.30),
    ((0.300, 0.128, 0.020), (0.350, 0.225, 0.030), 0.35),
    ((0.205, 0.055, 0.016), (0.300, 0.120, 0.020), 0.35),
    ((0.048, 0.078, 0.020), (0.090, 0.105, 0.022), 0.30),
    ((0.265, 0.200, 0.030), (0.330, 0.140, 0.022), 0.25),
]
LEAVES = 26000


def leaf_material(name, main, other, share, dry=False):
    m, n = material(name)
    if n is None:
        return m
    each = n.n("ShaderNodeNewGeometry").outputs["Random Per Island"]
    tree = n.n("ShaderNodeObjectInfo").outputs["Random"]
    pick = n.m("FRACT", n.m("MULTIPLY", each, 57.3))
    turned = n.rng(tree, 0, 1, share - 0.22, share + 0.25)
    c = n.mix(n.m("LESS_THAN", pick, turned), (*main, 1), (*other, 1))
    c = n.hsv(c, h=n.rng(tree, 0, 1, 0.488, 0.512), sa=0.92, v=n.rng(each, 0, 1, 0.62, 1.34))
    if dry:
        c = n.mix(0.45, c, (0.105, 0.052, 0.022, 1))
    gloss = n.n(
        "ShaderNodeBsdfPrincipled",
        {"Base Color": c, "Roughness": 0.46, "Specular IOR Level": 0.42},
    )
    # Light through the blade is what separates leaves from painted paper.
    glow = n.n("ShaderNodeBsdfTranslucent", {"Color": n.hsv(c, sa=1.12, v=1.35)})
    n.n(
        "ShaderNodeOutputMaterial",
        {"Surface": n.n("ShaderNodeMixShader", {0: 0.18 if dry else 0.42, 1: gloss, 2: glow})},
    )
    return m


def blades(r, centers, up, size):
    """One creased, pointed leaf (two quads) at every center. Arrays in metres."""
    n = len(centers)
    along = r.normal(size=(n, 3)) * (1, 1, 0.55)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    across = np.cross(up + r.normal(scale=0.45, size=(n, 3)), along)
    across /= np.linalg.norm(across, axis=1, keepdims=True) + 1e-9
    normal = np.cross(along, across)
    size = size * r.uniform(0.7, 1.3, (n, 1))
    droop = r.uniform(0.02, 0.22, (n, 1))
    root = centers - along * size * 0.5
    tip = centers + along * size * 0.5 - normal * size * droop
    left = centers - across * size * 0.36 + normal * size * 0.10 - along * size * 0.06
    right = centers + across * size * 0.36 + normal * size * 0.10 - along * size * 0.06
    mid = centers
    v = np.stack([root, right, tip, left, mid], 1).reshape(-1, 3)
    k = np.arange(n)[:, None] * 5
    # Two kites share the midrib, which gives each leaf its fold.
    f = np.concatenate([k + (0, 1, 2, 4), k + (0, 4, 2, 3)])
    return v, f


def crown(seed):
    """Branch segments and leaf positions for one tree about 12 m tall."""
    rng = random.Random(4100 + seed)
    r = np.random.default_rng(4100 + seed)
    limbs = [((0, 0, 0), (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 6.6), 0.27, 0.15)]
    top = Vector(limbs[0][1])
    clumps = []
    spread = rng.uniform(3.4, 4.4)
    for i in range(15):
        a = i * 2.399 + rng.uniform(-0.35, 0.35)
        level = i / 14
        start = Vector((0, 0, 0)).lerp(top, 0.42 + 0.58 * level)
        reach = spread * (1 - 0.70 * level**1.6) * rng.uniform(0.78, 1.12)
        end = Vector((reach * cos(a), reach * sin(a), 5.3 + 5.6 * level + rng.uniform(-0.6, 0.6)))
        bend = start.lerp(end, 0.5) + Vector((0, 0, -0.35 + rng.uniform(-0.2, 0.2)))
        limbs += [(start, bend, 0.105, 0.07), (bend, end, 0.07, 0.03)]
        for _ in range(7):
            tip = end + Vector((rng.gauss(0, 0.85), rng.gauss(0, 0.85), rng.gauss(0.1, 0.6)))
            limbs.append((bend.lerp(end, rng.uniform(0.35, 1)), tip, 0.026, 0.008))
            clumps.append((tip, rng.uniform(0.55, 1.05)))
    centers = np.array([c for c, _ in clumps])
    radii = np.array([s for _, s in clumps])
    # Leaves crowd the outside of each spray, where the light is.
    which = r.choice(len(clumps), LEAVES, p=radii**2 / np.sum(radii**2))
    d = r.normal(size=(LEAVES, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    depth = r.uniform(0.15, 1, (LEAVES, 1)) ** 0.5
    places = centers[which] + d * depth * radii[which, None] * (1.15, 1.15, 0.8)
    return limbs, places, d * 0.5 + (0, 0, 0.8), r


def prototypes(batch, bark):
    """Two meshes per tree: wood from the shared batch, and its leaves."""
    import bpy

    out = []
    for j in range(10):
        limbs, places, up, r = crown(j)
        for a, b, ra, rb in limbs:
            batch.rod(bark, tuple(a), tuple(b), ra, 7 if ra > 0.05 else 4, rb)
        wood = batch.done("Park tree")
        main, other, share = TREES[j % len(TREES)]
        v, f = blades(r, places, up, 0.21)
        co = np.empty(len(wood.data.vertices) * 3, np.float32)
        wood.data.vertices.foreach_get("co", co)
        fw = np.empty(len(wood.data.polygons) * 4, np.int32)
        wood.data.polygons.foreach_get("vertices", fw)
        me = mesh(
            f"Park tree {j}",
            np.concatenate([co.reshape(-1, 3), v]),
            np.concatenate([fw.reshape(-1, 4), f + len(wood.data.vertices)]),
            smooth=False,
        )
        me.materials.append(wood.data.materials[bark])
        me.materials.append(leaf_material(f"Leaves {j % len(TREES)}", main, other, share))
        me.polygons.foreach_set(
            "material_index", np.repeat(np.int32([0, 1]), [len(fw) // 4, len(f)])
        )
        bpy.data.objects.remove(wood, do_unlink=True)
        out.append(me)
    return out


def litter(trees, scales, blocked):
    """Fallen leaves below the trees that the opening of the shot can resolve."""
    r = np.random.default_rng(77)
    spots = []
    for (x, y, z), s in zip(trees, scales):
        if not (90 < x < 430 and -110 < y < 30):
            continue
        n = int(700 * s * s)
        a, d = r.uniform(0, tau, n), np.abs(r.normal(0, 3.6 * s, n))
        spots.append(np.column_stack([x + d * np.cos(a), y + d * np.sin(a), np.full(n, z + 0.075)]))
    if not spots:
        return
    spots = np.concatenate(spots)
    spots = spots[[not blocked(p[0], p[1]) for p in spots]]
    v, f = blades(r, spots, np.array((0, 0, 1.0)), 0.26)
    v[:, 2] = spots[0, 2] + (v[:, 2] - spots[0, 2]) * 0.25
    main, other, share = TREES[3]
    obj(mesh("Fallen leaves", v, f, mat=leaf_material("Dry leaves", main, other, share, True), smooth=False))
