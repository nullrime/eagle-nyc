"""Geometry and shading for a Midtown flyover at golden hour."""

import bpy, random
from math import ceil, cos, hypot, pi, radians, sin, tau
import numpy as np
from mathutils import Vector, Matrix
from vendor.bl import mesh, obj, material, NT
from timing import physical
from flight import pose, FPS, focus, FOOD, wing_motion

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
        # Continuous metre-space cells with different lit offices on every floor.
        h = U(3.2, 4.1)
        w = U(1.65, 2.7)
        if name == "432 Park • grid":
            h = w = 4.72
        xyz = n.n("ShaderNodeSeparateXYZ", {0: vec}).outputs
        a = n.m("FRACT", n.m("DIVIDE", n.m("ADD", xyz[0], xyz[1]), w))
        z = n.m("FRACT", n.m("DIVIDE", xyz[2], h))
        mask = n.m(
            "MULTIPLY",
            n.m("LESS_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", a, 0.5)), U(0.32, 0.477)),
            n.m("LESS_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", z, 0.51)), U(0.28, 0.447)),
        )
        norm = n.n(
            "ShaderNodeSeparateXYZ", {0: n.n("ShaderNodeNewGeometry").outputs["Normal"]}
        ).outputs[2]
        mask = n.m("MULTIPLY", mask, n.m("LESS_THAN", n.m("ABSOLUTE", norm), 0.5))
        cell = n.n(
            "ShaderNodeVectorMath",
            {0: vec, 1: (1 / w, 1 / w, 1 / h)},
            operation="MULTIPLY",
        )
        cell = n.n("ShaderNodeVectorMath", {0: cell}, operation="FLOOR")
        val = n.n("ShaderNodeTexWhiteNoise", {"Vector": cell}).outputs["Value"]
        tint = n.mix(val, (0.012, 0.03, 0.045, 1), (0.09, 0.17, 0.22, 1))
        base = n.mix(mask, base, tint)
        rough = n.rng(mask, 0, 1, 0.62, 0.135)
        metal = n.rng(mask, 0, 1, 0.07, 0.63)
        emit = n.m("MULTIPLY", mask, n.m("GREATER_THAN", val, 0.975))
        glow = (1, 0.54, 0.22, 1)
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
        breakup = noise(0.52, d=5)
        rough = n.rng(breakup, 0.4, 0.58, 0.085, 0.47)
        base = n.mix(breakup, (0.007, 0.013, 0.019, 1), (0.083, 0.084, 0.085, 1))
        normal = n.n(
            "ShaderNodeBump",
            {"Height": noise(42, d=3), "Distance": 0.003, "Strength": 0.34},
        )
    if mode == "skin":
        base = n.mix(
            noise(57), (*(i * 0.81 for i in c), 1), (*(i * 1.14 for i in c), 1)
        )
        normal = n.n(
            "ShaderNodeBump",
            {"Height": noise(520, d=2), "Strength": 0.25, "Distance": 0.00021},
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
    inputs = {
        "Base Color": base,
        "Roughness": rough,
        "Metallic": metal,
        "Emission Color": glow,
        "Emission Strength": emit,
    }
    if mode == "skin":
        inputs["Subsurface Weight"] = 0.11
        inputs["Subsurface Scale"] = 0.006
    if mode == "wet":
        inputs["Coat Weight"] = 0.52
        inputs["Coat Roughness"] = rough
    if mode == "auto":
        inputs["Coat Weight"] = 0.7
        inputs["Coat Roughness"] = 0.135
    if normal:
        inputs["Normal"] = normal
    bs = n.n("ShaderNodeBsdfPrincipled", inputs)
    # Aerial perspective without ray marching a city-sized volume.
    dist = n.n("ShaderNodeCameraData").outputs["View Distance"]
    haze = n.m("SUBTRACT", 1, n.m("EXPONENT", n.m("MULTIPLY", dist, -0.00029)))
    air = n.n("ShaderNodeEmission", {"Color": (0.54, 0.625, 0.74, 1), "Strength": 0.83})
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
    asphalt = solid("Asphalt", (0.041, 0.047, 0.061), mode="deck")
    black = solid("Carbon", (0.009, 0.013, 0.018))
    paint = solid("Ivory", (0.81, 0.8, 0.69), 0.38, 0.14)
    gold = solid("Yellow cab", (0.96, 0.43, 0.009), 0.22, 0.45)
    glass = solid("Sky glass", (0.041, 0.115, 0.178), 0.13, 0.77)
    glass2 = solid("Silver glass", (0.16, 0.27, 0.35), 0.12, 0.73)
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
    sky.sun_elevation = radians(13)
    sky.sun_rotation = radians(119)
    sky.sun_disc = False
    sky.dust_density = 1.6
    # Add a visible solar disc to the environment, and illuminate with one finite sun.
    direction = Vector((0.93, -0.5, 0.246)).normalized()
    ray = n.n("ShaderNodeNewGeometry").outputs["Incoming"]
    dot = n.n(
        "ShaderNodeVectorMath", {0: ray, 1: tuple(-direction)}, operation="DOT_PRODUCT"
    ).outputs["Value"]
    glow = n.m(
        "ADD",
        n.m("MULTIPLY", n.m("POWER", n.m("MAXIMUM", dot, 0), 220), 5),
        n.m("MULTIPLY", n.m("GREATER_THAN", dot, 0.99994), 115),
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
    c = n.mix(n.rng(clouds, 0.36, 0.69), (3.9, 3.8, 3.7, 1), (0.35, 0.52, 0.76, 1))
    env = n.mix(f, sky, c)
    env = n.mix(glow, env, (1, 0.59, 0.22, 1), "ADD")
    n.n(
        "ShaderNodeOutputWorld",
        {"Surface": n.n("ShaderNodeBackground", {"Color": env, "Strength": 0.68})},
    )
    data = bpy.data.lights.new("Raking sun", "SUN")
    data.energy = 4.65
    data.angle = 0.029
    data.color = (1, 0.635, 0.37)
    sun = obj(data)
    sun.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()


def eagle(sc):
    cam = obj(bpy.data.cameras.new("Eagle eye"))
    sc.camera = cam
    cam.rotation_mode = "QUATERNION"
    cam.data.lens = 17.8
    cam.data.sensor_width = 36
    cam.data.clip_start = 0.018
    cam.data.clip_end = 16000
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 74
    cam.data.dof.aperture_fstop = 7.1
    dark = [
        solid(
            "Umber " + str(i),
            (0.029 + 0.012 * i, 0.015 + 0.007 * i, 0.008 + 0.005 * i),
            mode="plume",
        )
        for i in range(5)
    ]
    shaft = solid("Rachis", (0.142, 0.085, 0.044))
    bill = solid("Keratin", (0.91, 0.42, 0.029), 0.34)
    # Body local coordinates: -Z is forward. Each primary has a cambered vane,
    # separate shaft, variable lengths and a fine scalloped trailing edge.
    wings = []
    for sign in (-1, 1):
        g = Batch()
        spread = []
        for layer in range(3):
            count = (11, 15, 20)[layer]
            for i in range(count):
                u = i / (count - 1)
                L = (0.95, 0.63, 0.45)[layer] * (1 - 0.39 * u)
                if layer == 0:
                    L *= (
                        0.88,
                        1.0,
                        1.035,
                        1.0,
                        0.96,
                        0.955,
                        0.94,
                        0.92,
                        0.89,
                        0.87,
                        0.82,
                    )[i]
                sweep = 0.48 - 1.11 * u
                w = (0.066, 0.058, 0.048)[layer]

                def feather(f, v):
                    edge = (
                        w
                        * (sin(pi * (0.01 + 0.98 * f)) ** 0.61)
                        * (1 + 0.03 * sin(88 * f + i))
                    )
                    return (
                        sign * (0.063 + L * f + u * 0.14),
                        0.036 * layer
                        + 0.075 * sin(f * pi)
                        - 0.031 * v * v
                        - 0.037 * f * f
                        + 0.012 * sin(i * 1.73) * f,
                        -0.17
                        + u * 0.35
                        - sweep * L * f
                        + v * edge
                        - 0.126 * f * f
                        + 0.075 * layer,
                    )

                m = pick(dark)
                first = len(g.v)
                for j in range(18):
                    a, b = j / 18, (j + 1) / 18
                    for v in [-1, -0.38, 0, 0.32]:
                        e = {-1: -0.38, -0.38: 0, 0: 0.32, 0.32: 1}[v]
                        g.face(
                            m,
                            feather(a, v),
                            feather(b, v),
                            feather(b, e),
                            feather(a, e),
                        )
                    if j < 16:
                        g.rod(shaft, feather(a, 0), feather(b, 0), 0.0025 * (1 - a), 4)
                # Adjacent feather shafts fan out from the wrist while braking.
                for vx, vy, vz in g.v[first:]:
                    f = max(0, (abs(vx) - 0.063 - u * 0.14) / L)
                    spread.append(
                        (0.0, 0.062 * sin(1.5 * i) * f**2, (u - 0.43) * 0.31 * f**2)
                    )
        o = g.done("Right primaries" if sign == 1 else "Left primaries")
        o.rotation_mode = "QUATERNION"
        o.shape_key_add(name="Glide")
        key = o.shape_key_add(name="Spread outer primaries")
        opening = np.asarray(spread, dtype=np.float32)
        coords = np.empty_like(opening)
        o.data.vertices.foreach_get("co", coords.ravel())
        key.data.foreach_set("co", (coords + opening).ravel())
        wings.append((o, sign, opening))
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
        # Rack focus from the avenue to the bun and back.
        dist = max(0.48, float(np.linalg.norm(p - FOOD)))
        f = focus(t)
        cam.data.dof.focus_distance = 1 / ((1 - f) / 54 + f / min(1.7, dist))
        cam.data.dof.keyframe_insert("focus_distance", frame=frame)
        cam.data.dof.aperture_fstop = 8 - 3.8 * f
        cam.data.dof.keyframe_insert("aperture_fstop", frame=frame)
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
