"""Geometry and shading for a Midtown flyover at golden hour."""

import bpy, random
from math import ceil, cos, hypot, pi, radians, sin, tau
import numpy as np
from mathutils import Vector, Matrix
from vendor.bl import mesh, obj, material, NT
from timing import physical
from flight import pose, FPS, FOOD, wing_motion

rng = random.Random(274)
U = rng.uniform
pick = rng.choice
M = []


def solid(name, c, rough=0.6, metal=0, mode="", emit=0):
    m, n = material(name)
    if n is None:
        return M.index(m)
    M.append(m)
    if hasattr(m.cycles, "emission_sampling"):
        m.cycles.emission_sampling = "NONE"
    vec = n.n("ShaderNodeTexCoord").outputs["Object"]
    base = (*c, 1)
    glow = (*c, 1)
    normal = None

    def noise(scale, v=vec, d=4):
        return n.n(
            "ShaderNodeTexNoise",
            {"Vector": v, "Scale": scale, "Detail": float(d), "Roughness": 0.65},
        ).outputs["Fac"]

    if mode == "facade":
        # Normal-aligned architectural window bays: deep dark Fresnel glass,
        # real floor spandrels, multi-pane mullions, and subtle suite-grouped
        # daytime office interiors (no isolated checkerboard emission squares).
        h = U(3.35, 3.95)
        w = U(1.55, 2.35)
        if name == "432 Park • grid":
            h = w = 4.72
        xyz = n.n("ShaderNodeSeparateXYZ", {0: vec}).outputs
        nrm = n.n(
            "ShaderNodeSeparateXYZ",
            {0: n.n("ShaderNodeNewGeometry").outputs["Normal"]},
        ).outputs
        # Pick the horizontal wall axis perpendicular to the face normal so
        # windows never stretch diagonally across angled or curved facades.
        use_y = n.m("GREATER_THAN", n.m("ABSOLUTE", nrm[0]), n.m("ABSOLUTE", nrm[1]))
        u_wall = n.m("MULTIPLY_ADD", use_y, n.m("SUBTRACT", xyz[1], xyz[0]), xyz[0])
        a = n.m("FRACT", n.m("DIVIDE", u_wall, w))
        z = n.m("FRACT", n.m("DIVIDE", xyz[2], h))
        vert = n.m("LESS_THAN", n.m("ABSOLUTE", nrm[2]), 0.5)
        # 7th Ave street grade is z ≈ 15.0 m
        z_agl = n.m("SUBTRACT", xyz[2], 15.0)
        is_ground = n.m("MULTIPLY", vert, n.m("LESS_THAN", z_agl, 4.8))
        is_upper = n.m("MULTIPLY", vert, n.m("GREATER_THAN", z_agl, 4.8))

        # Three distinct Midtown NYC typologies so neighboring towers vary:
        # punched pre-war masonry, post-war ribbon-window, and glass curtain wall.
        style = U(0.0, 1.0) if name != "432 Park • grid" else 0.2
        is_curtain = style >= 0.78
        is_ribbon = 0.45 <= style < 0.78
        if is_curtain:
            half_w = U(0.44, 0.475)
            half_h = U(0.36, 0.42)
        elif is_ribbon:
            half_w = U(0.41, 0.46)
            half_h = U(0.22, 0.28)
        else:
            half_w = U(0.25, 0.32)
            half_h = U(0.26, 0.33)
        up_mask = n.m(
            "MULTIPLY",
            is_upper,
            n.m(
                "MULTIPLY",
                n.m("LESS_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", a, 0.5)), half_w),
                n.m("LESS_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", z, 0.55)), half_h),
            ),
        )
        col = n.m("FLOOR", n.m("DIVIDE", u_wall, w))
        row = n.m("FLOOR", n.m("DIVIDE", xyz[2], h))
        # Per-bay noise for blinds, plus 4-bay suite noise so office lights
        # span realistic multi-window suites rather than isolated single cells.
        bay_cell = n.n("ShaderNodeCombineXYZ", {0: col, 1: row, 2: h})
        bay_val = n.n("ShaderNodeTexWhiteNoise", {"Vector": bay_cell}).outputs["Value"]
        suite_col = n.m("FLOOR", n.m("DIVIDE", col, 4.0))
        suite_cell = n.n("ShaderNodeCombineXYZ", {0: suite_col, 1: row, 2: w})
        suite_val = n.n("ShaderNodeTexWhiteNoise", {"Vector": suite_cell}).outputs["Value"]
        suite_val2 = n.n(
            "ShaderNodeTexWhiteNoise",
            {"Vector": n.n("ShaderNodeCombineXYZ", {0: suite_col, 1: row, 2: h})},
        ).outputs["Value"]

        # Ground-floor NYC retail storefront bays (3.8 m rhythm, granite base & transom)
        sf_a = n.m("FRACT", n.m("DIVIDE", u_wall, 3.8))
        sf_col = n.m("FLOOR", n.m("DIVIDE", u_wall, 3.8))
        sf_val = n.n(
            "ShaderNodeTexWhiteNoise",
            {"Vector": n.n("ShaderNodeCombineXYZ", {0: sf_col, 1: 7.0, 2: w})},
        ).outputs["Value"]
        sf_glass_x = n.m("LESS_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", sf_a, 0.5)), 0.39)
        sf_glass_z = n.m(
            "MULTIPLY",
            n.m("GREATER_THAN", z_agl, 0.55),
            n.m("LESS_THAN", z_agl, 4.25),
        )
        sf_mask = n.m("MULTIPLY", is_ground, n.m("MULTIPLY", sf_glass_x, sf_glass_z))
        sf_transom = n.m(
            "MULTIPLY",
            sf_mask,
            n.m(
                "MAXIMUM",
                n.m("LESS_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", z_agl, 3.30)), 0.045),
                n.m("LESS_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", sf_a, 0.5)), 0.016),
            ),
        )
        sf_frieze = n.m(
            "MULTIPLY",
            is_ground,
            n.m(
                "MULTIPLY",
                n.m("GREATER_THAN", z_agl, 4.25),
                n.m("LESS_THAN", z_agl, 4.80),
            ),
        )

        # Crisp multi-pane mullions: center vertical mullion, outer frame lip, upper transom
        mask = n.m("MAXIMUM", up_mask, sf_mask)
        bar = n.m("LESS_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", a, 0.5)), 0.020)
        rail = n.m("LESS_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", z, 0.68)), 0.014)
        outer_x = n.m("GREATER_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", a, 0.5)), half_w - 0.028)
        outer_z = n.m("GREATER_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", z, 0.55)), half_h - 0.026)
        up_frame = n.m(
            "MULTIPLY",
            up_mask,
            n.m("MAXIMUM", n.m("MAXIMUM", bar, rail), n.m("MAXIMUM", outer_x, outer_z)),
        )
        frame = n.m("MAXIMUM", up_frame, sf_transom)
        glass_mask = n.m("SUBTRACT", mask, frame)

        # Deep, dark architectural glazing (sky/street reflections dominate in daylight)
        # with subtle dark-slate interior roller blinds behind the glass.
        tint = n.mix(bay_val, (0.004, 0.008, 0.013, 1), (0.012, 0.020, 0.027, 1))
        blind_h = n.m("MULTIPLY_ADD", bay_val, 0.55, 0.35)
        shade = n.m("GREATER_THAN", z, blind_h)
        tint = n.mix(n.m("MULTIPLY", shade, 0.45), tint, (0.032, 0.034, 0.036, 1))
        sf_tint = n.mix(sf_val, (0.008, 0.009, 0.010, 1), (0.024, 0.022, 0.019, 1))
        win_tint = n.mix(is_ground, tint, sf_tint)

        # Projecting stone sill & lintel bands on punched/ribbon masonry facades
        in_x = n.m("LESS_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", a, 0.5)), min(0.49, half_w + 0.04))
        sill_band = n.m(
            "MULTIPLY",
            is_upper,
            n.m(
                "MULTIPLY",
                in_x,
                n.m(
                    "MULTIPLY",
                    n.m("GREATER_THAN", z, 0.55 - half_h - 0.055),
                    n.m("LESS_THAN", z, 0.55 - half_h),
                ),
            ),
        )
        lintel_band = n.m(
            "MULTIPLY",
            is_upper,
            n.m(
                "MULTIPLY",
                in_x,
                n.m(
                    "MULTIPLY",
                    n.m("GREATER_THAN", z, 0.55 + half_h),
                    n.m("LESS_THAN", z, 0.55 + half_h + 0.06),
                ),
            ),
        )
        trim_band = 0.0 if is_curtain else n.m("MAXIMUM", sill_band, lintel_band)

        # Weathered masonry / curtain-wall spandrel / dark ground-floor granite base
        stain = n.noise(n.scl(vec, (1.0, 1.0, 0.11)), 0.85, 4)
        sill_grime = n.rng(z, 0.78, 1.0, 0.0, 0.28, True)
        base = n.hsv(
            base,
            v=n.m(
                "MULTIPLY",
                n.rng(stain, 0.22, 0.72, 0.50, 1.06, True),
                n.m("SUBTRACT", 1.0, sill_grime),
            ),
        )
        if is_curtain:
            base = n.mix(is_upper, base, (0.018, 0.028, 0.038, 1))
        else:
            base = n.mix(sill_band, base, n.hsv(base, v=1.18))
            base = n.mix(lintel_band, base, n.hsv(base, v=0.72))
        ground_stone = n.hsv(base, v=0.34)
        base = n.mix(is_ground, base, ground_stone)
        base = n.mix(sf_frieze, base, (0.024, 0.026, 0.030, 1))
        base = n.mix(mask, base, win_tint)
        frame_col = (0.14, 0.15, 0.17, 1) if is_curtain else (0.034, 0.035, 0.038, 1)
        base = n.mix(frame, base, frame_col)

        # Roughness: curtain-wall spandrel glass (0.08) vs weathered masonry (0.60–0.85)
        if is_curtain:
            up_rough = n.rng(stain, 0.25, 0.75, 0.06, 0.14, True)
        else:
            up_rough = n.rng(stain, 0.25, 0.75, 0.60, 0.85, True)
        wall_rough = n.m("MULTIPLY_ADD", is_ground, n.m("SUBTRACT", 0.34, up_rough), up_rough)
        rough = n.m("MULTIPLY_ADD", glass_mask, n.m("SUBTRACT", 0.030, wall_rough), wall_rough)
        metal = n.rng(frame, 0, 1, 0.12 if is_curtain else 0.02, 0.78 if is_curtain else 0.45)

        # Physically Fresnel-attenuated daytime interior lighting: at grazing
        # canyon angles, sky/street reflection dominates; straight-on views see
        # only subtle warm-neutral ceiling strips (0.035–0.12) across 4-bay suites.
        lw = n.n("ShaderNodeLayerWeight", {"Blend": 0.35})
        trans = n.m("POWER", n.m("SUBTRACT", 1.0, lw.outputs["Facing"]), 1.6)
        ceil_grad = n.rng(z, 0.56, 0.86, 0.0, 1.0, True)
        up_lit = n.m(
            "MULTIPLY",
            trans,
            n.m(
                "MULTIPLY",
                n.m("MULTIPLY", n.m("SUBTRACT", up_mask, up_frame), n.m("GREATER_THAN", suite_val, 0.80)),
                n.m("MULTIPLY", ceil_grad, n.rng(suite_val2, 0.0, 1.0, 0.035, 0.12)),
            ),
        )
        sf_grad = n.rng(z_agl, 0.55, 4.25, 0.18, 0.95, True)
        sf_lit = n.m(
            "MULTIPLY",
            trans,
            n.m(
                "MULTIPLY",
                n.m("MULTIPLY", n.m("SUBTRACT", sf_mask, sf_transom), n.m("GREATER_THAN", sf_val, 0.42)),
                n.m("MULTIPLY", sf_grad, n.rng(sf_val, 0.42, 1.0, 0.12, 0.34, True)),
            ),
        )
        emit = n.m("MAXIMUM", up_lit, sf_lit)
        up_glow = n.mix(
            n.m("GREATER_THAN", suite_val2, 0.55),
            (0.95, 0.64, 0.32, 1),
            (0.88, 0.78, 0.62, 1),
        )
        sf_glow = n.mix(
            n.m("GREATER_THAN", sf_val, 0.82),
            (0.98, 0.66, 0.30, 1),
            (0.84, 0.88, 0.94, 1),
        )
        glow = n.mix(is_ground, up_glow, sf_glow)

        # Architectural bump: deep recessed window reveals, projecting sills/lintels, mullions & pane warp
        masonry_h = n.m("MULTIPLY", n.m("SUBTRACT", 1.0, mask), noise(18.0, d=4))
        pane_warp = n.m("MULTIPLY", glass_mask, n.m("MULTIPLY", noise(0.45, d=2), 0.12))
        trim_h = 0.0 if is_curtain else n.m("MULTIPLY", trim_band, 0.85)
        facade_h = n.m(
            "ADD",
            n.m("ADD", n.m("ADD", masonry_h, trim_h), n.m("MULTIPLY", frame, 0.58)),
            n.m("SUBTRACT", pane_warp, n.m("MULTIPLY", glass_mask, 0.95)),
        )
        normal = n.n(
            "ShaderNodeBump",
            {"Height": facade_h, "Distance": 0.058, "Strength": 0.84},
        )
    if mode in ("stone", "deck", "plume"):
        f = noise(1.8 if mode != "plume" else 135)
        base = n.mix(f, (*(i * 0.38 for i in c), 1), (*(i * 1.52 for i in c), 1))
        normal = n.n(
            "ShaderNodeBump",
            {
                "Height": noise(12 if mode != "plume" else 300),
                "Strength": 0.38,
                "Distance": 0.027 if mode != "plume" else 0.00065,
            },
        )
    if mode == "wet":
        puddle_noise = noise(0.28, d=6)
        puddle_mask = n.rng(puddle_noise, 0.42, 0.54, 1.0, 0.0, True)
        tracks = noise(1.6, n.scl(vec, (0.75, 0.09, 1.0)), d=4)
        agg = noise(78, d=4)
        polish = n.m(
            "MAXIMUM",
            n.m("SUBTRACT", 1.0, puddle_mask),
            n.rng(tracks, 0.38, 0.68, 0.0, 0.62, True),
        )
        rough = n.rng(polish, 0.0, 1.0, 0.52, 0.055)
        grit = n.mix(tracks, (*(i * 0.85 for i in c), 1), (*(i * 1.25 for i in c), 1))
        from surfaces import asphalt as scanned_asphalt

        aggregate, relief = scanned_asphalt(n, vec)
        grit = n.mix(1.0, grit, aggregate, "MULTIPLY")
        base = n.mix(n.m("SUBTRACT", 1.0, puddle_mask), grit, (0.008, 0.010, 0.013, 1))
        agg = n.m("MULTIPLY_ADD", agg, 0.45, relief)
        normal = n.n(
            "ShaderNodeBump",
            {
                "Height": n.m("MULTIPLY", agg, puddle_mask),
                "Distance": 0.0075,
                "Strength": 0.55,
            },
        )
    if mode == "skin":
        pores = noise(520, d=2)
        base = n.mix(
            noise(57), (*(i * 0.81 for i in c), 1), (*(i * 1.14 for i in c), 1)
        )
        rough = n.rng(pores, 0.2, 0.8, 0.38, 0.56, True)
        normal = n.n(
            "ShaderNodeBump",
            {"Height": pores, "Strength": 0.25, "Distance": 0.00021},
        )
    if mode == "river":
        wave = n.n(
            "ShaderNodeVectorMath", {0: vec, 1: (0.49, 1.3, 1)}, operation="MULTIPLY"
        )
        f = noise(0.72, wave, 6)
        g = noise(5.2, wave)
        normal = n.n(
            "ShaderNodeBump",
            {
                "Height": n.m("ADD", f, n.m("MULTIPLY", g, 0.15)),
                "Strength": 0.62,
                "Distance": 0.28,
            },
        )
        base = n.mix(f, (0.002, 0.013, 0.027, 1), (0.017, 0.077, 0.089, 1))
    if mode in {"roll", "grilled", "paper", "knit", "walk", "brick"}:
        from surfaces import finish

        base, rough, normal = finish(n, mode, vec, c)
    if name == "Cart • steel":
        brush = n.noise(n.scl(vec, (42.0, 1.15, 1.0)), 1.0, 3)
        rough = n.rng(brush, 0.15, 0.85, 0.16, 0.38)
        normal = n.bump(brush, 0.00055, 0.62)
    if name == "Keratin":
        grain = noise(240, d=3)
        rough = n.rng(grain, 0.2, 0.75, 0.26, 0.48)
        normal = n.bump(grain, 0.0004, 0.45)
    inputs = {
        "Base Color": base,
        "Roughness": rough,
        "Metallic": metal,
        "Emission Color": glow,
        "Emission Strength": emit,
    }
    if mode == "facade":
        inputs["IOR"] = 1.52
        inputs["Specular IOR Level"] = 0.80
        inputs["Coat Weight"] = n.rng(glass_mask, 0, 1, 0.0, 0.95)
        inputs["Coat Roughness"] = 0.025
    if mode == "glass":
        # Subtle architectural glass pane warp + warm street-level interior depth reflection
        g_xyz = n.n("ShaderNodeSeparateXYZ", {0: vec}).outputs
        g_warp = noise(0.42, d=2)
        normal = n.n(
            "ShaderNodeBump",
            {"Height": g_warp, "Distance": 0.004, "Strength": 0.16},
        )
        g_agl = n.m("SUBTRACT", g_xyz[2], 15.0)
        g_lw = n.n("ShaderNodeLayerWeight", {"Blend": 0.35})
        g_trans = n.m("POWER", n.m("SUBTRACT", 1.0, g_lw.outputs["Facing"]), 1.4)
        g_low = n.m("MULTIPLY", g_trans, n.m("LESS_THAN", g_agl, 5.2))
        g_bay = n.n(
            "ShaderNodeTexWhiteNoise",
            {
                "Vector": n.n(
                    "ShaderNodeCombineXYZ",
                    {0: n.m("FLOOR", n.m("DIVIDE", n.m("ADD", g_xyz[0], g_xyz[1]), 3.5)), 1: 3.0, 2: 1.0},
                )
            },
        ).outputs["Value"]
        g_depth = n.rng(noise(1.6, n.scl(vec, (0.7, 0.7, 1.4)), d=3), 0.25, 0.75, 0.35, 1.15, True)
        g_lit = n.m(
            "MULTIPLY",
            g_low,
            n.m(
                "MULTIPLY",
                n.m("GREATER_THAN", g_bay, 0.28),
                n.m("MULTIPLY", g_depth, n.rng(g_agl, 0.4, 4.8, 0.03, 0.18, True)),
            ),
        )
        inputs["Emission Color"] = (0.96, 0.64, 0.28, 1)
        inputs["Emission Strength"] = g_lit
        inputs["IOR"] = 1.52
        inputs["Specular IOR Level"] = 0.72
        inputs["Coat Weight"] = 0.92
        inputs["Coat Roughness"] = 0.03
        inputs["Coat IOR"] = 1.52
    if mode == "skin":
        skin_n = noise(260, d=3)
        inputs["Base Color"] = n.hsv(base, v=n.rng(skin_n, 0.22, 0.78, 0.94, 1.05))
        inputs["Roughness"] = n.rng(skin_n, 0.20, 0.80, 0.42, 0.56, True)
        inputs["Subsurface Weight"] = 0.18
        inputs["Subsurface Scale"] = 0.008
        inputs["Subsurface Radius"] = (1.0, 0.36, 0.20)
        inputs["Coat Weight"] = 0.09
        inputs["Coat Roughness"] = 0.34
        if normal is None:
            normal = n.bump(skin_n, 0.00025, 0.18)
    if mode == "wet":
        inputs["IOR"] = 1.48
        inputs["Coat Weight"] = n.rng(puddle_mask, 0, 1, 0.96, 0.32)
        inputs["Coat Roughness"] = n.rng(puddle_mask, 0, 1, 0.02, 0.24)
        # Damp film follows the stones. Standing water stays flat because the
        # height is zero there.
        inputs["Coat Normal"] = normal
        inputs["Coat IOR"] = 1.333
    if mode == "walk":
        inputs["Coat Weight"] = n.rng(rough, 0.10, 0.60, 0.72, 0.04, True)
        inputs["Coat Roughness"] = n.rng(rough, 0.10, 0.55, 0.04, 0.22, True)
        inputs["Coat IOR"] = 1.333
    if mode == "roadpaint":
        tracks = noise(1.8, n.scl(vec, (0.85, 0.08, 1.0)), d=5)
        grit = noise(42, d=4)
        scuff = n.m("MULTIPLY_ADD", grit, 0.35, n.m("MULTIPLY", tracks, 0.65))
        wear = n.rng(scuff, 0.36, 0.70, 0.0, 0.74, True)
        inputs["Base Color"] = n.mix(wear, (*c, 1), (0.14, 0.145, 0.155, 1))
        inputs["Roughness"] = n.rng(wear, 0.0, 0.74, 0.56, 0.18, True)
        inputs["Metallic"] = 0.02
        puddle = noise(0.28, d=5)
        inputs["Coat Weight"] = n.rng(puddle, 0.35, 0.65, 0.65, 0.12, True)
        inputs["Coat Roughness"] = 0.06
        inputs["Coat IOR"] = 1.333
        normal = n.n(
            "ShaderNodeBump",
            {"Height": grit, "Distance": 0.0022, "Strength": 0.42},
        )
    if mode == "auto":
        inputs["Coat Weight"] = 0.92
        inputs["Coat Roughness"] = 0.06
        inputs["Coat IOR"] = 1.55
    if mode == "grilled":
        inputs["Coat Weight"] = 0.38
        inputs["Coat Roughness"] = 0.14
        inputs["Coat IOR"] = 1.46
        inputs["Subsurface Weight"] = 0.08
        inputs["Subsurface Scale"] = 0.005
        inputs["Subsurface Radius"] = (1.0, 0.25, 0.12)
    if mode == "roll":
        inputs["Subsurface Weight"] = 0.12
        inputs["Subsurface Scale"] = 0.006
        inputs["Subsurface Radius"] = (1.0, 0.55, 0.22)
        inputs["Sheen Weight"] = 0.14
        inputs["Sheen Roughness"] = 0.65
    if name == "Tarsus":
        scutes = n.n(
            "ShaderNodeTexVoronoi",
            {"Vector": vec, "Scale": 260.0},
            feature="DISTANCE_TO_EDGE",
        ).outputs["Distance"]
        scute_h = n.rng(scutes, 0.0, 0.22, 0.0, 1.0, True)
        inputs["Base Color"] = n.mix(
            scute_h, (*(i * 0.42 for i in c), 1), (*(i * 1.12 for i in c), 1)
        )
        inputs["Roughness"] = n.rng(scute_h, 0.0, 1.0, 0.52, 0.28)
        inputs["Coat Weight"] = 0.22
        inputs["Coat Roughness"] = 0.20
        inputs["Subsurface Weight"] = 0.08
        inputs["Subsurface Scale"] = 0.004
        inputs["Subsurface Radius"] = (1.0, 0.55, 0.14)
        normal = n.n(
            "ShaderNodeBump",
            {"Height": scute_h, "Distance": 0.0009, "Strength": 0.72},
        )
    if name == "Horn":
        ridge = noise(1.0, n.scl(vec, (42.0, 42.0, 6.0)), d=4)
        inputs["Roughness"] = n.rng(ridge, 0.20, 0.80, 0.14, 0.28, True)
        inputs["Coat Weight"] = 0.58
        inputs["Coat Roughness"] = 0.10
        inputs["Coat IOR"] = 1.54
        normal = n.n(
            "ShaderNodeBump",
            {"Height": ridge, "Distance": 0.0004, "Strength": 0.35},
        )
    if name == "Mustard":
        seed_n = noise(380, d=3)
        inputs["Coat Weight"] = 0.52
        inputs["Coat Roughness"] = 0.12
        normal = n.n(
            "ShaderNodeBump",
            {"Height": seed_n, "Distance": 0.0003, "Strength": 0.25},
        )
    if name in ("Canary vinyl", "Blue vinyl"):
        weave = noise(180, d=3)
        damp = noise(3.5, d=4)
        inputs["Roughness"] = n.rng(damp, 0.25, 0.75, 0.24, 0.46, True)
        inputs["Coat Weight"] = n.rng(damp, 0.25, 0.75, 0.35, 0.08, True)
        inputs["Coat Roughness"] = 0.16
        inputs["Sheen Weight"] = 0.18
        normal = n.n(
            "ShaderNodeBump",
            {"Height": weave, "Distance": 0.0005, "Strength": 0.28},
        )
    if name == "Awning":
        cloth = noise(220, d=3)
        inputs["Roughness"] = 0.78
        inputs["Sheen Weight"] = 0.45
        inputs["Sheen Roughness"] = 0.55
        normal = n.n(
            "ShaderNodeBump",
            {"Height": cloth, "Distance": 0.0008, "Strength": 0.38},
        )
    if name in ("Carnegie granite", "Granite curb"):
        g_z = n.n("ShaderNodeSeparateXYZ", {0: vec}).outputs[2]
        splash = n.rng(n.m("SUBTRACT", g_z, 15.0), 0.0, 0.45, 1.0, 0.0, True)
        speck = noise(190, d=4)
        g_col = n.mix(speck, (*(i * 0.52 for i in c), 1), (*(i * 1.18 for i in c), 1))
        inputs["Base Color"] = n.hsv(g_col, v=n.rng(splash, 0.0, 1.0, 1.0, 0.52, True))
        inputs["Roughness"] = n.rng(splash, 0.0, 1.0, 0.46, 0.16, True)
        normal = n.n(
            "ShaderNodeBump",
            {"Height": speck, "Distance": 0.008, "Strength": 0.52},
        )
    if name == "Terra cotta":
        # Fine sandstone/terracotta masonry grit + vertical rain-wash streaks & sill crevice darkening.
        rain = noise(1.0, n.scl(vec, (2.2, 2.2, 0.30)), d=5)
        grain = noise(140, d=4)
        course_z = n.m("FRACT", n.m("DIVIDE", n.n("ShaderNodeSeparateXYZ", {0: vec}).outputs[2], 0.42))
        sill_grime = n.rng(course_z, 0.74, 1.0, 0.0, 0.58, True)
        wash = n.m("MAXIMUM", n.rng(rain, 0.36, 0.58, 0.78, 0.0, True), sill_grime)
        stone_col = n.mix(
            noise(2.4, d=4), (*(i * 0.48 for i in c), 1), (*(i * 1.16 for i in c), 1)
        )
        inputs["Base Color"] = n.hsv(stone_col, v=n.rng(wash, 0.0, 0.78, 1.08, 0.42, True))
        inputs["Roughness"] = n.rng(wash, 0.0, 0.78, 0.86, 0.42, True)
        m_h = n.m("MULTIPLY_ADD", grain, 0.48, n.m("MULTIPLY", noise(18, d=4), 0.52))
        normal = n.n(
            "ShaderNodeBump",
            {"Height": m_h, "Distance": 0.018, "Strength": 0.85},
        )
    if name in ("Aged bronze", "Dark patina"):
        patina = noise(14, d=4)
        inputs["Roughness"] = n.rng(patina, 0.20, 0.80, rough * 0.75, min(0.85, rough * 1.45), True)
        inputs["Base Color"] = n.hsv(base, v=n.rng(patina, 0.20, 0.80, 0.78, 1.15))
    if name == "Cart • steel":
        inputs["Anisotropic"] = 0.82
        inputs["Anisotropic Rotation"] = 0.25
    if name == "Keratin":
        inputs["Coat Weight"] = 0.22
        inputs["Coat Roughness"] = 0.18
    if normal:
        inputs["Normal"] = normal
    bs = n.n("ShaderNodeBsdfPrincipled", inputs)
    # Aerial perspective without ray marching a city-sized volume.
    dist = n.n("ShaderNodeCameraData").outputs["View Distance"]
    height = n.n(
        "ShaderNodeSeparateXYZ", {0: n.n("ShaderNodeNewGeometry").outputs["Position"]}
    ).outputs[2]
    falloff = n.m(
        "MULTIPLY", dist, n.m("MULTIPLY", n.rng(height, 12.0, 160.0, 1.25, 0.55), -0.00058)
    )
    haze = n.m("SUBTRACT", 1, n.m("EXPONENT", falloff))
    air = n.n("ShaderNodeEmission", {"Color": (0.44, 0.54, 0.69, 1), "Strength": 0.74})
    haze = n.m("MULTIPLY", haze, n.n("ShaderNodeLightPath").outputs["Is Camera Ray"])
    surface = n.n("ShaderNodeMixShader", {0: haze, 1: bs, 2: air})
    n.n("ShaderNodeOutputMaterial", {"Surface": surface})
    return len(M) - 1


