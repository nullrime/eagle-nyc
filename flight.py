"""Flight and acoustic cues. Local units are metres, seconds and degrees."""

import math
import numpy as np
from math import sin, cos, pi, radians

from timing import FPS, DURATION, PICKUP, physical

FRAMES = FPS * DURATION
GRAB = float(physical(PICKUP))
FOOD = np.array([263.108, 237.538, 16.409])
MASS = 4.5
WING_AREA = 0.72
AIR_DENSITY = 1.225
GRAVITY = 9.81
# Physical second, right, forward, altitude (metres). Continue down Seventh
# only for the extended cut. Both cuts have the same approach and escape.
KEYS = np.array(
    [
        [0, 256, -33, 81],
        [2, 265, 4, 70],
        [4, 271.5, 42, 59.5],
        [6, 274, 81.5, 48.4],
        [8, 274.7, 121.5, 38.35],
        [10, 273.7, 160.4, 29.3],
        [12, 270.8, 194.65, 22.69],
        [13, 267.95, 209.58, 20],
        [14, 265.11, 223.52, 17.98],
        [14.65, 263.90, 231.47, 16.98],
        [15.2, 263.50, 237.13, 16.65],
        [15.75, 263.93, 242.68, 17.05],
        [16.5, 265.72, 251.31, 18.42],
        [17.5, 269.09, 263.96, 21.21],
        [18.4, 271.41, 275.65, 23.9],
        [21, 274.5, 310, 30.2],
        [25, 274, 368, 34],
        [32, 271.5, 469, 38],
        [40, 273, 585, 39],
        [49, 277, 715, 29],
        [57, 271, 833, 24],
        [64.5, 275, 941, 31],
        [69.5, 283, 1008, 34],
        [72.4, 293, 1046, 30],
        [75, 292, 1081, 26],
        [79, 279, 1137, 23],
        [83.4, 267, 1199, 31],
        [88.4, 264, 1264, 46],
    ],
    float,
)
T = KEYS[:, 0]
X = KEYS[:, 1:]
# Natural cubic spline, continuous position, velocity and acceleration.
H = np.diff(T)
slope = np.diff(X, axis=0) / H[:, None]
A = np.diag(2 * (H[1:] + H[:-1])) + np.diag(H[1:-1], 1) + np.diag(H[1:-1], -1)
ACC = np.vstack(
    [np.zeros(3), np.linalg.solve(A, 6 * np.diff(slope, axis=0)), np.zeros(3)]
)


def dynamics(t):
    i = int(np.clip(np.searchsorted(T, t) - 1, 0, len(T) - 2))
    h = H[i]
    u = (t - T[i]) / h
    v = 1 - u
    a, b = ACC[i : i + 2]
    p = v * X[i] + u * X[i + 1] + h * h * ((v**3 - v) * a + (u**3 - u) * b) / 6
    speed = slope[i] + h * ((1 - 3 * v * v) * a + (3 * u * u - 1) * b) / 6
    return p, speed, v * a + u * b


def ease(t, a, b):
    v = max(0, min(1, (t - a) / (b - a)))
    return v * v * (3 - 2 * v)


def focus(t):
    return ease(t, 14.45, 15.1) * (1 - ease(t, 15.36, 15.93))


def path(t):
    p, v, a = dynamics(t)
    speed = math.hypot(*v[:2])
    yaw = math.degrees(math.atan2(v[0], v[1]))
    pitch = math.degrees(math.atan2(v[2], speed))
    # Coordinated roll against the lateral component of acceleration.
    lateral = (a[0] * v[1] - a[1] * v[0]) / speed
    bank = math.degrees(math.atan2(lateral, 9.81 + a[2]))
    # Stabilised head looks ahead in the dive, tracks the food, then lifts.
    pitch += (
        -25 * (1 - ease(t, 0, 1.52))
        + 6 * (1 - ease(t, 1.75, 4.1))
        + 6 * ease(t, 11, 13) * (1 - ease(t, 14, 15))
    )
    # Follow the man's glance first. The last part of the look goes
    # to the tray once the bird has come within a couple of metres.
    glance = ease(t, 14.22, 15.01) * (1 - ease(t, 15.08, 15.2))
    yaw += glance * (-16.5 - yaw)
    pitch += glance * (-5.5 - pitch)
    lock = ease(t, 15.038, 15.2) * (1 - ease(t, 15.285, 15.85))
    yaw = yaw * (1 - lock) - 43.9 * lock
    pitch = pitch * (1 - lock) - 22.8 * lock
    return np.array([*p, yaw, pitch, bank])


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-10)


