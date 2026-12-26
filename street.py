"""Real-scale NYC DOT street corridor & Carnegie Hall set dressing. +Y follows Seventh Avenue south."""

import random, bpy
from math import ceil, sin, cos, pi, tau
from world import Batch, solid
import world as W
from vendor.bl import obj
from action import GROUND
import action

R = random.Random(1942)
U = R.uniform
choice = R.choice

# Real NYC DOT Seventh Avenue Midtown cross-section (metres)
ROAD_WIDTH = 18.288       # 60 ft curb-to-curb roadway
HALF_ROAD = ROAD_WIDTH / 2.0  # 9.144 m
CURB_HEIGHT = 0.152       # 6 in standard NYC granite/steel-faced curb reveal
CURB_WIDTH = 0.18         # 7 in granite curbstone top width
SIDEWALK_WIDTH = 6.096    # 20 ft NYC avenue sidewalk
FLAG_SIZE = 1.524         # 5 ft standard NYC concrete sidewalk flag
FLAG_GAP = 0.014          # Expansion joint reveal between flags
ROAD_CROWN_Z = 14.841     # Roadway crown elevation (matches vehicles.ROAD)
GUTTER_DROP = 0.063       # ~1.4% cross-slope drop to curb gutter (14.778 m -> 15.2 cm curb to 14.93 m)
GUTTER_Z = ROAD_CROWN_Z - GUTTER_DROP


def road_z(dx):
    """Parabolic roadway crown elevation at lateral offset dx from avenue centerline."""
    f = min(1.0, abs(dx) / HALF_ROAD)
    return ROAD_CROWN_Z - GUTTER_DROP * (f * f)


def ground_z(x, y):
    """Exact local surface elevation (m) at world (x, y) along 7th Ave corridor."""
    dx = x - mid(y)
    if abs(dx) <= HALF_ROAD:
        return road_z(dx)
    return GROUND


def text(s, x, y, z, height, m, angle=0, parent=None):
    data = bpy.data.curves.new("Type • " + s, "FONT")
    data.body = s
    data.size = height
    data.extrude = 0.002
    data.align_x = "CENTER"
    data.align_y = "CENTER"
    data.materials.append(W.M[m])
    o = obj(data)
    o.parent = parent
    o.location = (x, y, z)
    o.rotation_euler = (pi / 2, 0, angle)
    return o


def palette():
    global street, paver, curb_granite, joint_dark, tactile_yellow, signal, sign, brick, stone, plinth, led, warm, metal, green, yellow, red, navy, hydrant_silver
    street = solid("After rain", (0.036, 0.038, 0.045), mode="wet")
    paver = solid("Sidewalk", (0.31, 0.292, 0.265), 0.37, mode="walk")
    curb_granite = solid("Granite curb", (0.36, 0.345, 0.325), 0.42, mode="stone")
    joint_dark = solid("Tar seam", (0.015, 0.015, 0.017), 0.62)
    tactile_yellow = solid("ADA dome", (0.86, 0.62, 0.04), 0.48)
    signal = solid("Signal green", (0.015, 1, 0.36), emit=3)
    sign = solid("Street green", (0.006, 0.107, 0.041), 0.34)
    brick = solid("Roman brick", (0.37, 0.118, 0.053), mode="brick")
    stone = solid("Terra cotta", (0.56, 0.318, 0.183), mode="stone")
    plinth = solid("Carnegie granite", (0.28, 0.26, 0.24), 0.44, mode="stone")
    led = solid("Cool letters", (0.86, 0.95, 1), emit=2)
    warm = solid("Incandescent", (1, 0.691, 0.34), emit=3)
    metal = solid("Cart • steel", (0.42, 0.455, 0.51), 0.20, 0.88)
    green = solid("Dark patina", (0.031, 0.084, 0.063), 0.38, 0.46)
    yellow = solid("Canary vinyl", (0.97, 0.523, 0.003), 0.39)
    red = solid("Awning", (0.44, 0.018, 0.009), 0.58)
    navy = solid("Blue vinyl", (0.009, 0.065, 0.37), 0.42)
    hydrant_silver = solid("Hydrant silver", (0.62, 0.64, 0.67), 0.28, 0.82)


def mid(y):
    return 273 + 0.0029 * (y - 175)


CROSS = [
    41,
    123,
    211,
    297,
    376,
    455,
    535,
    614,
    693,
    772,
    852,
    932,
    1010,
    1090,
    1170,
    1250,
    1329,
    1415,
]


def _crowned_road_strip(g, X_a, y_a, X_b, y_b, strips=8):
    """Build a parabolic-crowned roadway segment between y_a and y_b."""
    xs = [-HALF_ROAD + ROAD_WIDTH * i / strips for i in range(strips + 1)]
    for i in range(strips):
        x0, x1 = xs[i], xs[i + 1]
        z0, z1 = road_z(x0), road_z(x1)
        g.face(
            street,
            (X_a + x0, y_a, z0),
            (X_a + x1, y_a, z1),
            (X_b + x1, y_b, z1),
            (X_b + x0, y_b, z0),
        )


def _storm_grate(g, x, y, side):
    """NYC DOT cast-iron curb catch basin & slotted drainage grate."""
    gx = x + side * (HALF_ROAD - 0.36)
    gz = GUTTER_Z + 0.004
    g.box(W.black, gx, y, gz - 0.004, 0.66, 1.06, 0.012)
    g.box(W.steel, gx, y, gz, 0.62, 1.02, 0.010)
    for k in range(-4, 5):
        g.box(W.black, gx, y + k * 0.105, gz + 0.004, 0.50, 0.042, 0.012)
    # Curb inlet hood
    g.box(W.steel, x + side * (HALF_ROAD + 0.02), y, GUTTER_Z + 0.08, 0.08, 1.06, 0.14)


