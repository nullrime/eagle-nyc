"""Street-level details on the existing arched bays. Local -Y faces the street."""

from math import sin, cos, pi
import world as W
import street as S


def hardware(g, x, j, r, h, signs):
    bronze = W.solid("Aged bronze", (0.192, 0.111, 0.044), 0.323, 0.71)
    frame = W.solid("Bronze reveals", (0.031, 0.021, 0.015), 0.292, 0.47)
    plaque = W.solid("Opal lettering", (0.94, 0.73, 0.45), 0.34, emit=0.9)
    interior = W.solid("Vestibule", (0.036, 0.024, 0.019), 0.26, 0.24)
    amber = W.solid("Sconce glass", (0.92, 0.44, 0.144), 0.27, emit=3.45)
    # Granite doorway threshold step nosing + recessed bronze entrance bay
    g.box(S.curb_granite, x, -0.28, 0.045, 3.16, 0.34, 0.09)
    # Mullions, recessed panels, brass door rails and kick plates.
    g.box(frame, x, -0.209, 2.52, 3.06, 0.062, 0.5)
    g.box(interior, x, -0.234, 1.11, 2.98, 0.039, 2.22)
    signs.append(
        ("CARNEGIE   HALL" if j % 3 != 1 else "BOX   OFFICE", x, 2.521, 0.149, plaque)
    )
    for k in (-1, 1):
        for zz in (2.31, 2.735):
            g.box(bronze, x, -0.254, zz, 3.02, 0.024, 0.021)
        for t in (0.023, 0.723, 1.439):
            g.box(bronze, x + k * t, -0.267, 1.118, 0.051, 0.081, 2.224)
        for c in (0.369, 1.087):
            g.box(W.glass, x + k * c, -0.266, 1.313, 0.64, 0.04, 1.68)
            g.box(bronze, x + k * c, -0.272, 0.216, 0.652, 0.04, 0.325)
            g.box(frame, x + k * c, -0.285, 0.37, 0.681, 0.068, 0.071)
        g.rod(
            bronze,
            (x + k * 0.131, -0.396, 0.836),
            (x + k * 0.131, -0.396, 1.399),
            0.022,
            10,
        )
        for a in (0.862, 1.357):
            g.rod(
                bronze, (x + k * 0.131, -0.31, a), (x + k * 0.131, -0.396, a), 0.022, 10
            )
        for z in (0.122, 0.392, 2.202):
            g.box(bronze, x, -0.31, z, 2.9, 0.034, 0.033)
    # Separate stones in the arch, including a projecting keystone.
    for a in range(19):
        s = (a + 0.037) * pi / 19
        t = (a + 0.96) * pi / 19
        ext = 0.413 if a == 9 else 0.302

        def arch(angle, R, y):
            return x + R * cos(angle), y, h + R * sin(angle)

        def block(y):
            return [
                arch(s, r, y),
                arch(t, r, y),
                arch(t, r + ext, y),
                arch(s, r + ext, y),
            ]

        g.loft(S.stone, block(-0.165), block(-0.326 if a == 9 else -0.263), True)
    # Light boxes and sconce cages sit on the piers between successive bays.
    if j:
        col = x - 2.55
        g.box(S.stone, col, -0.18, 0.38, 1.18, 0.18, 0.76)
        g.box(S.stone, col, -0.20, 3.38, 1.24, 0.22, 0.18)
        g.box(frame, col, -0.229, 1.549, 0.986, 0.192, 1.507)
        g.box(bronze, col, -0.329, 1.549, 0.931, 0.031, 1.451)
        color = [S.red, S.green, S.navy, W.black][j % 4]
        g.box(color, col, -0.35, 1.549, 0.845, 0.027, 1.367)
        for u in range(8):
            w = 0.14 + 0.46 * (0.5 + 0.5 * sin(u * 0.53 + 1.53 * j))
            g.box(
                plaque, col - 0.307 + w / 2, -0.372, 1.232 + 0.063 * u, w, 0.009, 0.023
            )
        signs.extend(
            [
                (s, col, z, d, plaque)
                for s, z, d in [
                    (["PIANO", "JAZZ", "STRINGS", "BACH"][j % 4], 1.929, 0.164),
                    ("TONIGHT", 1.752, 0.1),
                    ("8 PM", 1.017, 0.104),
                ]
            ]
        )
        g.box(frame, col, -0.31, 2.879, 0.287, 0.204, 0.663)
        g.box(amber, col, -0.425, 2.863, 0.213, 0.178, 0.531)
        for k in (-1, 1):
            g.box(bronze, col + k * 0.089, -0.52, 2.863, 0.018, 0.023, 0.541)
            g.box(bronze, col, -0.428, 2.863 + k * 0.27, 0.273, 0.211, 0.047)


def lettering(signs, parent):
    for s, x, z, h, m in signs:
        y = -0.381 if h != 0.149 else -0.266
        S.text(s, x, y, z, h, m, parent=parent)
