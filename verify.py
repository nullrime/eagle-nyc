"""Regression tests for landmark presence, heights and camera clearance."""

import numpy as np
from blocks import load, LANDMARKS, STREET, inside
from flight import FRAMES, FPS, pose, DURATION, GRAB, FOOD
from timing import schedule, physical, PICKUP, review_frames
from flight import dynamics, wing_motion
import facades


def timing():
    for duration in (20, DURATION):
        times = schedule(duration)
        ids = review_frames(duration)
        assert len(ids) == duration * FPS and len(set(ids)) == 215 + (duration - 20) * 6
        assert ids[405:505] == list(range(406, 506))
        assert np.all(np.diff(ids) >= 0)
        assert max(i - f for i, f in enumerate(ids, 1)) <= 4
        assert len(times) == duration * FPS + 1
        assert times[0] == 0 and times[-1] == physical(duration)
        assert np.all(np.diff(times) > 0) and np.diff(times).max() <= 1 / FPS + 1e-10
        grab_index = round(PICKUP * FPS)
        assert abs(times[grab_index] - GRAB) < 1e-8
        xyz = np.stack([pose(t)[0] for t in times])
        length = np.linalg.norm(np.diff(xyz, axis=0), axis=1).sum()
        assert abs(length - (321 if duration == 20 else 1319)) < 1
        assert 266 < xyz[np.argmin(abs(xyz[:, 1] - 211)), 0] < 280
        assert xyz[0, 1] < 0 and xyz[-1, 1] > (270 if duration == 20 else 1250)
        eye, rotation, *_ = pose(GRAB)
        target = rotation.T @ (FOOD - eye)
        assert -0.64 < target[2] < -0.56 and max(abs(target[:2])) < 0.06
        print(
            f"{duration}s, {len(times) - 1} frames, {length:.1f} m, pickup at frame {grab_index + 1}"
        )


def check():
    timing()
    facades.check()
    samples = [dynamics(t) for t in np.arange(0, physical(DURATION), 0.01)]
    velocities = np.stack([v for _, v, a in samples])
    speeds = np.linalg.norm(velocities, axis=1)
    accelerations = np.stack([a for _, v, a in samples])
    load_factor = np.linalg.norm(accelerations + [0, 0, 9.81], axis=1) / 9.81
    grip_speed = np.linalg.norm(dynamics(GRAB)[1])
    # Check flight in physical time separately from the editorial speed ramp.
    assert 8.94 <= grip_speed <= 13.42
    approach = np.arange(1300, 1521)
    assert np.all(np.diff(speeds[approach]) < 0)
    assert speeds[1400] > 1.30 * grip_speed and speeds[1650] > 1.25 * grip_speed
    assert np.isclose(physical(16.5) - physical(15.5), 0.2)
    for side in (-1, 1):
        assert wing_motion(14.55, side)[2] > 0.95
        assert wing_motion(GRAB, side)[2] < 0.01
    print(
        f"Approach at 14 s {3.6 * speeds[1400]:.1f} km/h, exit at 16.5 s of flight {3.6 * speeds[1650]:.1f} km/h"
    )
    assert 9 < speeds.min() and speeds.max() < 22
    assert load_factor.max() < 1.5
    print(
        f"Physical speed {speeds.min() * 3.6:.1f}–{speeds.max() * 3.6:.1f} km/h, grip {grip_speed * 3.6:.1f} km/h, peak required support {load_factor.max():.2f} g"
    )
    poses = [pose(float(physical(i / (2 * FPS)))) for i in range(-1, FRAMES * 2 + 1)]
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
    for k, target in zip(LANDMARKS, [472.0, 435.0, 306.0, 290.0, 425.5]):
        assert abs(maxima[k] - STREET - target) < 0.2, (k, maxima[k])
        print(LANDMARKS[k], round(maxima[k] - STREET, 1), "m above the street")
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