class Batch:
    def __init__(self):
        self.v = []
        self.f = []
        self.m = []

    def face(self, m, *pts):
        k = len(self.v)
        self.v.extend(pts)
        self.f.append((k, k + 1, k + 2, k + 3))
        self.m.append(m)

    def loft(self, m, a, b, caps=False):
        for i in range(len(a)):
            self.face(m, a[i - 1], a[i], b[i], b[i - 1])
        if caps and len(a) == 4:
            self.face(m, *a[::-1])
            self.face(m, *b)

    def box(self, m, x, y, z, w, d, h):
        k = len(self.v)
        for Z in (z - h / 2, z + h / 2):
            self.v.extend(
                [
                    (x - w / 2, y - d / 2, Z),
                    (x + w / 2, y - d / 2, Z),
                    (x + w / 2, y + d / 2, Z),
                    (x - w / 2, y + d / 2, Z),
                ]
            )
        for f in [
            (3, 2, 1, 0),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        ]:
            self.f.append(tuple(k + i for i in f))
            self.m.append(m)

    def rod(self, m, p, q, r, n=6, end=None):
        p, q = Vector(p), Vector(q)
        v = (q - p).normalized()
        a = v.orthogonal().normalized()
        b = v.cross(a)
        R = [a * cos(t * tau / n) + b * sin(t * tau / n) for t in range(n)]
        self.loft(
            m,
            [tuple(p + r * d) for d in R],
            [tuple(q + (end if end is not None else r) * d) for d in R],
        )

    def done(self, name):
        if not self.f:
            return
        me = mesh(name, self.v, self.f, smooth=False)
        for m in M:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", np.array(self.m, dtype=np.int32))
        self.__init__()
        return obj(me)


