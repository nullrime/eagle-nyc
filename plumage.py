"""Feather geometry in metres. The vane's coordinates stay attached during flex."""

from math import sin, cos, pi, tau
import random
import numpy as np
from mathutils import Vector
from vendor.bl import material, mesh, obj


def vane_material():
    m, n = material("Remiges • barbs and rachis")
    if n is None:
        return m
    # Distance along the quill, signed distance across it and pigment variation.
    f, v, seed = n.n(
        "ShaderNodeSeparateXYZ",
        {0: n.n("ShaderNodeAttribute", attribute_name="Vane").outputs["Vector"]},
    ).outputs[:]
    a = n.m("ABSOLUTE", v)
    along = n.m("SUBTRACT", f, n.m("MULTIPLY", a, n.m("MULTIPLY_ADD", f, 0.034, 0.054)))
    # Short, oblique barb groups, fine grooves and a buff fringe. The quill
    # tapers as it travels toward the tip. Use stable rest-space coordinates.
    coord = n.n("ShaderNodeCombineXYZ", {0: along, 1: v, 2: seed})
    ribs = n.noise(n.scl(coord, (183, 3.8, 14)), 1, 2.1)
    clumps = n.noise(n.scl(coord, (38, 1.9, 8)), 1, 2.8)
    ridge = n.rng(a, 0, 0.041, 1, 0, True)
    rim = n.rng(a, 0.79, 1, 0, 0.48, True)
    shade = n.m(
        "ADD",
        n.m("MULTIPLY", seed, 0.34),
        n.m("MULTIPLY_ADD", ribs, 0.78, n.m("MULTIPLY_ADD", clumps, 0.81, -0.54)),
    )
    c = n.mix(shade, (0.011, 0.0056, 0.0032, 1), (0.102, 0.058, 0.031, 1))
    c = n.mix(rim, c, (0.143, 0.086, 0.045, 1))
    shaft = n.mix(f, (0.28, 0.181, 0.095, 1), (0.049, 0.028, 0.015, 1))
    micro = n.noise(n.scl(coord, (520, 14, 28)), 1, 3.0)
    vane_h = n.m("ADD", n.m("MULTIPLY_ADD", micro, 0.45, ribs), ridge)
    vane_nrm = n.bump(vane_h, 0.00105, 0.82)
    bsdf = n.n(
        "ShaderNodeBsdfPrincipled",
        {
            "Base Color": n.mix(ridge, c, shaft),
            "Normal": vane_nrm,
            "Roughness": n.rng(ribs, 0, 1, 0.56, 0.28),
            "Anisotropic": 0.56,
            "Anisotropic Rotation": 0.22,
            "Sheen Weight": 0.44,
            "Sheen Roughness": 0.38,
            "Sheen Tint": (0.36, 0.23, 0.13, 1),
            "Coat Weight": 0.18,
            "Coat Roughness": 0.24,
            "Specular IOR Level": 0.36,
        },
    )
    translucent = n.n(
        "ShaderNodeBsdfTranslucent",
        {
            "Color": n.mix(rim, (0.09, 0.045, 0.02, 1), (0.34, 0.19, 0.09, 1)),
            "Normal": vane_nrm,
        },
    )
    trans_fac = n.m(
        "MULTIPLY",
        n.m("SUBTRACT", 1.0, ridge),
        n.rng(a, 0.18, 0.95, 0.05, 0.22, True),
    )
    surface = n.n("ShaderNodeMixShader", {0: trans_fac, 1: bsdf, 2: translucent})
    n.n("ShaderNodeOutputMaterial", {"Surface": surface})
    return m


