"""Small-scale surface detail in object space, in metres."""

import bpy
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
# Poly Haven scans (CC0): tile size in metres and mean linear color. See DATA.md.
SCANS = {
    "asphalt_02": (3.0, (0.1120, 0.1104, 0.0982)),
    "gravel_concrete_03": (2.1, (0.1042, 0.1034, 0.0877)),
}


def scan(n, name, p):
    """Color relative to the scan's average, and height, at a position in metres."""
    size, mean = SCANS[name]
    uv = n.scl(p, (1 / size, 1 / size, 0))
    out = []
    for kind, space in (("diff", "sRGB"), ("disp", "Non-Color")):
        image = bpy.data.images.load(str(DATA / f"{name}_{kind}.jpg"), check_existing=True)
        image.colorspace_settings.name = space
        if not image.packed_file:
            image.pack()
        out.append(n.n("ShaderNodeTexImage", {0: uv}, image=image).outputs["Color"])
    return n.scl(out[0], tuple(1 / c for c in mean)), out[1]


def asphalt(n, p):
    """Two offset samples in irregular patches, so the 3 m tile never lines up."""
    a, high_a = scan(n, "asphalt_02", p)
    moved = n.n("ShaderNodeVectorMath", {0: p, 1: (1.37, 0.83, 0)}, operation="ADD")
    turned = n.n("ShaderNodeVectorRotate", {"Vector": moved, "Angle": 0.12}, rotation_type="Z_AXIS")
    b, high_b = scan(n, "asphalt_02", turned)
    patch = n.rng(n.noise(p, 0.33, 3), 0.47, 0.53, 0, 1, True)
    return n.mix(patch, a, b), n.mix(patch, high_a, high_b)