def _fire_hydrant(g, x, y):
    """Standard NYC cast-iron fire hydrant (~0.82 m tall)."""
    z = GROUND
    g.rod(W.black, (x, y, z), (x, y, z + 0.12), 0.135, 10, 0.115)
    g.rod(W.black, (x, y, z + 0.12), (x, y, z + 0.62), 0.105, 10, 0.098)
    g.rod(hydrant_silver, (x, y, z + 0.62), (x, y, z + 0.74), 0.118, 10, 0.095)
    g.rod(hydrant_silver, (x, y, z + 0.74), (x, y, z + 0.81), 0.068, 8, 0.032)
    # Main pumper nozzle & side cap
    g.rod(W.black, (x - 0.14, y, z + 0.44), (x + 0.14, y, z + 0.44), 0.056, 8)
    g.rod(hydrant_silver, (x, y - 0.13, z + 0.44), (x, y + 0.13, z + 0.44), 0.048, 8)


def _litter_basket(g, x, y, z=GROUND):
    """NYC DSNY slatted dark-green galvanized corner litter basket (0.56 m rim, 0.86 m tall)."""
    # Tapered dark liner core + base ring + flared top rim + 10 vertical steel ribs
    g.rod(W.black, (x, y, z + 0.04), (x, y, z + 0.80), 0.20, 12, 0.245)
    g.rod(green, (x, y, z), (x, y, z + 0.055), 0.225, 14, 0.225)
    g.rod(green, (x, y, z + 0.81), (x, y, z + 0.865), 0.275, 14, 0.285)
    g.rod(green, (x, y, z + 0.42), (x, y, z + 0.455), 0.252, 14, 0.254)
    for j in range(10):
        a = tau * j / 10
        g.rod(
            green,
            (x + 0.218 * cos(a), y + 0.218 * sin(a), z + 0.04),
            (x + 0.272 * cos(a), y + 0.272 * sin(a), z + 0.83),
            0.011,
            4,
        )


def _muni_meter(g, x, y, z=GROUND):
    """NYC DOT ParkNYC / Muni-Meter pay-and-display kiosk (0.34 x 0.28 x 1.62 m)."""
    g.box(curb_granite, x, y, z + 0.05, 0.42, 0.36, 0.10)
    g.box(green, x, y, z + 0.82, 0.34, 0.28, 1.44)
    # Slanted solar cap + dark faceplate bezel + keypad/receipt slot
    g.box(W.black, x, y, z + 1.56, 0.36, 0.30, 0.08)
    g.box(W.steel, x, y - 0.145, z + 1.16, 0.24, 0.018, 0.34)
    g.box(W.black, x, y - 0.156, z + 1.24, 0.17, 0.012, 0.11)
    g.box(W.paint, x, y - 0.154, z + 1.40, 0.22, 0.012, 0.07)


def _subway_railing(g, x, y0, y1):
    """Classic NYC green cast-iron subway entrance railing along sidewalk edge."""
    z = GROUND
    length = y1 - y0
    ym = 0.5 * (y0 + y1)
    # Concrete curb knee-wall
    g.box(curb_granite, x, ym, z + 0.11, 0.20, length, 0.22)
    # Top & mid rails
    g.rod(green, (x, y0, z + 1.04), (x, y1, z + 1.04), 0.032, 8)
    g.rod(green, (x, y0, z + 0.90), (x, y1, z + 0.90), 0.022, 8)
    g.rod(green, (x, y0, z + 0.28), (x, y1, z + 0.28), 0.022, 8)
    # Corner newel posts + balusters
    n_posts = max(2, int(length / 1.4))
    for i in range(n_posts + 1):
        py = y0 + length * i / n_posts
        r = 0.042 if i in (0, n_posts) else 0.024
        g.rod(green, (x, py, z + 0.20), (x, py, z + 1.08), r, 8)
    # Subtle green globe lantern at street-side entrance post
    g.rod(green, (x, y0, z + 1.08), (x, y0, z + 2.35), 0.038, 8, 0.028)
    g.rod(signal, (x, y0, z + 2.35), (x, y0, z + 2.62), 0.145, 10, 0.145)


