"""Small-scale surface detail in object space, in metres."""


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
        fine = noise(117, 2)
        # NYC 1.524 m (5 ft) sidewalk flags with expansion joints on both axes.
        ju = n.m("ABSOLUTE", n.m("SUBTRACT", lines(u, 1.524), 0.5))
        jv = n.m("ABSOLUTE", n.m("SUBTRACT", lines(v, 1.524), 0.5))
        edge = n.m(
            "MAXIMUM",
            n.rng(ju, 0.489, 0.5, 0, 0.78, True),
            n.rng(jv, 0.489, 0.5, 0, 0.78, True),
        )
        broad = n.noise(n.scl(p, (0.55, 0.38, 1)), 0.45, 4, 0.52)
        detail = n.noise(n.scl(p, (1.1, 0.85, 1)), 1.45, 5, 0.55)
        damp_field = n.m("MULTIPLY_ADD", detail, 0.32, n.m("MULTIPLY", broad, 0.68))
        dry = n.rng(damp_field, 0.24, 0.78, 0, 1, True)
        base = n.ramp(
            dry,
            [
                (0.0, (0.145, 0.142, 0.138)),
                (0.45, (0.205, 0.198, 0.190)),
                (1.0, (0.268, 0.258, 0.242)),
            ],
        )
        base = n.hsv(base, v=n.rng(fine, 0.2, 0.77, 0.48, 1.26))
        h = n.m("SUBTRACT", n.m("MULTIPLY", fine, n.rng(dry, 0, 1, 0.18, 1.0)), edge)
        return (
            n.mix(edge, base, (0.018, 0.014, 0.012, 1)),
            n.rng(dry, 0, 1, 0.10, 0.68),
            n.bump(h, 0.0052, 0.50),
        )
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
