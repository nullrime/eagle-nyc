"""Things on the street that react or drift: a flock of pigeons and steam."""

import bpy, random
import numpy as np
from math import sin, cos, pi, tau, exp
import street as S
import world as W
from world import Batch, solid
from vendor.bl import mesh, obj, material
from compat import channels
from action import GROUND, orb, tube, node, finish
from flock import birds, MODELS, GONE
from timing import FPS, physical, screen


def moment(frame):
    return float(physical((frame - 1) / FPS))


def curves(o, path, frames, values):
    """Write whole linear channels at once. Thousands of keys are slow one by one."""
    values = np.asarray(values, float).reshape(len(frames), -1)
    setattr(o, path, tuple(values[0]))
    o.keyframe_insert(path, frame=float(frames[0]))
    for c in channels(o):
        if c.data_path != path:
            continue
        c.keyframe_points.add(len(frames) - 1)
        c.keyframe_points.foreach_set(
            "co", np.column_stack([frames, values[:, c.array_index]]).ravel()
        )
        for k in c.keyframe_points:
            k.interpolation = "LINEAR"
        c.update()


def plumage():
    """Four common street colorings: blue bar, dark checker, red and pied."""
    out = []
    for i, (back, wing, bar, neck) in enumerate(
        [
            ((0.17, 0.19, 0.22), (0.31, 0.34, 0.38), (0.018, 0.019, 0.023), (0.025, 0.105, 0.075)),
            ((0.055, 0.062, 0.076), (0.09, 0.10, 0.12), (0.014, 0.015, 0.018), (0.075, 0.030, 0.095)),
            ((0.22, 0.12, 0.085), (0.36, 0.23, 0.17), (0.12, 0.045, 0.028), (0.16, 0.065, 0.045)),
            ((0.52, 0.52, 0.50), (0.62, 0.62, 0.60), (0.075, 0.08, 0.09), (0.045, 0.085, 0.080)),
        ][:MODELS]
    ):
        out.append(
            [
                solid(f"Pigeon back {i}", back, 0.74),
                solid(f"Pigeon wing {i}", wing, 0.70),
                solid(f"Pigeon bar {i}", bar, 0.66),
                # A metallic sheen stands in for the iridescent neck.
                solid(f"Pigeon neck {i}", neck, 0.30, 0.55),
            ]
        )
    return out


def torso(mats, feet, bill):
    back, wing, bar, neck = mats
    g = Batch()
    tube(
        g,
        back,
        [(0, -0.128, 0.150), (0, -0.085, 0.158), (0, -0.02, 0.166), (0, 0.045, 0.176), (0, 0.078, 0.193)],
        [0.017, 0.040, 0.057, 0.052, 0.037],
        12,
    )
    tube(
        g,
        neck,
        [(0, 0.062, 0.184), (0, 0.092, 0.216), (0, 0.101, 0.250), (0, 0.105, 0.268)],
        [0.043, 0.031, 0.022, 0.018],
        12,
    )
    orb(g, back, (0, 0.110, 0.274), (0.0195, 0.024, 0.0205), 10)
    tube(g, bill, [(0, 0.129, 0.273), (0, 0.144, 0.269), (0, 0.153, 0.263)], [0.0065, 0.0042, 0.0006], 6)
    orb(g, W.paint, (0, 0.128, 0.279), (0.006, 0.006, 0.004), 6)
    for s in (-1, 1):
        orb(g, feet, (s * 0.0178, 0.115, 0.277), (0.0035, 0.0042, 0.0042), 6)
        g.rod(feet, (s * 0.022, -0.004, 0.122), (s * 0.024, 0.004, 0.006), 0.0044, 6)
        for a in (-0.55, 0, 0.55):
            tip = (s * 0.024 + 0.032 * sin(a), 0.004 + 0.032 * cos(a), 0.003)
            g.rod(feet, (s * 0.024, 0.004, 0.006), tip, 0.0034, 5)
    # Tail feathers with a dark band at the tip.
    for k in range(-3, 3):
        a, b = k * 0.10, (k + 1) * 0.10

        def at(q, r):
            return (r * sin(q), -0.105 - r * cos(q), 0.152 - 0.06 * r + 0.002 * abs(k))

        g.face(wing, at(a, 0.0), at(b, 0.0), at(b, 0.088), at(a, 0.088))
        g.face(bar, at(a, 0.088), at(b, 0.088), at(b, 0.118), at(a, 0.118))
    return g