def paving():
    g = Batch()
    for a, b in zip(CROSS, CROSS[1:]):
        Xa, Xb = mid(a), mid(b)
        X = Xa
        # Crowned asphalt roadway (real 18.29 m curb-to-curb width)
        _crowned_road_strip(g, Xa, a, Xb, b, strips=8)
        # Longitudinal asphalt tar/paving seams between travel lanes
        for seam_x in (-6.0, -3.05, 0.0, 3.05, 6.0):
            sz = road_z(seam_x) + 0.002
            g.box(joint_dark, X + seam_x, (a + b) / 2, sz, 0.035, b - a, 0.003)

        # Sidewalk flags (1.524 m x 1.524 m NYC standard) + 15.2 cm granite/steel-faced curbs
        for k in (-1, 1):
            margin = 14 if a == 211 else 9
            y_start = a + margin
            y_end = b - (13 if b == 211 else 8)
            block_len = y_end - y_start
            if block_len <= 0:
                continue
            # Dark expansion-joint sub-base beneath sidewalk flags
            g.box(
                joint_dark,
                X + k * (HALF_ROAD + SIDEWALK_WIDTH / 2),
                (y_start + y_end) / 2,
                GROUND - 0.115,
                SIDEWALK_WIDTH,
                block_len,
                0.21,
            )
            # Granite curbstone with 15.2 cm reveal above gutter + steel curb-edge strip
            curb_cx = X + k * (HALF_ROAD + CURB_WIDTH / 2)
            g.box(
                curb_granite,
                curb_cx,
                (y_start + y_end) / 2,
                (GUTTER_Z + GROUND) / 2,
                CURB_WIDTH,
                block_len,
                CURB_HEIGHT,
            )
            # Steel curb-facing lip on roadway edge
            g.box(
                W.steel,
                X + k * (HALF_ROAD + 0.012),
                (y_start + y_end) / 2,
                GROUND - 0.025,
                0.024,
                block_len,
                0.05,
            )
            # Concrete flags along block (3 rows across sidewalk width)
            y = y_start
            while y + 0.4 < y_end:
                flen = min(FLAG_SIZE, y_end - y)
                cy = y + flen / 2
                for col in range(4):
                    fx = (
                        X
                        + k * (HALF_ROAD + CURB_WIDTH + (col + 0.5) * (SIDEWALK_WIDTH - CURB_WIDTH) / 4)
                    )
                    fw = (SIDEWALK_WIDTH - CURB_WIDTH) / 4 - FLAG_GAP
                    g.box(paver, fx, cy, GROUND - 0.015, fw, flen - FLAG_GAP, 0.03)
                y += FLAG_SIZE

            # ADA pedestrian tactile warning pads at both block ends
            for ramp_y in (y_start + 0.55, y_end - 0.55):
                rx = X + k * (HALF_ROAD + 0.72)
                g.box(tactile_yellow, rx, ramp_y, GROUND + 0.004, 0.62, 1.18, 0.008)

            # Storm catch basins near corners
            _storm_grate(g, X, y_start + 2.6, k)
            _storm_grate(g, X, y_end - 2.6, k)

            # Cast-iron NYC fire hydrant on east/west sidewalk near intersection (clear of eagle)
            if a in (123, 297, 376, 455) and k == -1:
                _fire_hydrant(g, X + k * (HALF_ROAD + 0.75), y_start + 4.8)
            # NYC DSNY corner litter baskets (set back 0.82 m from curb, outside flight corridor)
            if block_len > 26:
                bx = X + k * (HALF_ROAD + 0.82)
                if not (k == -1 and 220 <= y_start + 2.2 <= 258):
                    _litter_basket(g, bx, y_start + 2.2)
                if not (k == -1 and 220 <= y_end - 2.2 <= 258):
                    _litter_basket(g, bx, y_end - 2.2)
            # NYC DOT ParkNYC Muni-Meter kiosks mid-block along curb
            if block_len > 36 and not (k == -1 and a == 211):
                _muni_meter(g, X + k * (HALF_ROAD + 0.72), (y_start + y_end) / 2)

        # Real NYC DOT 4 southbound travel lanes (3.05 m inner, 3.35 m outer)
        # Dashed lane dividers at -3.05, 0.0, +3.05 (10 ft dash, 30 ft cycle -> 3.05 m / 9.14 m)
        for j in (-3.05, 0.0, 3.05):
            lz = road_z(j) + 0.004
            y = a + 16.0
            while y < b - 14.0:
                g.box(W.paint, X + j, y, lz, 0.102, 3.05, 0.005)
                y += 9.14
        # Curbside parking/shoulder dashed line at +/- 6.10 m
        for j in (-6.10, 6.10):
            lz = road_z(j) + 0.004
            y = a + 18.0
            while y < b - 16.0:
                g.box(W.paint, X + j, y, lz, 0.102, 2.4, 0.004)
                y += 10.0

        # ConEd cast-iron utility manholes with recessed iron ring collars
        for y in range(a + 19, b - 11, 23):
            mx = X + 2.85
            mz = road_z(2.85)
            g.rod(joint_dark, (mx, y, mz - 0.002), (mx, y, mz + 0.005), 0.44, 18)
            g.rod(W.black, (mx, y, mz + 0.001), (mx, y, mz + 0.007), 0.375, 18)
            g.rod(W.steel, (mx, y, mz + 0.005), (mx, y, mz + 0.009), 0.324, 18)

        # Continental NYC crosswalks (0.61 m bars @ 1.22 m pitch, 3.05 m long) + 0.46 m stop bars
        for s in (-1, 1):
            rd = a if s == 1 else b
            cy = rd + s * {41: 10.6, 211: 11.2}.get(rd, 6.6)
            for idx in range(-7, 8):
                cx_off = idx * 1.18
                cz = road_z(cx_off) + 0.005
                g.box(W.paint, X + cx_off, cy, cz, 0.61, 3.05, 0.006)
            # Stop bar upstream of crosswalk
            stop_y = cy + 3.05 * s
            for seg in range(-4, 5):
                sx = seg * 1.85
                g.box(W.paint, X + sx, stop_y, road_z(sx) + 0.005, 1.85, 0.46, 0.006)

    # Curbs and flags on the two wide cross streets, stopping at the avenue roadway.
    for y0, y1, x0, x1 in (
        (22.0, 30.2, -60, 263), (22.0, 30.2, 283, 436), (49.9, 55.0, -60, 257.2), (49.9, 55.0, 288.2, 436),
        # The avenue's own flags begin at 50 m and end at 198 m.
        (198.02, 202.0, 60, 263.5), (198.02, 202.0, 282.6, 440), (220.1, 225.0, 60, 263.6), (220.1, 225.0, 282.7, 440),
    ):
        north = y1 in (30.2, 202.0)
        edge = y1 if north else y0
        g.box(joint_dark, (x0 + x1) / 2, (y0 + y1) / 2, GROUND - 0.115, x1 - x0, y1 - y0, 0.21)
        g.box(curb_granite, (x0 + x1) / 2, edge, (GUTTER_Z + GROUND) / 2, x1 - x0, CURB_WIDTH, CURB_HEIGHT)
        rows = max(2, round((y1 - y0) / FLAG_SIZE))
        deep, count = (y1 - y0) / rows, int((x1 - x0) / FLAG_SIZE)
        wide = (x1 - x0) / count
        for i in range(count):
            for j in range(rows):
                g.box(paver, x0 + (i + 0.5) * wide, y0 + (j + 0.5) * deep, GROUND - 0.015,
                      wide - FLAG_GAP, deep - FLAG_GAP, 0.03)

    # Central Park South and West 57th Street carry traffic both ways.
    centerline = solid("Yellow centerline", (0.56, 0.33, 0.035), mode="roadpaint")
    for y, x0, x1 in ((41, -60, 259), (41, 287, 436), (211, -40, 257), (211, 289, 440)):
        for off in (-0.13, 0.13):
            g.box(centerline, (x0 + x1) / 2, y - 0.9 * (y == 41) + off, ROAD_CROWN_Z + 0.006, x1 - x0, 0.105, 0.006)

    # Cross streets & NYC DOT Type M-2 traffic signal assemblies
    for i, y in enumerate(CROSS):
        X = mid(y)
        # Curb to curb, from the city's survey.
        cross_y, cross_w = {41: (40.05, 19.7), 211: (211.05, 18.1)}.get(y, (y, 10.6))
        g.box(street, X, cross_y, ROAD_CROWN_Z - 0.028, 355, cross_w, 0.055)
        for s in [-1, 1]:
            cy = y + (15.1 if y == 211 else 9.5)
            x = X + s * 10.54
            # Fluted cast-iron octagonal base + tapered NYC DOT M-2 mast pole
            g.rod(green, (x, cy, GROUND), (x, cy, GROUND + 0.72), 0.165, 8, 0.125)
            g.rod(green, (x, cy, GROUND + 0.72), (x, cy, 21.32), 0.106, 10, 0.065)
            # Mast arm + diagonal gusset strut
            g.rod(green, (x, cy, 21.24), (x - s * 5.2, cy, 21.24), 0.072, 8)
            g.rod(green, (x, cy, 20.41), (x - s * 2.0, cy, 21.24), 0.043, 6)
            # Main 3-aspect traffic signal head + visors
            g.box(yellow, x - s * 5, cy, 20.59, 0.44, 0.38, 1.24)
            for j in range(3):
                lz = 20.21 + j * 0.376
                g.rod(
                    signal if j == 0 else W.black,
                    (x - s * 5, cy - 0.19, lz),
                    (x - s * 5, cy - 0.25, lz),
                    0.145,
                    12,
                )
                # Hood visor above each lens
                g.box(yellow, x - s * 5, cy - 0.26, lz + 0.135, 0.30, 0.16, 0.028)
            # NYC DOT D3-1 extruded street-name blades (9" = 0.23 m tall, slim 24 mm profile)
            g.rod(metal, (x, cy, 18.30), (x, cy, 18.92), 0.102, 10)
            # Cross-street blade (W 59 St .. W 55 St), offset cleanly off the mast pole
            g.box(metal, x, cy - 0.115, 18.44, 1.24, 0.030, 0.255)
            g.box(sign, x, cy - 0.118, 18.44, 1.20, 0.026, 0.230)
            text("W " + str(59 - i) + " St", x, cy - 0.136, 18.44, 0.170, led)
            # Avenue blade (7 Av) mounted above with clear vertical separation (no overlap)
            g.box(metal, x - s * 0.115, cy, 18.78, 0.030, 0.96, 0.255)
            g.box(sign, x - s * 0.118, cy, 18.78, 0.026, 0.92, 0.230)
            text("7 Av", x - s * 0.136, cy, 18.78, 0.170, led, -s * pi / 2)
            # Pedestrian Walk/Don't Walk countdown housing
            g.box(yellow, x, cy, 17.42, 0.45, 0.43, 0.58)
            g.box(W.black, x, cy - 0.22, 17.42, 0.39, 0.06, 0.48)
            for j in range(4):
                g.box(
                    W.tail, x - 0.092 + 0.056 * j, cy - 0.26, 17.44, 0.028, 0.02, 0.205
                )
            # ADA pedestrian push-button housing + instructional placard at 1.07 m above sidewalk
            g.box(yellow, x, cy - 0.13, GROUND + 1.07, 0.13, 0.09, 0.21)
            g.rod(W.steel, (x, cy - 0.175, GROUND + 1.03), (x, cy - 0.195, GROUND + 1.03), 0.026, 10)
            g.box(W.paint, x, cy - 0.178, GROUND + 1.13, 0.10, 0.012, 0.085)

    # 57th St - 7th Ave subway station entrance railing on west sidewalk south of W 57th
    _subway_railing(g, mid(230) - HALF_ROAD - 4.4, 232.0, 239.0)

    # Row of NYC Type B cast-iron streetlamps
    for s in [-1, 1]:
        for y in range(62, 1321, 28):
            if min(abs(y - v) for v in CROSS) < 14 or 223 < y < 255:
                continue
            x = mid(y) + s * 10.13
            g.rod(green, (x, y, GROUND), (x, y, GROUND + 0.87), 0.181, 8, 0.118)
            g.rod(green, (x, y, GROUND + 0.85), (x, y, 22.17), 0.096, 10, 0.058)
            g.rod(green, (x, y, 22.17), (x - s * 2.6, y, 22.84), 0.060, 8)
            g.box(green, x - s * 2.6, y, 22.81, 0.94, 0.46, 0.17)
            g.box(warm, x - s * 2.6, y, 22.7, 0.76, 0.35, 0.08)

    g.done("Wet street • crosswalks and signal heads")