def finish(n, mode, p, c):
    def noise(scale, amount=3):
        return n.noise(p, scale, amount)

    def mix(a, b, x):
        return n.mix(x, (*a, 1), (*b, 1))

    u, v, z = n.n("ShaderNodeSeparateXYZ", {0: p}).outputs[:]

    def lines(x, spacing):
        return n.m("FRACT", n.m("DIVIDE", x, spacing))

    if mode == "brick":
        # The two local X/Z walls are rotated into place as separate objects.
        q = n.n("ShaderNodeCombineXYZ", {0: u, 1: z, 2: v})
        brick = n.n(
            "ShaderNodeTexBrick",
            {
                "Vector": q,
                "Scale": 1.0,
                "Mortar Size": 0.0046,
                "Mortar Smooth": 0.0022,
                "Color1": (0.205, 0.061, 0.026, 1),
                "Color2": (0.455, 0.184, 0.072, 1),
                "Mortar": (0.245, 0.175, 0.128, 1),
                "Brick Width": 0.275,
                "Row Height": 0.069,
            },
            offset=0.5,
            offset_frequency=2,
        )
        stain = n.noise(n.scl(p, (3.6, 1.8, 0.36)), 2.2, 5)
        damp = n.rng(stain, 0.25, 0.65, 0.0, 1.0, True)
        base = n.hsv(brick.outputs[0], v=n.rng(stain, 0.22, 0.70, 0.36, 1.12))
        rough = n.rng(damp, 0.0, 1.0, 0.50, 0.80)
        h = n.m("MULTIPLY_ADD", brick.outputs["Fac"], -0.88, noise(110, 4))
        return base, rough, n.bump(h, 0.0075, 0.64)
    if mode == "pane":
        # Float glass is never perfectly flat.
        return (*c, 1), 0.035, n.bump(noise(0.55, 2), 0.010, 0.22)
    if mode == "masonry":
        # Brick courses along whichever wall this is, with rain streaks and soot.
        nrm = n.n("ShaderNodeSeparateXYZ", {0: n.n("ShaderNodeNewGeometry").outputs["True Normal"]}).outputs
        facing_x = n.m("GREATER_THAN", n.m("ABSOLUTE", nrm[0]), n.m("ABSOLUTE", nrm[1]))
        along = n.m("MULTIPLY_ADD", facing_x, n.m("SUBTRACT", v, u), u)
        brick = n.n(
            "ShaderNodeTexBrick",
            {
                "Vector": n.n("ShaderNodeCombineXYZ", {0: along, 1: z}),
                "Scale": 1.0,
                "Mortar Size": 0.005,
                "Mortar Smooth": 0.2,
                "Color1": (*(i * 0.76 for i in c), 1),
                "Color2": (*(i * 1.20 for i in c), 1),
                "Mortar": (*(0.55 * i + 0.07 for i in c), 1),
                "Brick Width": 0.21,
                "Row Height": 0.068,
            },
            offset=0.5,
            offset_frequency=2,
        )
        streak = n.noise(n.scl(p, (1.5, 1.5, 0.07)), 1.3, 5, 0.62)
        patch = noise(0.23, 4)
        tone = n.m("MULTIPLY", n.rng(streak, 0.30, 0.72, 0.62, 1.10), n.rng(patch, 0.3, 0.7, 0.86, 1.12))
        base = n.hsv(brick.outputs[0], v=tone)
        h = n.m("MULTIPLY_ADD", brick.outputs["Fac"], -0.7, noise(70, 3))
        return base, n.rng(streak, 0.3, 0.7, 0.68, 0.92), n.bump(h, 0.006, 0.6)
    if mode == "paper":
        # Alternating checks continue across the creases and waxed side walls.
        x = n.m("GREATER_THAN", lines(n.m("ADD", u, v), 0.025), 0.5)
        y = n.m("GREATER_THAN", lines(n.m("SUBTRACT", u, v), 0.025), 0.5)
        check = n.m("ADD", x, y)
        base = n.ramp(
            n.m("MULTIPLY", check, 0.5),
            [
                (0, (0.88, 0.8, 0.67)),
                (0.5, (0.785, 0.235, 0.148)),
                (1, (0.51, 0.018, 0.009)),
            ],
        )
        grease = noise(34, 3)
        return (
            n.hsv(base, v=n.rng(noise(57), 0.23, 0.74, 0.57, 1.05)),
            n.rng(grease, 0.30, 0.68, 0.28, 0.54, True),
            n.bump(noise(185, 3), 0.00045, 0.30),
        )
    if mode == "roll":
        toast = n.noise(n.scl(p, (0.61, 1.3, 1)), 47, 4.2)
        heat = n.m("ADD", n.m("MULTIPLY_ADD", z, 6.8, -0.086), toast)
        base = n.ramp(
            heat,
            [
                (0.12, (0.94, 0.681, 0.367)),
                (0.44, (0.83, 0.409, 0.126)),
                (0.68, (0.525, 0.177, 0.038)),
                (0.91, (0.258, 0.063, 0.008)),
            ],
        )
        pits = noise(550)
        return (
            n.hsv(base, v=n.rng(pits, 0.18, 0.72, 0.56, 1.2)),
            n.rng(toast, 0.28, 0.7, 0.32, 0.6),
            n.bump(pits, 0.0013, 0.75, n.bump(toast, 0.0018, 0.48)),
        )
    if mode == "grilled":
        # Irregular contact stripes in the casing.
        s = n.m(
            "ADD", u, n.m("MULTIPLY_ADD", v, 0.45, n.m("MULTIPLY", noise(52), 0.007))
        )
        mark = n.rng(lines(s, 0.023), 0.815, 0.99, 0, 0.7, True)
        color = mix((0.223, 0.029, 0.009), (0.56, 0.107, 0.041), noise(81))
        return (
            n.mix(mark, color, (0.055, 0.009, 0.003, 1)),
            n.rng(noise(144), 0.2, 0.7, 0.14, 0.34),
            n.bump(noise(490), 0.00048, 0.4),
        )
    if mode == "walk":
        fine = noise(195, 4)
        grit = noise(46, 3)
        speckle = n.rng(noise(17, 4), 0.66, 0.78, 0.0, 0.34, True)
        # NYC 1.524 m (5 ft) sidewalk flags with expansion joints and per-slab pour tone.
        ju = n.m("ABSOLUTE", n.m("SUBTRACT", lines(u, 1.524), 0.5))
        jv = n.m("ABSOLUTE", n.m("SUBTRACT", lines(v, 1.524), 0.5))
        edge = n.m(
            "MAXIMUM",
            n.rng(ju, 0.489, 0.5, 0, 0.82, True),
            n.rng(jv, 0.489, 0.5, 0, 0.82, True),
        )
        cell_u = n.m("FLOOR", n.m("DIVIDE", u, 1.524))
        cell_v = n.m("FLOOR", n.m("DIVIDE", v, 1.524))
        cell_p = n.n("ShaderNodeCombineXYZ", {0: cell_u, 1: cell_v, 2: 0.0})
        slab_var = n.n("ShaderNodeTexWhiteNoise", {"Vector": cell_p}).outputs["Value"]
        # Concentrate post-rain wetness along the 15.2 cm curb gutter (dx ~ 9.32 m) and awning drip-line (dx ~ 13.6 m)
        # using Seventh Avenue centerline mid(v) = 273 + 0.0029 * (v - 175).
        ave_x = n.m("MULTIPLY_ADD", n.m("SUBTRACT", v, 175.0), 0.0029, 273.0)
        dx = n.m("ABSOLUTE", n.m("SUBTRACT", u, ave_x))
        curb_wet = n.rng(dx, 9.32, 11.7, 0.34, 0.0, True)
        drip_wet = n.rng(n.m("ABSOLUTE", n.m("SUBTRACT", dx, 13.6)), 0.0, 1.25, 0.24, 0.0, True)
        zone_wet = n.m("MAXIMUM", curb_wet, drip_wet)
        broad = n.noise(n.scl(p, (0.52, 0.34, 1)), 0.42, 4, 0.56)
        detail = n.noise(n.scl(p, (1.15, 0.82, 1)), 1.55, 5, 0.58)
        damp_field = n.m(
            "SUBTRACT",
            n.m("MULTIPLY_ADD", detail, 0.36, n.m("MULTIPLY", broad, 0.64)),
            zone_wet,
        )
        dry = n.rng(damp_field, 0.28, 0.58, 0.0, 1.0, True)
        base = n.ramp(
            dry,
            [
                (0.0, (0.068, 0.070, 0.075)),
                (0.45, (0.128, 0.125, 0.122)),
                (1.0, (0.205, 0.198, 0.186)),
            ],
        )
        slab_tint = n.hsv(base, v=n.rng(slab_var, 0.0, 1.0, 0.74, 1.20))
        grimy = n.mix(speckle, slab_tint, (0.032, 0.030, 0.028, 1.0))
        base = n.hsv(grimy, v=n.rng(fine, 0.25, 0.75, 0.82, 1.14))
        # Every slab samples its own part of the scan. The jumps fall on the joints.
        shift = n.n("ShaderNodeTexWhiteNoise", {"Vector": cell_p}).outputs["Color"]
        place = n.n("ShaderNodeVectorMath", {0: p, 1: n.scl(shift, (2.1, 2.1, 0))}, operation="ADD")
        stain, relief = scan(n, "gravel_concrete_03", place)
        base = n.mix(1.0, base, stain, "MULTIPLY")
        agg = n.m("MULTIPLY_ADD", fine, 0.40, n.m("MULTIPLY", grit, 0.20))
        agg = n.m("MULTIPLY_ADD", relief, 0.55, agg)
        h = n.m("SUBTRACT", n.m("MULTIPLY", agg, n.rng(dry, 0.0, 1.0, 0.10, 1.0)), edge)
        return (
            n.mix(edge, base, (0.014, 0.012, 0.010, 1)),
            n.rng(dry, 0.0, 1.0, 0.08, 0.82),
            n.bump(h, 0.0056, 0.68),
        )
    if mode == "cloth":
        # Woven wool: soft hanging folds, a fine weave and a little uneven wear.
        folds = n.noise(n.scl(p, (1, 1, 0.34)), 7.5, 3, 0.5)
        weave = noise(620, 2)
        tone = n.m("MULTIPLY_ADD", weave, 0.55, n.m("MULTIPLY", noise(9, 4), 0.45))
        h = n.m("MULTIPLY_ADD", folds, 1.0, n.m("MULTIPLY", weave, 0.035))
        return n.hsv((*c, 1), v=n.rng(tone, 0.25, 0.75, 0.68, 1.30)), 0.88, n.bump(h, 0.030, 0.62)
    if mode == "knit":
        az = n.m("ARCTAN2", n.m("SUBTRACT", v, 0.016), n.m("SUBTRACT", u, 0.009))
        ribs = n.m("SINE", n.m("MULTIPLY", az, 112))
        yarn = n.m("MULTIPLY_ADD", ribs, 0.24, noise(760, 3))
        return (
            n.hsv((*c, 1), v=n.rng(yarn, 0, 1, 0.45, 1.59)),
            0.84,
            n.bump(yarn, 0.0018, 0.68),
        )
    raise ValueError(mode)