def palette():
    global parkgrid
    global \
        masonry, \
        steel, \
        iron, \
        stone, \
        asphalt, \
        concrete, \
        paint, \
        red, \
        gold, \
        glass, \
        glass2, \
        builds, \
        water, \
        foam, \
        tree, \
        lamp, \
        roof, \
        wood, \
        black, \
        tail
    masonry = [
        solid(
            "Granite " + str(i),
            (0.34 + i * 0.028, 0.265 + i * 0.024, 0.189 + i * 0.021),
            mode="stone",
        )
        for i in range(6)
    ]
    stone = masonry[2]
    steel = solid("Galvanized", (0.18, 0.21, 0.23), 0.31, 0.69)
    iron = solid("Oxide red", (0.155, 0.055, 0.027), 0.46, 0.43)
    wood = solid("Ipe", (0.27, 0.125, 0.049), mode="deck")
    concrete = solid("Quays", (0.29, 0.27, 0.25), mode="stone")
    asphalt = solid("Asphalt", (0.032, 0.036, 0.044), mode="wet")
    black = solid("Carbon", (0.009, 0.013, 0.018))
    paint = solid("Ivory", (0.81, 0.8, 0.69), mode="roadpaint")
    gold = solid("Yellow cab", (0.96, 0.43, 0.009), 0.18, 0.08, mode="auto")
    glass = solid("Sky glass", (0.012, 0.024, 0.032), 0.045, 0.0, mode="glass")
    glass2 = solid("Silver glass", (0.038, 0.055, 0.068), 0.05, 0.0, mode="glass")
    red = solid("Vermilion", (0.59, 0.032, 0.01), 0.31, 0.38)
    roof = solid("Tar", (0.101, 0.096, 0.081))
    lamp = solid("Sodium", (1, 0.46, 0.115), emit=6)
    tail = solid("Tail lights", (0.95, 0.021, 0.005), emit=3)
    tree = solid("Canopy", (0.061, 0.108, 0.028), mode="stone")
    water = solid("The Pond", (0.016, 0.047, 0.06), 0.175, 0.48, "river")
    foam = solid("Foam", (0.55, 0.74, 0.72))
    builds = [
        solid("District " + str(i), c, mode="facade")
        for i, c in enumerate(
            [
                (0.36, 0.18, 0.091),
                (0.49, 0.39, 0.29),
                (0.34, 0.32, 0.28),
                (0.11, 0.14, 0.18),
                (0.1, 0.081, 0.052),
                (0.26, 0.12, 0.08),
                (0.22, 0.23, 0.22),
                (0.44, 0.43, 0.38),
                (0.03, 0.07, 0.12),
                (0.085, 0.18, 0.226),
                (0.09, 0.135, 0.16),
                (0.07, 0.1, 0.13),
            ]
        )
    ]

    parkgrid = solid("432 Park • grid", (0.64, 0.62, 0.56), mode="facade")