def repairs():
    """Utility cuts, plates and sealed cracks. No Manhattan avenue is one clean surface."""
    import random

    r = random.Random(811)
    g = Batch()
    fresh = W.solid("Fresh patch", (0.019, 0.021, 0.025), mode="wet")
    worn = W.solid("Worn patch", (0.056, 0.058, 0.060), mode="wet")
    seal = W.solid("Crack sealant", (0.008, 0.008, 0.009), 0.32)
    plate = W.solid("Road plate", (0.085, 0.070, 0.058), 0.42, 0.6)

    def strip(m, x0, x1, y0, y1, lift):
        n = max(1, ceil((x1 - x0) / 0.8))
        for i in range(n):
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            g.face(m, *((mid(y) + x, y, road_z(x) + lift) for x, y in ((a, y0), (b, y0), (b, y1), (a, y1))))

    for _ in range(95):
        y, x = r.uniform(64, 900), r.uniform(-6.6, 5.4)
        long = r.random() < 0.55
        dx, dy = (r.uniform(0.7, 1.5), r.uniform(4, 19)) if long else (r.uniform(1.2, 3.1), r.uniform(1.2, 3.6))
        x1 = min(7.0, x + dx)
        strip(fresh if r.random() < 0.6 else worn, x, x1, y, y + dy, 0.004)
        for s in ((x - 0.03, x + 0.03, y, y + dy), (x1 - 0.03, x1 + 0.03, y, y + dy),
                  (x, x1, y - 0.03, y + 0.03), (x, x1, y + dy - 0.03, y + dy + 0.03)):
            strip(seal, *s, 0.0055)
    for _ in range(150):
        x, y = r.uniform(-6.8, 6.8), r.uniform(60, 700)
        across = r.random() < 0.4
        for _ in range(r.randint(4, 12)):
            u = max(-7, min(7, x + (r.uniform(0.4, 0.9) if across else r.uniform(-0.16, 0.16))))
            v = y + (r.uniform(-0.2, 0.2) if across else r.uniform(0.5, 1.2))
            nx, ny = (0.0, 0.022) if across else (0.022, 0.0)
            g.face(seal, *((mid(q) + p, q, road_z(p) + 0.006) for p, q in (
                (x - nx, y - ny), (u - nx, v - ny), (u + nx, v + ny), (x + nx, y + ny))))
            x, y = u, v
    for y, x in ((150.0, -3.2), (339.0, 1.4), (471.0, -5.0)):
        strip(plate, x, x + 2.4, y, y + 3.0, 0.026)
    g.done("Seventh Avenue • pavement repairs")