def folded(mats):
    back, wing, bar, _ = mats
    g = Batch()
    for s in (-1, 1):
        rings = []
        for y, z, h, out in [
            (0.066, 0.186, 0.012, 0.040),
            (0.035, 0.182, 0.036, 0.056),
            (-0.025, 0.174, 0.040, 0.060),
            (-0.085, 0.164, 0.026, 0.045),
            (-0.150, 0.152, 0.010, 0.021),
            (-0.185, 0.148, 0.002, 0.012),
        ]:
            rings.append([(s * (out - 0.016 * (q * q)), y, z + q * h) for q in (-1, -0.4, 0.3, 1)])
        for i, (a, b) in enumerate(zip(rings, rings[1:])):
            for j in range(3):
                m = bar if i == 4 or (i in (2, 3) and j == 0) else wing
                g.face(m, a[j], a[j + 1], b[j + 1], b[j])
    return g


def inner_wing(s, mats):
    back, wing, bar, _ = mats
    g = Batch()
    for x0, x1, lead0, lead1 in [(0, 0.06, 0.045, 0.058), (0.06, 0.125, 0.058, 0.066)]:
        for a, b, m in [(0, 0.42, wing), (0.42, 0.78, wing), (0.78, 1, bar)]:
            corners = []
            for x, lead, c in [(x0, lead0, a), (x1, lead1, a), (x1, lead1, b), (x0, lead0, b)]:
                corners.append((s * x, lead - 0.145 * c, 0.013 * sin(pi * min(1, c * 1.25))))
            g.face(m, *corners)
    return g


def outer_wing(s, mats):
    back, wing, bar, _ = mats
    g = Batch()
    # Coverts, then eight separate primaries sweeping back to a point.
    g.face(wing, (0, 0.066, 0), (s * 0.075, 0.063, 0), (s * 0.055, 0.012, 0.004), (0, 0.004, 0.010))
    for i in range(8):
        u = i / 7
        a = 0.06 + 1.38 * (1 - u)
        length = 0.112 + 0.088 * u - 0.012 * (u > 0.95)
        root = np.array((0.008 + 0.060 * u, 0.020 + 0.036 * u, 0.0012 * i))
        along = np.array((cos(a), -sin(a), 0))
        across = np.array((sin(a), cos(a), 0)) * 0.0125
        pts = [root - across, root + across, root + along * length * 0.8 + across * 0.9, root + along * length * 0.8 - across]
        tip = [pts[3], pts[2], root + along * length + across * 0.25, root + along * length - across * 0.25]
        for m, quad in ((wing, pts), (bar, tip)):
            g.face(m, *[(s * x, y, z) for x, y, z in quad])
    return g


