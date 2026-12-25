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
                "Mortar Size": 0.0042,
                "Mortar Smooth": 0.0024,
                "Color1": (0.216, 0.066, 0.029, 1),
                "Color2": (0.47, 0.196, 0.079, 1),
                "Mortar": (0.31, 0.211, 0.148, 1),
                "Brick Width": 0.275,
                "Row Height": 0.069,
            },
            offset=0.5,
            offset_frequency=2,
        )
        stain = n.noise(n.scl(p, (4, 2, 0.52)), 2.3, 4)
        base = n.hsv(brick.outputs[0], v=n.rng(stain, 0.23, 0.68, 0.39, 1.15))
        h = n.m("MULTIPLY_ADD", brick.outputs["Fac"], -0.82, noise(94))
        return base, 0.69, n.bump(h, 0.006, 0.56)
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
        return (
            n.hsv(base, v=n.rng(noise(57), 0.23, 0.74, 0.57, 1.05)),
            0.46,
            n.bump(noise(165), 0.0004, 0.27),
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
            n.mix(mark, color, (0.063, 0.01, 0.004, 1)),
            n.rng(noise(144), 0.2, 0.7, 0.17, 0.4),
            n.bump(noise(490), 0.00048, 0.4),
        )
    if mode == "walk":
        q = n.noise(n.scl(p, (1.32, 0.82, 1)), 1.54, 5)
        fine = noise(117, 2)
        # Repeated expansion joints and darker wet patches in separate slabs.
        joint = n.m("ABSOLUTE", n.m("SUBTRACT", lines(u, 1.832), 0.5))
        edge = n.rng(joint, 0.489, 0.5, 0, 0.73, True)
        dry = n.rng(q, 0.265, 0.67, 0, 1, True)
        base = mix((0.128, 0.125, 0.122), (0.271, 0.26, 0.243), dry)
        base = n.hsv(base, v=n.rng(fine, 0.2, 0.77, 0.42, 1.33))
        return (
            n.mix(edge, base, (0.03, 0.024, 0.021, 1)),
            n.rng(dry, 0, 1, 0.25, 0.67),
            n.bump(n.m("SUBTRACT", fine, edge), 0.005, 0.46),
        )
    if mode == "knit":
        az = n.m("ARCTAN2", n.m("SUBTRACT", v, 0.016), n.m("SUBTRACT", u, 0.009))
        ribs = n.m("SINE", n.m("MULTIPLY", az, 112))
        yarn = n.m("MULTIPLY_ADD", ribs, 0.24, noise(700))
        return (
            n.hsv((*c, 1), v=n.rng(yarn, 0, 1, 0.45, 1.59)),
            0.79,
            n.bump(yarn, 0.0018, 0.64),
        )
    raise ValueError(mode)