def carnegie():
    import hall

    g = Batch()
    # Height, thickness and projection of the belt courses and upper cornice.
    courses = [
        (4.9, 0.55, -0.14),
        (7.2, 0.22, -0.13),
        (8.0, 0.37, -0.16),
        (15.6, 0.39, -0.15),
        (21.0, 0.49, -0.17),
        (25.9, 0.34, -0.15),
        (32.0, 0.66, -0.22),
        (38.0, 1.30, -0.34),
    ]
    # SE corner. The Renaissance arches turn the corner onto Seventh Avenue.
    for angle, width, base in [
        (0, 45.6, (213.2, 225.18, GROUND)),
        (pi / 2, 61.0, (259.28, 225.27, GROUND)),
    ]:
        signs = []
        n = round(width / 5.1)
        d = width / n
        g.box(brick, width / 2, 0.27, 20, width, 0.72, 40)
        # Stepped granite sidewalk water-table plinth along ground line
        g.box(plinth, width / 2, -0.06, 0.36, width, 0.56, 0.72)
        g.box(stone, width / 2, -0.14, 0.76, width, 0.52, 0.12)
        # Horizontal terracotta belt courses & upper cornice
        for z, h, proj in courses:
            g.box(stone, width / 2, proj, z, width, 0.54, h)
        # Dentil blocks beneath the main ground-story belt course (z = 4.55)
        for dx in range(int(width / 0.55)):
            g.box(stone, (dx + 0.5) * 0.55, -0.28, 4.52, 0.24, 0.22, 0.22)

        for j in range(n):
            x = (j + 0.5) * d
            for z, h, r in [
                (0, 2.82, 1.53),
                (8.2, 4.84, 1.64),
                (16.1, 2.56, 1.42),
                (21.5, 2.6, 1.28),
                (26.3, 3.28, 1.56),
                (32.5, 2.7, 1.36),
            ]:
                # The brick face is at -0.09. Keep the glass just in front of it, behind
                # the stone reveal, or the wall hides the window.
                glass_y = -0.13
                g.box(W.glass, x, glass_y, z + h / 2, r * 2, 0.09, h)
                # Deep terracotta sill below upper-story windows
                if z > 0:
                    g.box(stone, x, -0.21, z - 0.06, r * 2 + 0.38, 0.38, 0.16)
                for k in range(18):
                    a = k * pi / 18
                    b = (k + 1) * pi / 18

                    def ap(t, R, y):
                        return (x + R * cos(t), y, z + h + R * sin(t))

                    g.face(
                        W.glass,
                        ap(a, r, glass_y - 0.03),
                        ap(b, r, glass_y - 0.03),
                        (x, glass_y - 0.03, z + h),
                        (x, glass_y - 0.03, z + h),
                    )
                    g.face(
                        stone,
                        ap(a, r, -0.205),
                        ap(b, r, -0.205),
                        ap(b, r + 0.31, -0.205),
                        ap(a, r + 0.31, -0.205),
                    )
                    if k % 3 == 0:
                        g.rod(W.steel, (x, -0.194, z + h), ap(a, r, -0.194), 0.028, 4)
                for k in [-1, 1]:
                    g.box(
                        stone,
                        x + k * (r + 0.166),
                        -0.188,
                        z + h / 2,
                        0.32,
                        0.36,
                        h + 0.03,
                    )
                    g.box(stone, x + k * (r + 0.166), -0.212, z + h, 0.49, 0.49, 0.26)
                    g.box(W.steel, x + k * r * 0.45, -0.186, z + h / 2, 0.049, 0.07, h)
                for k in range(1, 4):
                    g.box(W.steel, x, -0.183, z + h * k / 4, r * 2, 0.044, 0.048)
                if z == 0:
                    hall.hardware(g, x, j, r, h, signs)
            for z in [5.43, 6.12, 6.81]:
                g.box(stone, x, -0.165, z, d - 0.085, 0.15, 0.055)
            # Banner poles + subdivided wind-swayed vertical fabric banners with cloth folds
            if j % 3 == 0:
                bx = x + 1.97
                g.rod(W.steel, (bx, -0.05, 8.05), (bx, -1.12, 8.05), 0.024, 6)
                g.rod(W.steel, (bx, -0.05, 3.95), (bx, -1.12, 3.95), 0.024, 6)
                # End finials on mounting poles
                g.rod(W.steel, (bx, -1.12, 8.05), (bx, -1.19, 8.05), 0.036, 8, 0.014)
                g.rod(W.steel, (bx, -1.12, 3.95), (bx, -1.19, 3.95), 0.036, 8, 0.014)
                nu, nv = 8, 16
                phase = 0.7 * j
                def bpt(iu, iv, side_off):
                    u = iu / nu
                    v = iv / nv
                    by = -0.10 - 0.96 * u
                    bz = 4.00 + 4.00 * v
                    # Pin at top/bottom poles; subtle canyon breeze billow + vertical drapery pleats
                    env = sin(pi * v)
                    billow = 0.085 * env * (0.35 + 0.65 * sin(pi * u)) * sin(1.3 + phase)
                    pleat = 0.018 * env * sin(3.0 * pi * u + phase + 0.6 * v)
                    return (bx + side_off + billow + pleat, by, bz)
                for iu in range(nu):
                    for iv in range(nv):
                        g.face(
                            red,
                            bpt(iu, iv, 0.008),
                            bpt(iu + 1, iv, 0.008),
                            bpt(iu + 1, iv + 1, 0.008),
                            bpt(iu, iv + 1, 0.008),
                        )
                        g.face(
                            red,
                            bpt(iu + 1, iv, -0.008),
                            bpt(iu, iv, -0.008),
                            bpt(iu, iv + 1, -0.008),
                            bpt(iu + 1, iv + 1, -0.008),
                        )
        if not angle:
            # Marquee fascia + coffered underside soffit lighting
            g.box(W.black, width / 2, -1.36, 4.15, 20, 2.7, 0.84)
            g.box(stone, width / 2, -1.36, 4.60, 20.2, 2.82, 0.12)
            for lx in range(-9, 10, 2):
                g.box(warm, width / 2 + lx, -1.36, 3.71, 0.34, 0.34, 0.03)
            text("C A R N E G I E   H A L L", 236, 222.44, GROUND + 4.13, 0.97, warm)
        ob = g.done("Carnegie Hall • Roman brick and arches")
        ob.location = base
        ob.rotation_euler.z = angle
        hall.lettering(signs, ob)

    # The two walls stop short of each other. A pier of alternating quoins closes
    # the corner and carries each belt course around it.
    def corner(mat, z, h, out, back=0.50):
        x0, x1 = 258.80 - back, 259.28 + out
        y0, y1 = 225.18 - out, 225.27 + back
        g.box(mat, (x0 + x1) / 2, (y0 + y1) / 2, GROUND + z, x1 - x0, y1 - y0, h)

    corner(stone, 20.02, 40.04, 0.205, 0.34)
    blocks = 56
    for k in range(blocks):
        corner(stone, (k + 0.5) * 40 / blocks, 40 / blocks - 0.035, 0.235, 0.50 if k % 2 else 0.38)
    corner(plinth, 0.36, 0.72, 0.36)
    # Slightly taller than the wall's sill. Faces at the same height render black.
    corner(stone, 0.77, 0.15, 0.42, 0.53)
    for z, h, proj in courses:
        corner(stone, z, h + 0.02, 0.29 - proj)
    g.done("Carnegie Hall • corner quoins")