def pigeons(last=640):
    feet = solid("Pigeon feet", (0.42, 0.075, 0.055), 0.52)
    bill = solid("Pigeon bill", (0.045, 0.042, 0.045), 0.42)
    kits = []
    for i, mats in enumerate(plumage()):
        parts = [
            ("Torso", torso(mats, feet, bill), True),
            ("Folded", folded(mats), True),
            ("Inner left", inner_wing(-1, mats), False),
            ("Inner right", inner_wing(1, mats), False),
            ("Outer left", outer_wing(-1, mats), False),
            ("Outer right", outer_wing(1, mats), False),
        ]
        kit = []
        for name, g, smooth in parts:
            o = finish(g, f"Pigeon {i} {name}", None, smooth)
            kit.append(o.data)
            bpy.data.objects.remove(o)
        kits.append(kit)

    tiny = 0.00001
    for k, bird in enumerate(birds()):
        body, rest, il, ir, ol, outer = kits[bird.model]
        root = node(f"Pigeon {k:02d}")
        root.scale = (bird.size,) * 3
        for me in (body, rest):
            o = obj(me, f"Pigeon {k:02d} {me.name}")
            o.parent = root
            if me is rest:
                tucked = o
        joints = []
        for s, a, b in ((-1, il, ol), (1, ir, outer)):
            arm = obj(a, f"Pigeon {k:02d} arm {s}")
            arm.parent = root
            arm.location = (s * 0.030, 0.012, 0.196)
            hand = obj(b, f"Pigeon {k:02d} hand {s}")
            hand.parent = arm
            hand.location = (s * 0.124, 0, 0)
            joints.append((s, arm, hand))
        up = int(screen(bird.flush) * FPS)
        # Sparse keys while feeding, then every frame. Wings beat too fast for
        # whole-frame keys outside the slow-motion ramp, so they get four per frame.
        frames = np.array(sorted({*range(-3, up, 4), *range(up, last)}), float)
        times = [moment(f) for f in frames]
        curves(root, "location", frames, [bird.position(t) for t in times])
        curves(root, "rotation_euler", frames, [bird.attitude(t) for t in times])
        gone = screen(bird.flush + GONE) * FPS + 1
        curves(root, "scale", [gone - 1, gone], [(bird.size,) * 3, (tiny,) * 3])
        beats = np.arange(up - 1, last, 0.25)
        times = [moment(f) for f in beats]
        angles = [bird.wings(t) for t in times]
        spread = [max(tiny, bird.spread(t)) for t in times]
        for s, arm, hand in joints:
            curves(arm, "rotation_euler", beats, [(0, -s * a, 0) for a, _ in angles])
            curves(hand, "rotation_euler", beats, [(0, -s * b, 0) for _, b in angles])
            curves(arm, "scale", beats, [(v,) * 3 for v in spread])
        curves(tucked, "scale", beats, [(max(tiny, 1 - v),) * 3 for v in spread])


def vapor():
    """Soft puff on a flat card. Object color alpha sets its density."""
    m, n = material("Steam")
    if n is None:
        return m
    vec = n.n("ShaderNodeTexCoord").outputs["Object"]
    info = n.n("ShaderNodeObjectInfo").outputs
    shift = n.n(
        "ShaderNodeVectorMath",
        {0: vec, 1: n.n("ShaderNodeCombineXYZ", {2: n.m("MULTIPLY", info["Random"], 40)})},
        operation="ADD",
    )
    billow = n.noise(shift, 1.55, 5.0, 0.58, 0.45)
    radius = n.n("ShaderNodeVectorMath", {0: vec}, operation="LENGTH").outputs["Value"]
    edge = n.rng(n.m("ADD", radius, n.m("MULTIPLY", n.m("SUBTRACT", 0.5, billow), 0.9)), 0.12, 0.92, 1, 0, True)
    # The card itself must never show, whatever the noise does.
    edge = n.m("MULTIPLY", edge, n.rng(radius, 0.62, 0.98, 1, 0, True))
    thick = n.m("MULTIPLY", n.m("MULTIPLY", edge, n.rng(billow, 0.30, 0.68, 0.25, 1.0, True)), info["Alpha"])
    glow = n.n(
        "ShaderNodeEmission",
        {"Color": n.mix(billow, (0.27, 0.31, 0.37, 1), (0.80, 0.82, 0.84, 1)), "Strength": 0.62},
    )
    mixed = n.n("ShaderNodeMixShader", {0: thick, 1: n.n("ShaderNodeBsdfTransparent"), 2: glow})
    n.n("ShaderNodeOutputMaterial", {"Surface": mixed})
    m.cycles.emission_sampling = "NONE"
    return m


