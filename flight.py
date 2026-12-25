"""Flight and acoustic cues. Local units are metres, seconds and degrees."""

import math
import numpy as np
from math import sin, cos, pi, radians

FPS = 30
FRAMES = 900
# time, right, forward, altitude, look azimuth, pitch, body bank
KEYS = np.array(
    [
        [0, -178, -522, 258, 16, -6, 2],
        [3, -161, -449, 234, 12, -12, -9],
        [6, -145, -369, 190, 8, -19, 5],
        [9, -118, -281, 149, 18, -6, 19],
        [12, -66, -196, 126, 31, 9, 16],
        [15, -5, -120, 132, 34, 14, 2],
        [18, 55, -42, 154, 25, 11, -13],
        [21, 95, 41, 173, 5, 4, -21],
        [23.5, 106, 116, 182, -8, 14, 7],
        [25, 118, 161, 182, 32, 5, 38],
        [26.5, 152, 196, 177, 73, -9, 30],
        [28, 199, 211, 167, 94, -6, 11],
        [30, 264, 211, 157, 110, 2, -13],
    ],
    float,
)
T = KEYS[:, 0]
VEL = np.gradient(KEYS[:, 1:], T, axis=0)


def path(t):
    i = max(0, min(len(T) - 2, int(np.searchsorted(T, t) - 1)))
    dt = T[i + 1] - T[i]
    u = (t - T[i]) / dt
    a, b = KEYS[i : i + 2, 1:]
    return (
        a
        + (b - a) * u * u * (3 - 2 * u)
        + dt * u * (1 - u) * ((1 - u) * VEL[i] - u * VEL[i + 1])
    )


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
    0.46,
    1.08,
    6.53,
    7.19,
    7.87,
    19.37,
    20.06,
    20.71,
    21.38,
    24,
    24.69,
    25.39,
    28,
    28.68,
]


def beat(t):
    return sum(math.exp(-(((t - b) / 0.245) ** 2)) * cos(8.7 * (t - b)) for b in BEATS)


def pose(t):
    x, y, z, yaw, pitch, bank = path(t)
    h = beat(t)
    p = np.array([x + 0.065 * sin(3 * t), y, z + 0.13 * h + 0.075 * cos(3.2 * t)])
    a = radians(yaw + 0.56 * sin(t * 3.1) + 0.14 * sin(7 * t))
    e = radians(pitch + 0.24 * h + 0.28 * sin(2.4 * t))
    f = np.array([sin(a) * cos(e), cos(a) * cos(e), sin(e)])
    return (
        p,
        rotq(
            f,
            np.array([0.0, 0.0, 1.0]),
            np.array(radians(-0.53 * bank + 1.04 * sin(2 * t))),
        ),
        bank,
        h,
    )


def mixdown(file):
    import wave

    rng = np.random.default_rng(59)
    rate = 48000
    n = rate * 30
    t = np.arange(n) / rate

    def env(c, w):
        return np.exp(-(((t - c) / w) ** 2))

    def hiss(freq):
        # Linear interpolation of a random pressure signal, with DC removed.
        k = int(freq * 30)
        vals = rng.standard_normal(k + 1)
        vals[1:] -= vals[:-1].copy()
        return np.interp(t, np.linspace(0, 30, k + 1), vals)

    s = np.linspace(0, 30, 901)
    speed = np.linalg.norm(
        np.gradient(np.stack([path(i)[:3] for i in s]), s, axis=0), axis=1
    )
    wind = np.interp(t, s, (speed / 40) ** 2)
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
    for b in BEATS:
        idx = slice(max(0, int((b - 0.43) * rate)), min(n, int((b + 0.4) * rate)))
        q = t[idx] - b
        for c in range(2):
            breath = np.interp(q, np.linspace(-0.43, 0.4, 340), rng.normal(size=340))
            m[idx, c] += 0.069 * breath * np.exp(-(((q - 0.07) / 0.122) ** 2))
    for b in (22.8, 25.9, 27.29):
        add(
            (0.11 * hiss(174) + 0.035 * hiss(1260)) * env(b, 0.12),
            np.tanh((t - b) * 10),
        )
    add((0.04 * hiss(97) + 0.008 * hiss(800)) * env(22.8, 3.8), -0.4)
    add((0.018 * hiss(2500) + 0.039 * hiss(420)) * env(10.9, 2.42), 0.63)
    # A distant two-harmonic traffic horn.
    phase = 2 * pi * (362 * t - 2.9 * np.log(np.cosh(1.7 * (t - 27.9))))
    add(
        (np.sin(phase) + 0.39 * np.sin(2 * phase) + 0.27 * np.sin(3 * phase))
        * 0.048
        * env(27.4, 0.15),
        0.6,
    )
    add((0.047 * hiss(116) + 0.013 * hiss(1450)) * env(28, 3), -0.55)
    m *= np.clip(np.minimum(t * 4, (30 - t) * 2), 0, 1)[:, None]
    with wave.open(str(file), "wb") as w:
        w.setparams((2, 2, rate, 0, "NONE", "NONE"))
        w.writeframes((np.tanh(m * 2) * 28000).astype("<i2").tobytes())