# Zambrini, src/film.py, MIT. See vendor/LICENSE.
def rotq(fwd, up, roll):  # camera matrix columns: right, up, -forward
    z = -unit(fwd)
    x = unit(np.cross(up, z))
    y = np.cross(z, x)
    c, s = np.cos(roll)[..., None], np.sin(roll)[..., None]
    return np.stack([x * c + y * s, y * c - x * s, z], -1)


BEATS = [
    0.34,
    0.87,
    3.55,
    4.1,
    8.12,
    8.61,
    12.76,
    13.29,
    15.75,
    16.21,
    16.69,
    17.18,
    17.69,
    18.17,
    18.67,
    19.18,
    19.71,
    20.23,
    23.15,
    23.66,
    24.21,
    28.76,
    29.24,
    29.8,
    34.41,
    34.95,
    41.72,
    42.23,
    45.72,
    46.24,
    47.02,
    52.46,
    53.01,
    57.08,
    57.61,
    60.89,
    61.42,
    61.99,
    63.02,
    65,
    65.53,
    70,
    70.54,
    71.06,
    78.1,
    78.62,
    79.18,
    80.03,
    80.55,
    81.02,
    81.54,
    82.04,
    82.53,
    83.06,
    83.59,
    84.13,
    84.65,
    85.18,
    85.69,
    86.18,
    86.7,
    87.23,
    87.74,
    88.26,
]


def gust(pos, t):
    """Deterministic street-canyon crosswind with intersection wake shear."""
    x, y, z = float(pos[0]), float(pos[1]), float(pos[2])
    alt = 0.55 + 0.45 * max(0.0, min(1.0, (z - 16.0) / 65.0))
    canyon = np.array(
        [
            1.15 * sin(0.37 * t + 0.21 * y * 0.01) + 0.45 * cos(0.11 * t),
            0.42 * cos(0.29 * t + 0.08 * x * 0.01),
            0.18 * sin(0.53 * t + 0.15 * y * 0.01),
        ]
    )
    wake = 0.0
    for cy, width in ((0.0, 26.0), (211.0, 22.0)):
        wake += math.exp(-(((y - cy) / width) ** 2))
    venturi = 1.0 + 1.35 * (
        math.exp(-((y / 28.0) ** 2)) + math.exp(-(((y - 211.0) / 24.0) ** 2))
    )
    shear = np.array(
        [
            1.8 * wake * sin(2.05 * t + 0.03 * y),
            -1.1 * wake * cos(1.67 * t),
            0.55 * wake * sin(3.1 * t + 0.02 * y),
        ]
    )
    return alt * venturi * (canyon + shear)


def aero(t):
    """Bald-eagle specific force, load, lift/drag demand and axial thrust."""
    p, v, a = dynamics(t)
    wind = gust(p, t)
    air = v - wind
    speed = max(float(np.linalg.norm(air)), 0.35)
    q_dyn = 0.5 * AIR_DENSITY * speed * speed
    specific = a + np.array([0.0, 0.0, GRAVITY])
    load_g = float(np.linalg.norm(specific) / GRAVITY)
    unit = air / speed
    axial = float(np.dot(specific, unit))
    resistance = -axial
    lift_acc = specific - axial * unit
    lift_needed = MASS * float(np.linalg.norm(lift_acc))
    cl = min(2.4, lift_needed / max(q_dyn * WING_AREA, 1e-6))
    cd_req = min(1.8, MASS * max(0.0, resistance) / max(q_dyn * WING_AREA, 1e-6))
    thrust = MASS * max(0.0, axial)
    return dict(
        p=p,
        v=v,
        a=a,
        wind=wind,
        speed=speed,
        q_dyn=q_dyn,
        specific=specific,
        load_g=load_g,
        cl=cl,
        cd_req=cd_req,
        thrust=thrust,
        resistance=resistance,
        unit=unit,
    )


