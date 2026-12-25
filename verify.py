"""Regression tests for landmark presence, heights and camera clearance."""

import numpy as np
from blocks import load, LANDMARKS, inside
from flight import FRAMES, FPS, pose


def check():
    poses = [pose(i / (2 * FPS)) for i in range(-1, FRAMES * 2 + 1)]
    eye = np.array([p[0] for p in poses])
    x, y, z = eye.T
    mats = np.array([p[1] for p in poses])
    assert np.allclose(np.linalg.det(mats), 1.0)
    assert np.max(np.linalg.norm(np.diff(eye, axis=0), axis=1)) < 0.8
    assert -315 < x[1] < 490 and -930 < y[1] < 22
    count = 0
    maxima = {}
    mindist = 100
    for bid, year, rings, base, top, m in load():
        count += 1
        if bid in LANDMARKS:
            maxima[bid] = max(maxima.get(bid, 0), top)
        if top < z.min() - 10:
            continue
        X, Y = zip(*rings[0])
        margin = 10
        idx = (
            (x > min(X) - margin)
            & (x < max(X) + margin)
            & (y > min(Y) - margin)
            & (y < max(Y) + margin)
            & (z > base - margin)
            & (z < top + margin)
        )
        if not idx.any():
            continue
        pos = eye[idx, :2]
        vz = np.maximum(0, np.maximum(base - z[idx], z[idx] - top))
        gap = np.full(len(pos), 1e5)
        for i, k in enumerate(rings[0]):
            a = np.array(k)
            v = rings[0][i - 1] - a
            t = np.clip((pos - a) @ v / max(v @ v, 1e-10), 0, 1)
            gap = np.minimum(gap, np.linalg.norm(pos - a - t[:, None] * v, axis=1))
        gap[[inside(p, rings[0]) for p in pos]] = 0
        d = np.hypot(gap, vz).min()
        assert d > 2.5, (bid, d)
        mindist = min(mindist, d)
    assert count > 13000
    for k, target in zip(LANDMARKS, [496.38, 452.68, 320.02, 313.16, 440.44]):
        assert abs(maxima[k] - target) < 0.2, (k, maxima[k])
        print(LANDMARKS[k], maxima[k], "m above vertical datum")
    print(
        count,
        "mass elements;",
        len(poses),
        "poses; minimum sampled building clearance at least",
        round(min(10, mindist), 2),
        "m",
    )


if __name__ == "__main__":
    check()