def wing(sign):
    rng = random.Random(855 + sign)
    xyz = []
    opening = []
    faces = []
    coords = []
    # Distinct primary lengths, shorter secondaries and two overlapping
    # rows of coverts. Tiny splits are cut into the edges in the mesh.
    for layer, count in enumerate((13, 17, 20)):
        for i in range(count):
            u = i / (count - 1)
            length = (0.95, 0.635, 0.454)[layer] * (1 - 0.39 * u)
            if layer == 0:
                length *= (
                    0.87,
                    0.98,
                    1.034,
                    1.02,
                    0.985,
                    0.975,
                    0.964,
                    0.95,
                    0.93,
                    0.91,
                    0.89,
                    0.86,
                    0.81,
                )[i]
            sweep = 0.48 - 1.11 * u
            width = (0.063, 0.055, 0.046)[layer]
            tint = rng.uniform(0.09, 0.92)
            skew = rng.uniform(-0.015, 0.015)
            phase = rng.random() * tau
            steps = 82 if not layer and i < 6 else 39
            cols = (-1.0, -0.74, -0.39, -0.07, 0, 0.07, 0.39, 0.74, 1.0)
            cuts = {}
            for side in (-1, 1):
                for _ in range(7 if steps > 40 else 3):
                    cuts[side, rng.randrange(steps // 4, steps - 3)] = rng.uniform(
                        0.09, 0.45
                    )
            start = len(xyz)
            for j in range(steps + 1):
                t = j / steps
                for k, v in enumerate(cols):
                    # Rake edge breaks towards the tip, leaving the shaft whole.
                    a = abs(v)
                    side = 1 if v > 0 else -1
                    notch = cuts.get((side, j), 0) * a**4
                    f = t + 0.063 * a * sin(pi * t) * (1 - notch)
                    edge = width * (sin(pi * (0.004 + 0.992 * f)) ** 0.61)
                    edge *= 1 + 0.033 * sin(72 * f + phase) + 0.014 * sin(210 * f + i)
                    lateral = v * (1 - notch)
                    tip = f * f
                    x = sign * (0.063 + length * f + u * 0.14)
                    y = (
                        0.033 * layer
                        + 0.075 * sin(pi * f)
                        - 0.023 * lateral * lateral
                        - 0.037 * tip
                        + 0.012 * sin(i * 1.73) * f
                        + skew * tip
                        + 0.006 * lateral * sin(phase + f * 7)
                        + 0.0018 * (k == 4)
                    )
                    z = (
                        -0.17
                        + u * 0.35
                        - sweep * length * f
                        + lateral * edge * (1 + 0.18 * side)
                        - 0.126 * tip
                        + 0.075 * layer
                    )
                    xyz.append((x, y, z))
                    opening.append(
                        (
                            0,
                            0.062 * sin(1.5 * i) * tip
                            + 0.011 * sin(phase + f * 6) * tip,
                            (u - 0.43) * 0.31 * tip,
                        )
                    )
                    coords.append((f, lateral, tint))
                    if j and k:
                        a0 = start + j * len(cols) + k
                        faces.append(
                            (a0 - len(cols) - 1, a0 - len(cols), a0, a0 - 1)[::sign]
                        )
    name = ("Right" if sign > 0 else "Left") + " primaries"
    o = obj(mesh(name, xyz, faces, attrs={"Vane": coords}, mat=vane_material()))
    o.rotation_mode = "QUATERNION"
    o.shape_key_add(name="Glide")
    key = o.shape_key_add(name="Spread outer primaries")
    opening = np.array(opening, dtype=np.float32)
    key.data.foreach_set("co", (np.asarray(xyz, dtype=np.float32) + opening).ravel())
    return o, sign, opening


def leggings(parent, colors):
    """Clumped, tapered fibres breaking the silhouette above the yellow ankle."""
    from world import Batch

    rng = random.Random(264)
    g = Batch()
    path = [
        Vector(v)
        for v in [
            (-0.169, -0.563, -0.067),
            (-0.131, -0.45, -0.044),
            (-0.135, -0.29, -0.078),
            (-0.118, -0.235, -0.04),
            (-0.106, -0.204, -0.009),
        ]
    ]
    radii = (0.069, 0.06, 0.05, 0.046, 0.032)
    for h in range(4):
        axis = (path[h + 1] - path[h]).normalized()
        across = axis.orthogonal().normalized()
        vertical = axis.cross(across)
        for _ in range(158):
            angle = rng.random() * tau
            t = rng.random()
            root = path[h].lerp(path[h + 1], t)
            radius = (1 - t) * radii[h] + t * radii[h + 1]
            d = across * cos(angle) + vertical * sin(angle)
            tangent = axis.cross(d)
            length = rng.uniform(0.028, 0.065) * (1 - 0.36 * (h == 3))
            curl = rng.uniform(-0.005, 0.005)
            m = rng.choice(colors)
            for j in range(5):
                drift = rng.uniform(-0.006, 0.006)
                tip = (
                    root
                    + axis * (length * rng.uniform(0.85, 1.21))
                    + d * (radius + rng.uniform(0.001, 0.012))
                    + tangent * (curl + 0.21 * drift)
                )
                base = root + d * (radius - 0.005) + tangent * drift
                mid = base.lerp(tip, 0.64) + d * 0.005
                w = tangent * rng.uniform(0.00053, 0.00165)
                g.face(m, base - w, base + w, mid + w * 0.67, mid - w * 0.67)
                g.face(
                    m, mid - w * 0.67, mid + w * 0.67, tip + w * 0.03, tip - w * 0.03
                )
    o = g.done("Down • ankle")
    o.parent = parent