def light(sc):
    world = bpy.data.worlds.new("Autumn afternoon")
    sc.world = world
    world.use_nodes = True
    n = NT(world.node_tree)
    sky = n.n("ShaderNodeTexSky")
    types = sky.bl_rna.properties["sky_type"].enum_items.keys()
    for choice in ["MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING"]:
        if choice in types:
            sky.sky_type = choice
            break
    sky.sun_elevation = radians(12.5)
    sky.sun_rotation = radians(119)
    sky.sun_disc = False
    sky.dust_density = 2.2
    if hasattr(sky, "ozone_density"):
        sky.ozone_density = 1.6
    # Add a visible solar disc to the environment, and illuminate with one finite sun.
    direction = Vector((0.93, -0.5, 0.215)).normalized()
    ray = n.n("ShaderNodeNewGeometry").outputs["Incoming"]
    dot = n.n(
        "ShaderNodeVectorMath", {0: ray, 1: tuple(-direction)}, operation="DOT_PRODUCT"
    ).outputs["Value"]
    horizon_warm = n.m("MULTIPLY", n.m("POWER", n.m("MAXIMUM", dot, 0), 18), 0.55)
    glow = n.m(
        "ADD",
        horizon_warm,
        n.m(
            "ADD",
            n.m("MULTIPLY", n.m("POWER", n.m("MAXIMUM", dot, 0), 220), 5.5),
            n.m("MULTIPLY", n.m("GREATER_THAN", dot, 0.99994), 120),
        ),
    )
    # Fractal cloud layer projected on a virtual horizontal plane.
    vertical = n.n("ShaderNodeSeparateXYZ", {0: ray}).outputs["Z"]
    scale = n.m("DIVIDE", 1, n.m("MAXIMUM", 0.1, n.m("ABSOLUTE", vertical)))
    uv = n.n("ShaderNodeVectorMath", {0: ray, "Scale": scale}, operation="SCALE")
    clouds = n.n(
        "ShaderNodeTexNoise",
        {
            "Vector": uv,
            "Scale": 1.26,
            "Detail": 7.0,
            "Roughness": 0.56,
            "Distortion": 0.36,
        },
    ).outputs["Fac"]
    f = n.m(
        "MULTIPLY",
        n.rng(clouds, 0.39, 0.61, 0, 0.92, True),
        n.rng(n.m("ABSOLUTE", vertical), 0, 0.26, 0, 1),
    )
    c = n.mix(n.rng(clouds, 0.36, 0.69), (3.45, 3.62, 3.90, 1), (0.26, 0.48, 0.84, 1))
    env = n.mix(f, sky, c)
    env = n.mix(glow, env, (1.0, 0.56, 0.20, 1), "ADD")
    n.n(
        "ShaderNodeOutputWorld",
        {"Surface": n.n("ShaderNodeBackground", {"Color": env, "Strength": 1.08})},
    )
    data = bpy.data.lights.new("Raking sun", "SUN")
    data.energy = 5.4
    data.angle = 0.058
    data.color = (1.0, 0.72, 0.46)
    sun = obj(data)
    sun.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    # Physical overcast post-rain aerial perspective via zero-noise Mist pass
    sc.view_layers[0].use_pass_mist = True
    world.mist_settings.use_mist = True
    world.mist_settings.start = 75.0
    world.mist_settings.depth = 980.0
    world.mist_settings.falloff = "QUADRATIC"
    grade(sc)