def cart():
    g = Batch()
    X, Y = 261.12, 241.27
    # Brushed stainless body + rolled counter lip
    g.box(metal, 0, 0, 0.74, 1.22, 2.38, 0.98)
    g.box(metal, 0, 0, 1.23, 1.42, 2.50, 0.095)
    # Recessed steam-table pan lid (with chrome lift handle) & framed glass sneeze guard
    g.box(W.steel, -0.14, 0.12, 1.30, 0.68, 1.18, 0.05)
    g.box(metal, -0.14, 0.12, 1.332, 0.62, 1.10, 0.018)
    g.box(W.steel, -0.14, 0.12, 1.344, 0.62, 0.028, 0.014)
    g.rod(metal, (-0.14, -0.18, 1.365), (-0.14, -0.04, 1.365), 0.008, 8)
    g.rod(metal, (-0.14, 0.28, 1.365), (-0.14, 0.42, 1.365), 0.008, 8)
    g.box(W.glass, -0.56, 0.05, 1.44, 0.022, 1.36, 0.34)
    g.box(W.glass, -0.32, 0.05, 1.61, 0.50, 1.36, 0.022)
    # Brushed stainless sneeze-guard lip & corner posts
    g.box(metal, -0.56, 0.05, 1.612, 0.036, 1.38, 0.026)
    g.box(metal, -0.08, 0.05, 1.612, 0.028, 1.38, 0.024)
    for sy in (-0.63, 0.73):
        g.rod(metal, (-0.56, sy, 1.27), (-0.56, sy, 1.615), 0.013, 8)
        g.rod(metal, (-0.56, sy, 1.612), (-0.08, sy, 1.612), 0.012, 8)
    g.rod(metal, (0.64, -1.24, 1.02), (0.64, -1.36, 1.02), 0.018, 8)
    g.rod(metal, (-0.64, -1.24, 1.02), (-0.64, -1.36, 1.02), 0.018, 8)
    g.rod(metal, (-0.64, -1.36, 1.02), (0.64, -1.36, 1.02), 0.020, 8)
    for s in [-1, 1]:
        for d in [-0.79, 0.79]:
            g.rod(W.black, (s * 0.59, d, 0.226), (s * 0.69, d, 0.226), 0.229, 24)
            g.rod(metal, (s * 0.691, d, 0.226), (s * 0.702, d, 0.226), 0.145, 20)
        g.box(yellow, 0, s * 1.196, 0.811, 1.14, 0.033, 0.69)
        for k in range(4):
            g.box(W.red, 0, s * 1.219, 0.53 + k * 0.197, 1.05, 0.014, 0.026)
        for k in range(15):
            g.box(metal, s * 0.629, -1.07 + k * 0.15, 0.74, 0.07, 0.042, 0.86)
    for i in range(6):
        g.rod(
            W.red if i % 2 else yellow,
            (0.42, -0.8 + 0.125 * i, 1.28),
            (0.42, -0.8 + 0.125 * i, 1.49),
            0.05,
            12,
        )
        g.rod(
            W.paint,
            (0.42, -0.8 + 0.125 * i, 1.49),
            (0.42, -0.8 + 0.125 * i, 1.556),
            0.04,
            10,
            0.008,
        )
    # Umbrella pole, sliding runner collar, radial stretchers & 16 underside canopy ribs
    g.rod(metal, (0, 0, 1.18), (0, 0, 2.96), 0.029, 12)
    g.rod(W.steel, (0, 0, 2.46), (0, 0, 2.58), 0.046, 12)
    g.rod(W.steel, (0, 0, 2.92), (0, 0, 2.99), 0.048, 12)
    for j in range(16):
        a = tau * j / 16
        b = tau * (j + 1) / 16
        g.rod(
            W.steel,
            (0.03 * cos(a), 0.03 * sin(a), 2.94),
            (1.38 * cos(a), 1.38 * sin(a), 2.47),
            0.008,
            6,
        )
        if j % 2 == 0:
            g.rod(
                W.steel,
                (0.04 * cos(a), 0.04 * sin(a), 2.51),
                (0.76 * cos(a), 0.76 * sin(a), 2.75),
                0.009,
                6,
            )
        for i in range(5):

            def shade(f, ang):
                return (1.42 * f * cos(ang), 1.42 * f * sin(ang), 2.98 - 0.48 * f**1.5)

            g.face(
                yellow if j % 2 else navy,
                shade(i / 5, a),
                shade((i + 1) / 5, a),
                shade((i + 1) / 5, b),
                shade(i / 5, b),
            )
        g.face(
            yellow if j % 2 else navy,
            shade(1, a),
            shade(1, b),
            (1.42 * cos(b), 1.42 * sin(b), 2.33),
            (1.42 * cos(a), 1.42 * sin(a), 2.33),
        )
    # Weathered brushed-stainless sign bezel & mounting struts around HOT DOGS marquee
    g.box(metal, 0, -1.125, 1.87, 1.71, 0.105, 0.54)
    g.box(red, 0, -1.138, 1.87, 1.61, 0.082, 0.455)
    g.box(metal, 0, -1.128, 1.565, 1.36, 0.095, 0.20)
    g.box(W.black, 0, -1.138, 1.565, 1.28, 0.078, 0.145)
    for sx in (-0.58, 0.58):
        g.rod(metal, (sx, -1.10, 1.28), (sx, -1.10, 1.62), 0.016, 6)
    # Pneumatic spoked cart wheels + steel axle under main skirt (visible beside customer in 461/481)
    g.rod(W.steel, (-0.72, -0.46, 0.24), (0.72, -0.46, 0.24), 0.022, 8)
    for wx in (-0.67, 0.67):
        g.rod(W.black, (wx - 0.042, -0.46, 0.24), (wx + 0.042, -0.46, 0.24), 0.24, 18)
        g.rod(metal, (wx - 0.046, -0.46, 0.24), (wx + 0.046, -0.46, 0.24), 0.155, 16)
        g.rod(W.steel, (wx - 0.052, -0.46, 0.24), (wx + 0.052, -0.46, 0.24), 0.045, 10)
    # Rear propane cylinder + brass collar tucked inside vendor-side push frame
    g.rod(hydrant_silver, (-0.32, 1.32, 0.34), (-0.32, 1.32, 0.78), 0.145, 14)
    g.rod(metal, (-0.32, 1.32, 0.78), (-0.32, 1.32, 0.87), 0.095, 12)
    # Vendor counter clutter: napkin dispenser, foil-wrapped bun stack & front condiment/napkin caddy
    g.box(metal, 0.34, 0.52, 1.36, 0.14, 0.19, 0.16)
    g.box(W.paint, 0.34, 0.52, 1.36, 0.11, 0.196, 0.11)
    g.box(hydrant_silver, -0.18, 0.48, 1.34, 0.28, 0.32, 0.09)
    g.box(W.black, 0.42, -0.45, 1.285, 0.16, 0.78, 0.03)
    # Compact stainless condiment & napkin caddy near front-left serving edge (readable in 461/481/484)
    g.box(metal, 0.18, -0.82, 1.315, 0.24, 0.20, 0.07)
    g.box(W.paint, 0.13, -0.82, 1.365, 0.11, 0.14, 0.09)
    g.rod(yellow, (0.24, -0.86, 1.31), (0.24, -0.86, 1.46), 0.026, 10)
    g.rod(yellow, (0.24, -0.86, 1.46), (0.24, -0.86, 1.505), 0.018, 8, 0.004)
    g.rod(W.red, (0.24, -0.78, 1.31), (0.24, -0.78, 1.46), 0.026, 10)
    g.rod(W.red, (0.24, -0.78, 1.46), (0.24, -0.78, 1.505), 0.018, 8, 0.004)
    o = g.done("Lunch cart • stainless and vinyl")
    o.location = (X, Y, GROUND)
    text("HOT DOGS", 0, -1.181, 1.88, 0.249, led, parent=o)
    text("PRETZELS   •   SODA", 0, -1.183, 1.57, 0.097, led, parent=o)