def plume(name, xyz, start, stop, rate, life, rise, width, drift, density, seed):
    """Overlapping camera-facing puffs. Cheap, and no volume noise at low sample counts."""
    r = random.Random(seed)
    card = bpy.data.meshes.get("Steam puff")
    if card is None:
        card = mesh("Steam puff", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], mat=vapor())
    camera = bpy.context.scene.camera
    for i in range(int((stop - start) * rate)):
        born = start + (i + r.uniform(-0.3, 0.3)) / rate
        span = life * r.uniform(0.8, 1.2)
        o = obj(card, f"{name} {i:03d}")
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
        a, off = r.uniform(0, tau), r.uniform(0, 0.35) * width[0]
        sway, w = r.uniform(0, tau), r.uniform(1.2, 2.2)
        ages = np.linspace(0, 1, 17)
        frames = np.array([screen(born + u * span) * FPS + 1 for u in ages])
        places, sizes, colors = [], [], []
        for u in ages:
            d = u * span
            wide = width[0] + (width[1] - width[0]) * u**0.75
            places.append(
                (
                    xyz[0] + off * cos(a) + drift[0] * d * d / (d + 0.6) + 0.16 * wide * sin(w * d + sway),
                    xyz[1] + off * sin(a) + drift[1] * d * d / (d + 0.6) + 0.16 * wide * cos(w * d + sway),
                    xyz[2] + rise * (1 - exp(-1.6 * u)) / (1 - exp(-1.6)),
                )
            )
            fade = min(1, u / 0.05) * (1 - u) ** 1.1
            colors.append((1, 1, 1, density * fade))
            sizes.append((max(0.00001, wide if 0 < u < 1 else 0),) * 3)
        curves(o, "location", frames, places)
        curves(o, "scale", frames, sizes)
        curves(o, "color", frames, colors)
        if camera:
            face = o.constraints.new("TRACK_TO")
            face.target = camera
            face.track_axis = "TRACK_Z"
            face.up_axis = "UP_Y"


def stack(x, y):
    """Orange and white Con Edison steam stack standing over an open manhole."""
    orange = solid("Stack orange", (0.86, 0.155, 0.012), 0.48)
    white = solid("Stack white", (0.74, 0.74, 0.70), 0.50)
    z = S.ground_z(x, y)
    g = Batch()
    g.rod(W.black, (x, y, z), (x, y, z + 0.10), 0.47, 24, 0.43)
    bands = 7
    for i in range(bands):
        lo, hi = z + 0.10 + i * 0.37, z + 0.10 + (i + 1) * 0.37
        g.rod(white if i % 2 else orange, (x, y, lo), (x, y, hi), 0.29, 24)
    top = z + 0.10 + bands * 0.37
    g.rod(W.steel, (x, y, top - 0.03), (x, y, top + 0.03), 0.305, 24)
    g.rod(W.black, (x, y, top + 0.03), (x, y, top + 0.031), 0.305, 24, 0.0)
    for i in range(3):
        a = tau * i / 3 + 0.4
        foot = (x + 0.78 * cos(a), y + 0.78 * sin(a), z + 0.02)
        g.rod(W.steel, foot, (x + 0.29 * cos(a), y + 0.29 * sin(a), z + 1.2), 0.022, 6)
    g.done("Steam stack")
    return top


VENT = (265.75, 266.0)


def steam():
    # A thin wisp over the hot pan, below the umbrella.
    plume("Pan steam", (260.98, 241.40, GROUND + 1.36), 10.6, 18.6, 9, 1.25, 0.95, (0.075, 0.27), (0.10, 0.06), 0.62, 11)
    top = stack(*VENT)
    plume("Stack steam", (*VENT, top - 0.12), -4.0, 19.0, 6, 3.3, 5.2, (0.36, 1.9), (-0.42, 0.55), 0.95, 12)
    # Loose manhole covers farther along the avenue, and one under the descent.
    for i, y in enumerate((165, 316, 362)):
        x = S.mid(y) + 2.85
        plume(f"Manhole {y}", (x, y, S.ground_z(x, y) + 0.05), -3.0, 26.0, 3.2, 2.6, 2.9, (0.38, 1.25), (-0.3, 0.45), 0.62, 13 + i)


def stage():
    pigeons()
    steam()