def grade(sc, images=None):
    """Haze and glare. share.py passes in its merged images instead of render layers."""
    sc.use_nodes = True
    comp = sc.node_tree
    comp.nodes.clear()
    if images is None:
        render_layers = comp.nodes.new("CompositorNodeRLayers")
        picture, mist = render_layers.outputs["Image"], render_layers.outputs["Mist"]
    else:
        source = {}
        for name, image in images.items():
            node = comp.nodes.new("CompositorNodeImage")
            node.image = image
            source[name] = node.outputs["Image"]
        denoise = comp.nodes.new("CompositorNodeDenoise")
        denoise.use_hdr = True
        denoise.prefilter = "ACCURATE"
        comp.links.new(source["color"], denoise.inputs["Image"])
        comp.links.new(source["albedo"], denoise.inputs["Albedo"])
        comp.links.new(source["normal"], denoise.inputs["Normal"])
        picture, mist = denoise.outputs["Image"], source["mist"]
    mist_scale = comp.nodes.new("CompositorNodeMath")
    mist_scale.operation = "MULTIPLY"
    mist_scale.inputs[1].default_value = 0.34
    comp.links.new(mist, mist_scale.inputs[0])
    haze = comp.nodes.new("CompositorNodeMixRGB")
    haze.blend_type = "MIX"
    haze.inputs[2].default_value = (0.42, 0.47, 0.54, 1.0)
    comp.links.new(mist_scale.outputs["Value"], haze.inputs["Fac"])
    comp.links.new(picture, haze.inputs[1])
    glare = comp.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 2.0
    glare.size = 7
    glare.mix = -0.78
    composite = comp.nodes.new("CompositorNodeComposite")
    comp.links.new(haze.outputs["Image"], glare.inputs["Image"])
    comp.links.new(glare.outputs["Image"], composite.inputs["Image"])


