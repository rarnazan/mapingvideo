"""Fixed-tick billiards in a motorized spiral. Coordinates are in design pixels."""

from math import pi, tau, cos, sin, atan2, hypot, sqrt
from random import Random
from dataclasses import dataclass
import hashlib

HZ = 480
DT = 1 / HZ
N = 100
STEP = 31.0
WIRE = 7.8
R0 = 206.0
END = 46.0
DURATION = 51


def smooth(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def gap(k, t):
    # Phase delay across a bank of hoops winds them into a moving spiral.
    phase = 1.76 * t + 1.23 * sin(t * 0.95) + 0.75 * sin(t * 0.39)
    a = (
        phase
        + k * 0.197
        + 0.72 * sin(0.31 * k - 0.74 * t)
        + 0.64 * sin(0.14 * k + 0.73 * t)
    )
    w = (
        1.76
        + 1.23 * 0.95 * cos(t * 0.95)
        + 0.75 * 0.39 * cos(t * 0.39)
        - 0.72 * 0.74 * cos(0.31 * k - 0.74 * t)
        + 0.64 * 0.73 * cos(0.14 * k + 0.73 * t)
    )
    return a, w, 0.42 + 0.095 * cos(k * 0.67)


@dataclass
class Ball:
    x: float
    y: float
    u: float
    v: float
    r: float


class Run:
    def __init__(self, seed):
        rng = Random(seed)
        a = rng.uniform(-1.2, 1.2)
        B = [Ball(43, 68, 985 * cos(a), 985 * sin(a), 20.0)]
        self.states = []
        self.events = []
        self.fractures = []
        k = hits = 0
        rad = R0
        velocity = 0.0
        spawn = (9, 23, 35, 46, 58, 68, 78, 86, 92)
        # Frangible glass: contact budget is a second way out besides the slot.
        limit = [rng.randint(4, 7) + i // 22 for i in range(N)]
        pending = 0
        for tick in range(180 * HZ):
            t = tick * DT
            self.states.append((k, rad, tuple((b.x, b.y, b.r) for b in B)))
            if k >= N:
                break
            if tick:
                target = R0 + 105 * smooth(k / N) + 113 * smooth((k - 90) / 10)
                velocity += (145 * (target - rad) - 24 * velocity) * DT
                rad += velocity * DT
            theta, om, half = gap(k, t)
            # The motor moves the next hoop inwards only after an escape.
            # Spawn in clear space, with an independent launch impulse.
            if pending and tick % 6 == 0:
                a = rng.uniform(0, tau)
                x, y = 64 * cos(a), 64 * sin(a)
                if all(hypot(x - b.x, y - b.y) > b.r + 18 for b in B):
                    B.append(Ball(x, y, 980 * cos(a), 980 * sin(a), 15.5))
                    self.events.append((tick, "birth", x, y, len(B) - 1, k, 1))
                    pending -= 1
            burst = None
            for i, b in enumerate(B):
                b.v += 480 * DT
                b.x += b.u * DT
                b.y += b.v * DT
                for j in range(i):
                    c = B[j]
                    x = b.x - c.x
                    y = b.y - c.y
                    r = b.r + c.r
                    d2 = x * x + y * y
                    if d2 >= r * r:
                        continue
                    d = sqrt(d2) or 1e-7
                    nx, ny = x / d, y / d
                    sep = 0.5 * (r - d + 1e-5)
                    b.x += sep * nx
                    b.y += sep * ny
                    c.x -= sep * nx
                    c.y -= sep * ny
                    vn = (b.u - c.u) * nx + (b.v - c.v) * ny
                    if vn < 0:
                        impulse = -0.985 * vn
                        b.u += impulse * nx
                        b.v += impulse * ny
                        c.u -= impulse * nx
                        c.v -= impulse * ny
                        self.events.append(
                            (tick, "pair", b.x - b.r * nx, b.y - b.r * ny, i, k, -vn)
                        )
            for i, b in enumerate(B):
                d = hypot(b.x, b.y)
                reach = b.r + WIRE
                if d < rad - reach:
                    continue
                # Closest point on the arc, including both rounded moving tips.
                angle = atan2(b.y, b.x)
                delta = (angle - theta + pi) % tau - pi
                if abs(delta) < half:
                    angle = theta + (half if delta >= 0 else -half)
                cx, cy = cos(angle), sin(angle)
                px, py = rad * cx, rad * cy
                x, y = b.x - px, b.y - py
                dist = hypot(x, y)
                if dist < reach:
                    nx, ny = x / dist, y / dist
                    b.x += (reach - dist + 0.00001) * nx
                    b.y += (reach - dist + 0.00001) * ny
                    vn = (b.u - velocity * cx + om * py) * nx + (
                        b.v - velocity * cy - om * px
                    ) * ny
                    if vn < 0:
                        b.u -= 1.995 * vn * nx
                        b.v -= 1.995 * vn * ny
                        hits += 1
                        self.events.append((tick, "wall", px, py, i, k, -vn))
                        if hits >= limit[k]:
                            burst = (px, py, i, "crack")
                if hypot(b.x, b.y) > rad:
                    burst = (b.x, b.y, i, "pass")
            # A driven table: soft speed governor between impacts, never set directions.
            for b in B:
                speed = hypot(b.u, b.v) or 1.0
                factor = min(1550 / speed, 1 + (1020 / speed - 1) * DT * 1.9)
                b.u *= factor
                b.v *= factor
            if burst:
                x, y, i, kind = burst
                self.events.append((tick, kind, x, y, i, k, rad))
                self.fractures.append(tick)
                k += 1
                hits = 0
                rad += STEP
                if k in spawn:
                    pending += 1
        if k != N or len(B) != 10:
            raise RuntimeError("Incomplete escape")
        self.rate = (len(self.states) - 1) / END
        self.last = B
        self.digest = hashlib.sha256(repr(self.events).encode()).hexdigest()

    def state(self, t):
        return self.states[min(len(self.states) - 1, max(0, round(t * self.rate)))]


if __name__ == "__main__":
    import sys, collections

    for arg in sys.argv[1:]:
        r = Run(int(arg))
        print(
            arg,
            "duration",
            round(r.rate * END / HZ, 1),
            collections.Counter(e[1] for e in r.events),
        )
        print([round(i / r.rate, 2) for i in r.fractures])
        print("first hits", [round(e[0] / r.rate, 2) for e in r.events[:24]])