def beat(t):
    raw = sum(math.exp(-(((t - b) / 0.245) ** 2)) * cos(8.7 * (t - b)) for b in BEATS)
    info = aero(t)
    demand = info["thrust"] / MASS + 0.55 * max(0.0, float(info["v"][2]))
    amp = max(0.85, min(1.22, 0.85 + 0.045 * demand))
    return raw * amp


def pose(t):
    x, y, z, yaw, pitch, bank = path(t)
    h = beat(t)
    frozen = 1 - focus(t)
    info = aero(t)
    wind = info["wind"]
    q_scale = info["q_dyn"] / (0.5 * AIR_DENSITY * 14.5**2)
    load = info["load_g"]
    dt = 0.02
    bank_rate = 0.0
    if t > dt:
        bank_rate = (bank - path(t - dt)[5]) / dt
    # Physically damped Midtown canyon crosswind & wing-flare buffet (frames 334-431),
    # cleanly tapered to zero before the 461-484 focus lock.
    canyon_env = (0.55 + 0.45 * ease(t, 10.6, 11.4)) * (1.0 - ease(t, 14.55, 14.92))
    flare_brake = ease(t, 12.95, 13.94) * ease(info["resistance"], 0.3, 5.15)
    buffet = q_scale * np.array(
        [0.014 * wind[0], 0.009 * wind[1], 0.011 * wind[2] + 0.018 * cos(3.2 * t)]
    ) + canyon_env * flare_brake * np.array(
        [0.008 * sin(6.1 * t), 0.0, 0.011 * sin(8.3 * t)]
    )
    heave = 0.021 * h * (0.72 + 0.28 * load) + buffet[2]
    p = np.array(
        [
            x + frozen * buffet[0],
            y + frozen * buffet[1],
            z + frozen * heave,
        ]
    )
    head_lag = -0.045 * bank_rate
    yaw_jolt = (
        0.22 * q_scale * wind[0]
        + 0.12 * sin(7 * t) * q_scale
        + canyon_env
        * q_scale
        * (0.28 * wind[0] * cos(4.9 * t) + 0.16 * flare_brake * sin(6.4 * t))
    )
    pitch_jolt = (
        0.24 * h * (0.75 + 0.25 * load)
        + 0.16 * q_scale * wind[2]
        + canyon_env
        * (
            -0.42 * flare_brake * (0.65 + 0.35 * cos(7.8 * t))
            + 0.38 * q_scale * wind[2] * sin(4.3 * t)
        )
    )
    roll_jolt = (
        0.55 * q_scale * wind[1]
        + head_lag
        + canyon_env
        * q_scale
        * (
            0.95 * wind[0]
            + 0.55 * sin(5.6 * t + 0.04 * y) * (0.45 + 0.55 * flare_brake)
        )
    )
    snatch_yaw = snatch_pitch = snatch_roll = 0.0
    if t > GRAB:
        dt_g = t - GRAB
        kick = (dt_g / 0.018) * math.exp(1.0 - dt_g / 0.018)
        p = p + kick * np.array(
            [
                0.004 * sin(140.0 * dt_g),
                -0.003 * sin(95.0 * dt_g),
                -0.007 * cos(110.0 * dt_g),
            ]
        )
        snatch_pitch = (-1.15 * cos(105.0 * dt_g) + 0.35 * sin(210.0 * dt_g)) * kick
        snatch_roll = (1.45 * sin(125.0 * dt_g + 0.4)) * kick
        snatch_yaw = (-0.55 * sin(145.0 * dt_g)) * kick
    a = radians(yaw + frozen * yaw_jolt + snatch_yaw)
    e = radians(pitch + frozen * pitch_jolt + snatch_pitch)
    f = np.array([sin(a) * cos(e), cos(a) * cos(e), sin(e)])
    return (
        p,
        rotq(
            f,
            np.array([0.0, 0.0, 1.0]),
            np.array(radians(-0.36 * bank + frozen * roll_jolt + snatch_roll)),
        ),
        bank,
        h,
    )


