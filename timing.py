"""Smooth ramp into a fivefold slow-motion insert. No fast forward."""

import numpy as np

FPS = 30
DURATION = 90
PICKUP = 16


def physical(t):
    # Integral of a trapezoid-shaped speed reduction over the pickup.
    t = np.asarray(t, dtype=float)

    def ramp(x):
        return np.where(x < 0, 0, np.where(x < 0.5, x * x, x - 0.25))

    return t - 0.8 * (ramp(t - 14.75) - ramp(t - 16.75))


def schedule(seconds):
    return physical(np.arange(seconds * FPS + 1) / FPS)


def screen(t):
    if t < 14.75:
        return t
    if t > 15.65:
        return t + 1.6
    return np.interp(t, LOOKUP, DISPLAY)


DISPLAY = np.linspace(14.75, 17.25, 2501)
LOOKUP = physical(DISPLAY)


def review_frames(seconds):
    """One source index per output frame. The audio clock always runs at 30 fps."""
    ids = []
    for frame in range(1, seconds * FPS + 1):
        if 406 <= frame <= 505:
            sample = frame
        elif 381 <= frame <= 530:
            sample = frame - (frame - 1) % 2
        else:
            sample = frame - (frame - 1) % 5
        ids.append(sample)
    return ids