def eagle(sc):
    cam = obj(bpy.data.cameras.new("Eagle eye"))
    sc.camera = cam
    cam.rotation_mode = "QUATERNION"
    cam.data.lens = 24.0
    cam.data.sensor_width = 36.0
    cam.data.clip_start = 0.018
    cam.data.clip_end = 16000
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 48.0
    cam.data.dof.aperture_fstop = 4.0
    cam.data.dof.aperture_blades = 9
    from plumage import wing as make_wing

    bill = solid("Keratin", (0.91, 0.42, 0.029), 0.34)
    wings = [make_wing(sign) for sign in (-1, 1)]
    g = Batch()
    # Slim upper edge of a hooked bill at the bottom of the field of view.
    for i in range(18):

        def beak(u, a):
            r = 0.026 * (1 - u**2.5) ** 0.6
            return (
                r * sin(a),
                -0.078 + 0.013 * sin(pi * u) - 0.015 * u**5 + 0.62 * r * cos(a),
                -0.046 - 0.091 * u,
            )

        for j in range(24):
            a = j * tau / 24
            b = (j + 1) * tau / 24
            g.face(
                bill,
                beak(i / 18, a),
                beak(i / 18, b),
                beak((i + 1) / 18, b),
                beak((i + 1) / 18, a),
            )
    o = g.done("Hooked beak")
    o.parent = cam
    # Check the closest pass against conservative head and torso volumes.
    wing_points = []
    for wing, _, opening in wings:
        points = np.empty(3 * len(wing.data.vertices), np.float32)
        wing.data.vertices.foreach_get("co", points)
        wing_points.append((points.reshape((-1, 3)), opening))
    gap = 1e3
    prev = None
    for frame in range(-3, sc.frame_end + 6):
        if frame % 2 == 0 and not 360 <= frame <= 561:
            continue
        t = float(physical((frame - 1) / FPS))
        p, R, bank, h = pose(t)
        q = Matrix(R.tolist()).to_quaternion()
        if prev is not None and q.dot(prev) < 0:
            q.negate()
        prev = q.copy()
        # Physical f/4.0 DOF: hyperfocal on descent/climb, smooth diopter pull to the hot dog/tray across 455-484.
        dist = max(0.45, float(np.linalg.norm(p - FOOD)))
        if frame < 455:
            pull = 0.0
        elif frame <= 484:
            u = (frame - 455) / 29.0
            pull = u * u * u * (u * (6.0 * u - 15.0) + 10.0)
        elif frame <= 518:
            u = (frame - 484) / 34.0
            pull = 1.0 - u * u * u * (u * (6.0 * u - 15.0) + 10.0)
        else:
            pull = 0.0
        cam.data.dof.focus_distance = 1.0 / ((1.0 - pull) / 48.0 + pull / dist)
        cam.data.dof.keyframe_insert("focus_distance", frame=frame)
        cam.location = p
        cam.rotation_quaternion = q
        cam.keyframe_insert("location", frame=frame)
        cam.keyframe_insert("rotation_quaternion", frame=frame)
        for (o, sign, _), points in zip(wings, wing_points):
            offset, transform, flare = wing_motion(t, sign)
            o.location = Vector(p + offset)
            turn = Matrix(transform.tolist()).to_quaternion()
            turn.make_compatible(o.rotation_quaternion)
            o.rotation_quaternion = turn
            o.keyframe_insert("location", frame=frame)
            o.keyframe_insert("rotation_quaternion", frame=frame)
            opened = o.data.shape_keys.key_blocks["Spread outer primaries"]
            opened.value = flare
            opened.keyframe_insert("value", frame=frame)
            if 14.95 <= t <= 15.46:
                verts = (points[0] + flare * points[1]) @ transform.T + p + offset
                for center, rad in [
                    ([262.823, 237.667, 16.59], 0.231),
                    ([262.784, 237.711, 16.17], 0.38),
                ]:
                    gap = min(gap, np.linalg.norm(verts - center, axis=1).min() - rad)
    print(
        f"EAGLE | Sampled feather clearance to customer head/torso proxies {gap:.3f} m",
        flush=True,
    )
    if gap <= 0:
        raise ValueError("Wing intersects customer proxy")