def wing_motion(t, side):
    """Body axes follow the velocity, independent of the tracking camera."""
    info = aero(t)
    v, a = info["v"], info["a"]
    speed = max(float(np.linalg.norm(v)), 0.35)
    force = info["specific"]
    resistance = info["resistance"]
    bank = math.atan2(a[0] * v[1] - a[1] * v[0], math.hypot(*v[:2]) * force[2])
    body = rotq(v, np.array([0.0, 0.0, 1.0]), -bank)
    braking = ease(t, 12.95, 13.94) * (1 - ease(t, 14.92, 15.18))
    flare = braking * ease(resistance, 0.3, 5.15)
    fold = ease(t, 14.94, 15.12) * (1 - ease(t, 15.39, 15.7))
    stretch = ease(t, 15.39, 15.66) * (1 - ease(t, 15.76, 16.12))
    h = beat(t - 0.012 * side)
    flex = sin((t - 14.17) * 8.4)
    aero_dihedral = 0.055 * max(0.0, info["load_g"] - 0.85)
    dt = 0.02
    roll_cmd = 0.0
    if t > dt:
        prev = dynamics(t - dt)[2]
        roll_cmd = 0.09 * (
            (a[0] * v[1] - a[1] * v[0]) - (prev[0] * v[1] - prev[1] * v[0])
        ) / max(speed, 1.0)
    raise_angle = (
        0.015
        + 0.34 * h
        + 0.22 * flare * flex
        + 0.82 * fold
        + 0.14 * stretch
        + aero_dihedral
        + side * roll_cmd * (1 - fold)
    )
    sweep = 0.145 + 0.19 * h + 0.412 * flare - 0.54 * fold + 0.104 * stretch
    incidence = (
        0.052
        + 0.30 * flare
        + 0.054 * h
        + 0.035 * info["cl"]
        + 0.028 * info["cd_req"]
    )
    base = body @ np.array((side * 0.101, -0.184 + 0.042 * flare, 0.135))

    def rotation(j, theta):
        mat = np.eye(3)
        ia, ib = (j + 1) % 3, (j + 2) % 3
        mat[ia, ia] = mat[ib, ib] = cos(theta)
        mat[ia, ib], mat[ib, ia] = -sin(theta), sin(theta)
        return mat

    rot = (
        body
        @ rotation(2, side * raise_angle)
        @ rotation(1, side * sweep)
        @ rotation(0, incidence)
    )
    return base, rot, flare


