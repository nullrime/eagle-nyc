"""Flight paths for the pigeons that scatter ahead of the dive. No Blender needed."""

import math, random
import numpy as np

GROUND = 14.93
BEAT = 8.6  # wingbeats per second in a hard climb
GONE = 5.0  # seconds aloft before a bird is out of the shot
MODELS = 4


class Bird:
    def __init__(self, r, x, y, flush, heading):
        self.home = np.array([x, y, GROUND])
        self.flush = flush
        self.heading = heading  # radians, clockwise from up the avenue
        self.facing = r.uniform(-math.pi, math.pi)
        self.speed = r.uniform(8.4, 10.6)
        self.height = r.uniform(6.6, 8.4)
        self.turn = r.uniform(-0.07, 0.07)
        self.phase = r.uniform(0, math.tau)
        self.beat = BEAT * r.uniform(0.92, 1.08)
        self.size = r.uniform(0.93, 1.08)
        self.model = r.randrange(MODELS)

    def position(self, t):
        d = t - self.flush
        if d <= 0:
            return self.home.copy()
        # Legs and first downstrokes: almost straight up, then forward speed builds.
        run = self.speed * (d - 0.42 * (1 - math.exp(-d / 0.42)))
        a = self.heading + self.turn * d
        rise = self.height * (1 - math.exp(-d / 1.9)) * min(1.0, 0.45 + d / 0.3)
        return self.home + [run * math.sin(a), run * math.cos(a), rise]

    def attitude(self, t):
        """Pitch, roll and yaw in Blender's XYZ order. The bird's nose is +Y."""
        d = t - self.flush
        if d <= 0:
            # Feeding birds dip toward the pavement in short, irregular pecks.
            peck = max(0.0, math.sin(2.3 * t + self.phase)) ** 6
            return -0.62 * peck, 0.0, -self.facing
        blend = min(1.0, d / 0.22)
        blend = blend * blend * (3 - 2 * blend)
        delta = (self.heading - self.facing + math.pi) % math.tau - math.pi
        yaw = self.facing + blend * delta + self.turn * d
        pitch = blend * (0.16 + 0.62 * math.exp(-d / 0.55))
        return pitch, 0.16 * math.sin(2.1 * d + self.phase) * blend, -yaw

    def wings(self, t):
        """Dihedral at the shoulder and at the wrist. The outer wing trails."""
        d = max(0.0, t - self.flush)
        u = math.tau * self.beat * d + 0.5 * math.pi
        power = 0.72 + 0.28 * math.exp(-d / 0.9)
        return power * (0.16 + 0.98 * math.sin(u)), power * 0.62 * math.sin(u - 1.15)

    def spread(self, t):
        """0 with the wings folded, 1 in flight, and 0 again once out of the shot."""
        d = t - self.flush
        return min(1.0, max(0.0, d / 0.05)) if d < GONE else 0.0


def birds():
    r = random.Random(57)
    flock = []

    def settle(count, xs, ys, when, headings, avoid, climb=1.0):
        placed = []
        while len(placed) < count:
            x, y = r.uniform(*xs), r.uniform(*ys)
            taken = [(b.home[0], b.home[1], 0.36) for b in placed] + avoid
            if any(math.hypot(x - a, y - b) < gap for a, b, gap in taken):
                continue
            # The nearest birds go first and the alarm runs through the rest.
            far = (y - ys[0]) / (ys[1] - ys[0])
            flush = when + 0.34 * far + r.uniform(0, 0.13)
            # Birds beside the curb break across the avenue.
            side = (x - xs[0]) / (xs[1] - xs[0])
            heading = headings[0] + (headings[1] - headings[0]) * side
            bird = Bird(r, x, y, flush, heading + r.uniform(-0.12, 0.12))
            bird.height *= climb
            placed.append(bird)
        flock.extend(placed)

    # Around the lunch line, in front of the customer.
    settle(17, (262.0, 263.75), (229.6, 235.4), 13.80, (0.62, 1.06), [(260.99, 230.86, 0.6)])
    # Past the cart. These are still climbing when the talons close.
    settle(11, (262.3, 263.75), (246.0, 251.6), 14.72, (-0.05, 0.6), [(261.38, 251, 0.6)], 0.72)
    return flock