def polygon(g, m, rings, z):
    from mathutils.geometry import tessellate_polygon

    loops = [[Vector((x, y, z)) for x, y in r] for r in rings if len(r) > 2]
    pts = [tuple(v) for ring in loops for v in ring]
    for tri in tessellate_polygon(loops):
        a, b, c = (pts[k] if isinstance(k, int) else tuple(k) for k in tri)
        if (b[0] - a[0]) * (c[1] - a[1]) < (b[1] - a[1]) * (c[0] - a[0]):
            b, c = c, b
        g.face(m, a, b, c, c)


def skyline():
    import blocks

    g = Batch()
    for i, (bid, year, rings, base, top, surface) in enumerate(blocks.load()):
        if i % 900 == 899:
            g.done("NYC • mapped roofs")
        special = bid in blocks.LANDMARKS
        mat = builds[
            (int(bid) % 8)
            if top < 104 or (year and int(float(year)) < 1950)
            else (8 + int(bid) % 4)
        ]
        if surface == "glass":
            mat = builds[9]
        if special:
            mat = {
                "1090180": builds[9],
                "1023728": builds[8],
                "1088565": builds[11],
                "1090184": builds[1],
                "1088817": parkgrid,
            }[bid]
        if bid == "1023449":
            mat = builds[5]
        for j, r in enumerate(rings):
            if len(r) < 3:
                continue
            if (
                sum(r[k - 1][0] * p[1] - p[0] * r[k - 1][1] for k, p in enumerate(r))
                < 0
            ) != (j > 0):
                r = r[::-1]
            for k, (x, y) in enumerate(r):
                u, v = r[k - 1]
                side = mat
                if bid == "1023728" and abs(v - y) > abs(x - u) and top > 136:
                    side = builds[1]
                g.face(side, (u, v, base), (x, y, base), (x, y, top), (u, v, top))
                length = hypot(u - x, v - y)
                if special and length > 0.5 and top > 60:
                    g.rod(steel, (x, y, base), (x, y, top), 0.105, 4)
                    # Facade relief on the nearby hero towers.
                    if length > 3:
                        n = ceil(length / (4.7 if bid == "1088817" else 1.65))
                        for a in range(1, n):
                            f = a / n
                            X = x + f * (u - x)
                            Y = y + f * (v - y)
                            g.box(
                                masonry[4] if bid in ["1088817", "1090184"] else steel,
                                X,
                                Y,
                                (base + top) / 2,
                                0.155,
                                0.155,
                                top - base,
                            )
                if length > 2 and top > 19 and not special:
                    g.rod(concrete, (u, v, top), (x, y, top), 0.135, 4)
        polygon(g, roof, rings, top)
        if base > 30:
            polygon(g, steel, rings, base)
        if base <= 0 and top > 34 and len(rings[0]) >= 4:
            X, Y = zip(*rings[0])
            cx = sum(X) / len(X)
            cy = sum(Y) / len(Y)
            if (
                -550 < cx < 780
                and -300 < cy < 1540
                and all(
                    blocks.inside((cx + dx, cy + dy), rings[0])
                    for dx in [-4, 0, 4]
                    for dy in [-4, 0, 4]
                )
                and not special
            ):
                g.box(concrete, cx, cy, top + 1.6, 7.89, 6.1, 3.2)
                for off in [-2, 2]:
                    g.box(steel, cx + off, cy, top + 3.46, 2.1, 4.2, 0.53)
                    for k in [-1, 1]:
                        g.rod(
                            black,
                            (cx + off, cy + k, top + 3.6),
                            (cx + off, cy + k, top + 3.8),
                            0.75,
                            10,
                            0.68,
                        )
                if int(bid) % 6 == 0:
                    g.rod(wood, (cx, cy, top + 3.4), (cx, cy, top + 9), 2.3, 18)
                    g.rod(
                        steel, (cx, cy, top + 9), (cx, cy, top + 10.3), 2.55, 18, 0.02
                    )
        if bid == "1088817" and top > 400:
            X, Y = zip(*rings[0])
            x = (max(X) + min(X)) / 2
            y = (max(Y) + min(Y)) / 2
            for z in [111, 181, 251, 321, 391]:
                g.box(
                    black, x, y, z, max(X) - min(X) + 0.32, max(Y) - min(Y) + 0.32, 7.4
                )
                for k in range(7):
                    for sg in (-1, 1):
                        g.box(
                            masonry[5],
                            x + sg * 14.23,
                            y + (k - 3) * 4.65,
                            z,
                            0.63,
                            0.69,
                            7.5,
                        )
                        g.box(
                            masonry[5],
                            x + (k - 3) * 4.65,
                            y + sg * 14.23,
                            z,
                            0.69,
                            0.63,
                            7.5,
                        )
    g.done("West 57th Street")