def avenue_facades():
    """Frame 7th Ave corridor buildings with corner pilasters, storefront cornices & parapet coping.

    Never places arbitrary mid-wall piers or stringcourses that would clash with world.py's
    per-material procedural window pitch.
    """
    import blocks

    g = Batch()
    trims = [
        W.solid("Avenue limestone", (0.34, 0.30, 0.26), 0.78),
        W.solid("Avenue granite", (0.19, 0.185, 0.18), 0.66),
        W.solid("Avenue sandstone", (0.30, 0.23, 0.17), 0.80),
        W.solid("Avenue precast", (0.26, 0.26, 0.255), 0.74),
    ]
    specs = blocks.avenue_relief_specs()
    # Footprint rings are often split mid-facade. An endpoint shared by two
    # nearly parallel avenue segments is a joint, not a building corner.
    joints = {}
    for bid, (u, v), (x, y), (nx, ny), length, top, is_hero in specs:
        for pt in ((round(u, 2), round(v, 2)), (round(x, 2), round(y, 2))):
            joints.setdefault((bid, pt), []).append((nx, ny))

    def is_midwall_joint(bid, cx, cy):
        hits = joints.get((bid, (round(cx, 2), round(cy, 2))), [])
        if len(hits) < 2:
            return False
        (ax, ay), (bx, by) = hits[0], hits[1]
        return ax * bx + ay * by > 0.9

    for bid, (u, v), (x, y), (nx, ny), length, top, is_hero in specs:
        trim = trims[int(bid) % len(trims)]
        base_z = GROUND + 4.9
        tx, ty = (x - u) / length, (y - v) / length
        # Ground-floor storefront cornice band (aligned to z = GROUND + 4.9 m retail transition)
        # and parapet coping: shallow relief so the bands stay clean and subtle.
        # Walls near the flight path carry their own modeled trim above the storefronts.
        modeled = 0.5 * (v + y) < 700
        for z, depth, height in [(base_z, 0.44 if modeled else 0.18, 0.36), (top + 0.06, 0.20, 0.40)][
            : 1 if modeled else 2
        ]:
            ox, oy = nx * depth, ny * depth
            hz = height * 0.5
            p0 = (u, v, z - hz)
            p1 = (x, y, z - hz)
            p2 = (x + ox, y + oy, z - hz)
            p3 = (u + ox, v + oy, z - hz)
            q0 = (u, v, z + hz)
            q1 = (x, y, z + hz)
            q2 = (x + ox, y + oy, z + hz)
            q3 = (u + ox, v + oy, z + hz)
            g.face(trim, p3, p2, q2, q3)
            g.face(trim, q0, q1, q2, q3)
            g.face(trim, p0, p3, p2, p1)
        if modeled:
            continue
        # Shallow corner pilasters: ~0.17 m relief, ~0.48 m face width, palette-matched trim.
        # Skip collinear footprint joints so mid-wall columns do not slice the facade.
        relief, embed, face_w = 0.17, 0.06, 0.48
        z0, z1 = base_z, top - 0.15
        for cx, cy, inward in ((u, v, 1.0), (x, y, -1.0)):
            if is_midwall_joint(bid, cx, cy):
                continue
            # Keep the trim on the corner, extending along the wall rather than past it.
            hx = tx * inward
            hy = ty * inward
            a0 = (cx - nx * embed, cy - ny * embed)
            a1 = (cx + hx * face_w - nx * embed, cy + hy * face_w - ny * embed)
            b0 = (cx + nx * relief, cy + ny * relief)
            b1 = (cx + hx * face_w + nx * relief, cy + hy * face_w + ny * relief)
            g.face(trim, (b0[0], b0[1], z0), (b1[0], b1[1], z0), (b1[0], b1[1], z1), (b0[0], b0[1], z1))
            g.face(trim, (a0[0], a0[1], z1), (a1[0], a1[1], z1), (b1[0], b1[1], z1), (b0[0], b0[1], z1))
            g.face(trim, (a1[0], a1[1], z0), (a0[0], a0[1], z0), (b0[0], b0[1], z0), (b1[0], b1[1], z0))
            g.face(trim, (a0[0], a0[1], z0), (b0[0], b0[1], z0), (b0[0], b0[1], z1), (a0[0], a0[1], z1))
            g.face(trim, (b1[0], b1[1], z0), (a1[0], a1[1], z0), (a1[0], a1[1], z1), (b1[0], b1[1], z1))
    g.done("7th Ave • corridor cornice and parapet framing")


def stage(sc):
    palette()
    paving()
    repairs()
    carnegie()
    avenue_facades()
    cart()
    action.stage()
    import extras

    extras.illuminate()
    import vehicles

    vehicles.traffic()
    extras.crowd()
    extras.shops()
    extras.flyby()
    extras.square()
    import life

    life.stage()