def mixdown(file, seconds=DURATION):
    from timing import schedule

    src = schedule(seconds)

    def cue(b):
        return np.interp(b, src, np.arange(len(src)) / FPS, right=seconds + 100)

    import wave

    rng = np.random.default_rng(59)
    rate = 48000
    n = rate * seconds
    t = np.arange(n) / rate

    def env(c, w):
        return np.exp(-(((t - cue(c)) / w) ** 2))

    def hiss(freq):
        # Linear interpolation of a random pressure signal, with DC removed.
        k = int(freq * seconds)
        vals = rng.standard_normal(k + 1)
        vals[1:] -= vals[:-1].copy()
        return np.interp(t, np.linspace(0, seconds, k + 1), vals)

    s = src
    speed = np.linalg.norm(
        np.gradient(np.stack([path(i)[:3] for i in s]), s, axis=0), axis=1
    )
    wind = np.interp(t, cue(s), (speed / 23) ** 2)
    m = np.zeros((n, 2))

    def add(a, pan=0):
        m[:, 0] += a * np.sqrt(0.5 - 0.48 * pan)
        m[:, 1] += a * np.sqrt(0.5 + 0.48 * pan)

    add((0.055 * hiss(145) + 0.021 * hiss(800) + 0.007 * hiss(4900)) * (wind + 0.27))
    for j in [-1, 1]:
        add(
            (0.016 * hiss(460) + 0.006 * hiss(3500))
            * (0.4 + wind + 0.13 * np.sin(3 * t + j)),
            j,
        )
    for b in cue(BEATS):
        if b > seconds:
            continue
        idx = slice(max(0, int((b - 0.43) * rate)), min(n, int((b + 0.4) * rate)))
        q = t[idx] - b
        for c in range(2):
            breath = np.interp(q, np.linspace(-0.43, 0.4, 340), rng.normal(size=340))
            m[idx, c] += 0.069 * breath * np.exp(-(((q - 0.07) / 0.122) ** 2))
    for b in (5.15, 13.27, 16.73, 38.76, 49.78, 56.9):
        add(
            (0.11 * hiss(174) + 0.035 * hiss(1260)) * env(b, 0.12),
            np.tanh((t - cue(b)) * 10),
        )
    add((0.04 * hiss(97) + 0.008 * hiss(800)) * env(14.5, 2.8), -0.4)
    add((0.018 * hiss(2500) + 0.039 * hiss(420)) * env(10.9, 2.42), 0.63)
    # The air over the flared feathers rises, then falls away before contact.
    opening = np.interp(
        t, cue(s), [wing_motion(float(x), 1)[2] if 12.9 < x < 15.2 else 0 for x in s]
    )
    for side in (-1, 1):
        add(
            opening * (0.051 * hiss(235) + 0.024 * hiss(1800) + 0.011 * hiss(4700)),
            side * 0.85,
        )
    # A distant two-harmonic traffic horn.
    phase = 2 * pi * (362 * t - 2.9 * np.log(np.cosh(1.7 * (t - cue(11.9)))))
    add(
        (np.sin(phase) + 0.39 * np.sin(2 * phase) + 0.27 * np.sin(3 * phase))
        * 0.048
        * env(11.4, 0.15),
        0.6,
    )
    add((0.047 * hiss(116) + 0.013 * hiss(1450)) * env(14, 3), -0.55)
    # Distant high-altitude Midtown helicopter transit (~1,020 ft AGL, 6.8 Hz 4-blade BPF).
    phase = 2 * pi * (27.2 * t - 0.45 * np.log(np.cosh(0.65 * (t - cue(1.8)))))
    add(
        env(1.8, 2.4)
        * (
            0.013 * np.sin(phase * 3)
            + 0.011 * np.sin(phase * 5)
            + 0.024 * hiss(185) * (0.62 + 0.38 * np.cos(phase)) ** 4
        ),
        np.tanh((t - cue(1.8)) * 0.42),
    )
    add(
        0.047 * hiss(4600) * env(GRAB + 0.014, 0.14)
        + 0.08 * hiss(1170) * env(GRAB + 0.052, 0.08),
        -0.2,
    )
    for b in (14.3, 17.2, 24.3, 33, 38.2, 46.8, 54, 59.7):
        add(
            (0.022 * hiss(980) + 0.013 * hiss(3300) + 0.03 * hiss(128)) * env(b, 0.57),
            np.tanh((cue(b) - t) * 2),
        )
    add((0.018 * hiss(780) + 0.025 * hiss(189)) * env(56, 9))
    # Pigeons clap their wings on the first strokes, then the flock fades away.
    from flock import birds

    noise = hiss(3100) + 0.6 * hiss(900)
    for bird in birds():
        pan = float(np.clip((bird.home[0] - 262.2) * 0.4, -0.2, 0.7))
        for k in range(12):
            aloft = (k + 0.25) / bird.beat
            b = float(cue(bird.flush + aloft))
            idx = slice(max(0, int((b - 0.03) * rate)), min(n, int((b + 0.05) * rate)))
            clap = 0.030 * math.exp(-aloft / 0.45) * noise[idx]
            clap *= np.exp(-(((t[idx] - b) / 0.011) ** 2))
            m[idx, 0] += clap * math.sqrt(0.5 - 0.48 * pan)
            m[idx, 1] += clap * math.sqrt(0.5 + 0.48 * pan)
    m *= np.clip(np.minimum(t * 4, (seconds - t) * 2), 0, 1)[:, None]
    with wave.open(str(file), "wb") as w:
        w.setparams((2, 2, rate, 0, "NONE", "NONE"))
        w.writeframes((np.tanh(m * 2) * 28000).astype("<i2").tobytes())