def landscape():
    from blocks import layer, inside, center
    from vendor.bl import scatter
    from collections import defaultdict

    g = Batch()
    grass = solid("Meadow", (0.108, 0.177, 0.039), mode="stone")
    gravel = solid("Footpaths", (0.39, 0.293, 0.177))
    g.box(concrete, 0, 0, 7.36, 5700, 6900, 14.7)
    park = [(-320, 28), (500, 23), (487, -1550), (-335, -1550)]
    polygon(g, grass, [park], 14.76)
    ponds = layer("water")
    for rings in ponds:
        polygon(g, water, rings, 14.87)
    excluded = []
    for kind, r in layer("osm-park"):
        if not inside(center(r), park):
            continue
        polygon(g, grass if kind == "lawn" else gravel, [r], 14.79)
        excluded.append(r)
    roads = defaultdict(list)
    for kind, r in layer("osm-roads") + layer("osm-south"):
        width = {
            "primary": 20,
            "secondary": 15,
            "tertiary": 11,
            "residential": 10,
            "unclassified": 8,
            "cycleway": 3,
            "service": 5,
            "track": 4,
            "footway": 2.5,
            "path": 2.5,
            "pedestrian": 6,
        }.get(kind, 2)
        for (x, y), (u, v) in zip(r, r[1:]):
            if min(y, v) > 1800 or max(y, v) < -1500:
                continue
            if 190 < x < 361 and 36 < y < 1450:
                continue
            d = hypot(x - u, y - v)
            if d < 0.01:
                continue
            a = (v - y) / d * width / 2
            b = (x - u) / d * width / 2
            z = 14.82 if width > 4 else 14.81
            g.face(
                asphalt if width > 4 else gravel,
                (x - a, y - b, z),
                (x + a, y + b, z),
                (u + a, v + b, z),
                (u - a, v - b, z),
            )
            if width > 9:
                for i in range(int(d / 10)):
                    f = (i + 0.5) * 10 / d
                    g.rod(
                        paint,
                        (x + (u - x) * f, y + (v - y) * f, z + 0.015),
                        (
                            x + (u - x) * (f + 3 / d),
                            y + (v - y) * (f + 3 / d),
                            z + 0.015,
                        ),
                        0.061,
                        4,
                    )
            for i in range(ceil(d / 4) + 1):
                f = i / ceil(d / 4)
                A = x + (u - x) * f
                B = y + (v - y) * f
                roads[int(A // 20), int(B // 20)].append((A, B, width / 2))
    g.done("Park paths • NYC hydrography")
    # A reusable stand of branching trees with lobed canopies and leaf clusters.
    leaves = [
        solid("Canopy " + str(i), c, mode="stone")
        for i, c in enumerate(
            [
                (0.051, 0.105, 0.017),
                (0.11, 0.18, 0.027),
                (0.234, 0.322, 0.07),
                (0.45, 0.235, 0.026),
                (0.34, 0.089, 0.013),
                (0.55, 0.35, 0.035),
                (0.064, 0.142, 0.037),
            ]
        )
    ]
    prototypes = []
    for j in range(10):
        palette0 = leaves[j % 7]
        g.rod(wood, (0, 0, 0), (0, 0, 8), 0.32, 7, 0.13)
        for k in range(13):
            angle = k * 2.399
            r = (1 - k / 14) * 4.1
            X, Y, Z = r * cos(angle), r * sin(angle), 7 + 0.46 * k + U(-1, 1)
            g.rod(wood, (0, 0, 3 + k * 0.32), (X, Y, Z), 0.135, 5, 0.048)
            for sub in range(5):
                x, y, z = X + U(-1, 1), Y + U(-1, 1), Z + U(-1, 1)
                R = U(0.93, 1.96)
                mat = palette0 if sub else pick(leaves[:3])
                last = None
                for tr in range(5):
                    a = pi * (tr / 4 - 0.5)
                    ring = [
                        (
                            x + R * cos(a) * cos(b) * U(0.8, 1.16),
                            y + R * cos(a) * sin(b) * U(0.8, 1.16),
                            z + R * sin(a) * U(0.86, 1.17),
                        )
                        for b in [tau * i / 6 for i in range(6)]
                    ]
                    if last:
                        g.loft(mat, last, ring)
                    last = ring
        old = g.done("Park tree")
        prototypes.append(old.data)
        bpy.data.objects.remove(old, do_unlink=True)
    locs = []
    scales = []
    for x, y, dbh in layer("trees"):
        if abs(x) < 1250 and abs(y) < 1350 and not (250 < x < 294 and y > 24):
            locs.append((x, y, 14.75))
            scales.append(min(1.35, max(0.42, dbh * 0.039)))
    # The municipal inventory is sparse in the park. Keep inferred vegetation separate.
    for i in range(9800):
        x, y = U(-315, 495), U(-930, 22)
        if not inside((x, y), park) or any(
            inside((x, y), p[0]) for p in ponds if p[0] and abs(p[0][0][1] - y) < 680
        ):
            continue
        if any(inside((x, y), ring) for ring in excluded):
            continue
        a, b = int(x // 20), int(y // 20)
        if any(
            (x - X) ** 2 + (y - Y) ** 2 < (w + 2.6) ** 2
            for h in range(a - 1, a + 2)
            for l in range(b - 1, b + 2)
            for X, Y, w in roads[h, l]
        ):
            continue
        if (x - 175) ** 2 / 148**2 + (y + 490) ** 2 / 130**2 < 1:
            continue
        locs.append((x, y, 14.75))
        scales.append(U(0.6, 1.39))
    scatter(
        "Autumn • trees",
        prototypes,
        locs,
        [(0, 0, U(0, tau)) for _ in locs],
        scales,
        [rng.randrange(len(prototypes)) for _ in locs],
    )


def build(sc):
    palette()
    light(sc)
    skyline()
    landscape()
    eagle(sc)
    from street import stage

    stage(sc)
