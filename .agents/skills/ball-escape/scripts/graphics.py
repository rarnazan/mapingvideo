"""Draw a score of swept glass, comet trails and a ten-point constellation."""

import skia as sk
import numpy as np
from math import sin, cos, pi, tau, exp, hypot, atan2
from pathlib import Path
from random import Random
from bisect import bisect_left, bisect_right
from physics import HZ, STEP, WIRE, N, END, DURATION, gap, smooth

THEMES = {
    "aurora": "28fbd8 00c8ff 3965ff 9238ff fc49bf ff545e ffaa35 ffff94",
    "lagoon": "bdfc47 04e5aa 00c3ed 1571ff 3045ff 00baff 0ce3ae fcffb5",
    "ember": "fff67a ffab33 ff5947 f51566 c42dca 762aff ed4fa4 fff79e",
}
WHITE = (255, 255, 255)
GOLD = (255, 218, 60)
HOME = Path(__file__).resolve().parent


def rgb(col, alpha=1):
    return sk.Color(*col, int(255 * max(0, min(1, alpha))))


def mix(a, b, v):
    return tuple(round(x + (y - x) * v) for x, y in zip(a, b))


def brush(col, alpha=1, width=0, plus=False):
    p = sk.Paint(AntiAlias=True, Color=rgb(col, alpha))
    if width:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeWidth(width)
        p.setStrokeCap(sk.Paint.kRound_Cap)
    if plus:
        p.setBlendMode(sk.BlendMode.kPlus)
    return p


def glow(c, x, y, r, col, a):
    if a < 0.003 or r < 0.1:
        return
    p = brush(WHITE, 1, plus=True)
    p.setShader(
        sk.GradientShader.MakeRadial(
            (x, y),
            r,
            [rgb(col, a * j) for j in (1, 0.53, 0.15, 0.025, 0)],
            [0, 0.22, 0.5, 0.78, 1],
        )
    )
    c.drawCircle(x, y, r, p)


def star(c, x, y, r, col, alpha=1):
    p = sk.Path().moveTo(x, y - r * 1.35)
    for dx, dy, u, v in [
        (1, 0, 0.11, -0.13),
        (0, 1.35, 0.11, 0.13),
        (-1, 0, -0.11, 0.13),
        (0, -1.35, -0.11, -0.13),
    ]:
        p.quadTo(x + r * u, y + r * v, x + dx * r, y + dy * r)
    c.drawPath(p, brush(col, alpha))


def circle(r):
    return sk.Rect.MakeXYWH(-r, -r, 2 * r, 2 * r)


def pulse(t):
    return exp(-max(t, 0) * 9)


def trail(c, pts, r, col):
    for j in range(len(pts) - 1, 0, -1):
        m = 1 - j / len(pts)
        c.drawLine(
            *pts[j],
            *pts[j - 1],
            brush(col, 0.03 + 0.66 * m * m, r * (0.11 + 1.78 * m), True),
        )
        c.drawLine(
            *pts[j], *pts[j - 1], brush(WHITE, 0.29 * m**3, r * (0.04 + 0.89 * m), True)
        )


def marble(c, x, y, r, col, f):
    if r < 0.25:
        return
    glow(c, x, y, r * (3.7 + f), col, 0.62 + f * 0.23)
    c.drawCircle(x, y, r + 1.7, brush((8, 6, 29), 0.74))
    p = brush(col)
    p.setShader(
        sk.GradientShader.MakeRadial(
            (x - 0.24 * r, y - 0.29 * r),
            r * 1.45,
            [
                rgb(z)
                for z in [
                    WHITE,
                    mix(WHITE, col, 0.36),
                    col,
                    mix(col, (34, 5, 51), 0.57),
                    col,
                ]
            ],
            [0, 0.24, 0.55, 0.77, 1],
        )
    )
    c.drawCircle(x, y, r, p)
    c.drawCircle(x, y, r, brush(mix(col, WHITE, 0.58), 0.98, 1.85))
    c.drawOval(
        sk.Rect.MakeXYWH(x - r * 0.55, y - r * 0.65, 0.48 * r, 0.34 * r),
        brush(WHITE, 0.95),
    )
    if f > 0.24:
        star(c, x + r * 0.46, y - r * 0.56, r * f * 1.5, WHITE, f)


class Scene:
    def __init__(self, run, theme, width, seed):
        self.run = run
        self.W = width
        self.H = width * 16 // 9
        self.raw = np.empty((self.H, self.W, 4), np.uint8)
        self.surf = sk.Surface(self.raw, sk.ColorType.kRGBA_8888_ColorType)
        self.c = self.surf.getCanvas()
        self.colors = [
            tuple(bytes.fromhex(h.lstrip("#")))
            for h in THEMES.get(theme, theme.replace(",", " ")).split()
        ]
        if len(self.colors) < 3 or any(len(v) != 3 for v in self.colors):
            raise ValueError("Specify 3 or more RRGGBB colors")
        self.balls = [GOLD] + [
            self.colors[i % len(self.colors)] for i in (0, 4, 1, 5, 7, 3, 6, 0, 4)
        ]
        rng = Random(seed + 1036)
        self.spark = [
            (
                rng.random(),
                rng.uniform(-1, 1),
                rng.uniform(0.15, 1),
                rng.uniform(0.27, 1.08),
                rng.uniform(1.2, 5.4),
            )
            for _ in range(158)
        ]
        self.sky = [
            (
                rng.uniform(-540, 540),
                rng.uniform(-1010, 910),
                rng.uniform(0.52, 2.28),
                rng.uniform(0, tau),
            )
            for _ in range(490)
        ]
        self.timings = [v[0] / run.rate for v in run.events]
        self.type = sk.Typeface.MakeFromFile(
            str(HOME / "fonts/InterDisplay-BlackItalic.otf")
        )
        # Static optical falloff, vignette and fine grain. Drawn once at output resolution.
        y, x = np.mgrid[: self.H, : self.W].astype("f") * (1080 / self.W)
        x -= 540
        y -= 1000
        m = np.exp(-((x / 950) ** 2 + (y / 920) ** 2) * 1.75)
        h = np.exp(-((x + 290) ** 2 + (y + 230) ** 2) / 310000)
        noise = np.random.default_rng(245).normal(0, 0.93, x.shape)
        self.bg = self.raw.copy()
        for i, (a, b, d) in enumerate(zip((4, 3, 13), (12, 6, 28), (1, 11, 15))):
            self.bg[:, :, i] = np.clip(a + b * m + h * d + noise, 0, 255).astype(
                "uint8"
            )
        self.bg[:, :, 3] = 255
        # Title and counter zones darken progressively without a hard frame edge.
        self.mask = sk.Paint()
        self.mask.setShader(
            sk.GradientShader.MakeLinear(
                [(0, -1010), (0, 910)],
                [
                    rgb((4, 3, 15), v)
                    for v in (0.99, 0.96, 0.83, 0.34, 0, 0, 0.44, 0.93, 0.985, 0.99)
                ],
                [0, 0.108, 0.209, 0.26, 0.318, 0.716, 0.763, 0.797, 0.92, 1],
            )
        )

    def color(self, u):
        v = u % len(self.colors)
        i = int(v)
        return mix(self.colors[i], self.colors[(i + 1) % len(self.colors)], v - i)

    def ring(self, c, k, r, a, h, bright, alpha=1, spin=0):
        shade = self.color(k * 0.395 + spin)
        light = mix(shade, WHITE, 0.48)
        start = (a + h) * 180 / pi
        sweep = 360 - h * 360 / pi
        oval = circle(r)
        2 * WIRE
        if r > 1250 or r < 9 or alpha < 0.001:
            return
        # A light pipe with a white caustic along its inside edge and luminous ends.
        p = brush(shade, alpha, 2 * WIRE)
        dark = mix((6, 5, 34), shade, 0.45)
        colors = [
            shade,
            light,
            shade,
            dark,
            shade,
            mix(shade, WHITE, 0.31),
            dark,
            shade,
        ]
        p.setShader(
            sk.GradientShader.MakeSweep(
                0, 0, [rgb(q) for q in colors], localMatrix=sk.Matrix.RotateDeg(start)
            )
        )
        p.setAlphaf(alpha)
        c.drawArc(oval, start, sweep, False, brush(shade, alpha * 0.135, 28, True))
        c.drawArc(oval, start, sweep, False, p)
        c.drawArc(
            circle(r - 4.5), start, sweep, False, brush(light, alpha * 0.73, 2.25)
        )
        c.drawArc(circle(r + 6), start, sweep, False, brush(shade, alpha * 0.69, 1.8))
        if bright > 0:
            c.drawArc(
                oval, start, sweep, False, brush(WHITE, alpha * bright * 0.6, 16, True)
            )
        for z in [a - h, a + h]:
            x, y = r * cos(z), r * sin(z)
            glow(c, x, y, 38, shade, alpha * 0.82)
            c.drawCircle(x, y, 7, brush(light, alpha))
            c.drawCircle(x, y, 4.9, brush(WHITE, alpha))

    def shards(self, c, event, age):
        tick, kind, x, y, i, k, v = event
        z = atan2(y, x)
        burst = kind in ("pass", "crack")
        col = self.color(0.395 * k + tick / HZ * 0.55) if burst else self.balls[i]
        a, om, h = gap(k, tick / HZ)
        life = 1.12 if burst else 0.44
        if age >= life:
            return
        f = age / life
        amp = (1 - f) ** 2
        glow(c, x, y, 142 if burst else 87, col, amp * 0.75)
        c.drawCircle(x, y, 6 + 88 * (1 - (1 - f) ** 3), brush(col, amp * 0.78, 2.75))
        star(c, x, y, (52 if burst else 28) * amp, WHITE, amp)
        count = 154 if burst else 15
        for j in range(count):
            u, w, energy, q, b = self.spark[(j + 11 * k + i) % len(self.spark)]
            if f > q:
                continue
            if burst and j >= 18:
                angle = a + h + (tau - 2 * h) * u
                px = v * cos(angle)
                py = v * sin(angle)
                az = angle + w * 1.35
                speed = 615 * energy
            else:
                px, py = x, y
                az = tau * u
                speed = 430 * energy
            vx, vy = cos(az) * speed, sin(az) * speed
            dist = (1 - exp(-age * 1.85)) * 0.54
            px += vx * dist
            py += vy * dist + 152 * age * age
            if abs(px) > 641:
                continue
            alpha = (1 - f / q) ** 0.72
            colj = mix(col, WHITE, 0.68 if j % 4 == 0 else 0.08)
            if j % 15 == 0:
                star(c, px, py, alpha * 9, colj, alpha)
            else:
                z = alpha * 0.023
                c.drawLine(
                    px,
                    py,
                    px + vx * z,
                    py + (vy + 300 * age) * z,
                    brush(colj, alpha, b * alpha + 0.28, True),
                )

    def positions(self, t):
        run = self.run
        if t <= END:
            if t < 0:
                b = run.last[0]
                x, y, r = run.state(0)[2][0]
                x1, y1, _ = run.states[1][2][0]
                return [(x + (x1 - x) * t * run.rate, y + (y1 - y) * t * run.rate, r)]
            return run.state(t)[2]
        # After the last release, transition from simulation to a designed light score.
        age = t - END
        out = []
        p = smooth((age - 0.18) / 1.38)
        q = smooth((age - 2.73) / 1.27)
        for i, b in enumerate(run.last):
            dt = 0.275 * (1 - exp(-age * 2.55))
            x = b.x + b.u * dt
            y = b.y + b.v * dt
            a = i * tau / 10 - pi / 2 + 1.12 * (p - 1) + q * 2.9
            d = (397 if i % 2 == 0 else 174) * (1 + 0.036 * sin((age - 1.52) * 4))
            x = (x * (1 - p) + d * cos(a) * p) * (1 - q)
            y = (y * (1 - p) + d * sin(a) * p) * (1 - q)
            r = b.r + p * (23 - b.r)
            if i:
                r *= 1 - smooth((age - 3.58) / 0.45)
            else:
                end = run.state(0)[2][0]
                u = smooth((age - 4) / 1.0)
                x += end[0] * u
                y += end[1] * u
                r += 21 * exp(-(((age - 4.04) / 0.21) ** 2)) - 3 * u
                if age > 4.42:
                    v = smooth((age - 4.42) / 0.29)
                    x0, y0, _ = self.positions(t - DURATION)[0]
                    x = x * (1 - v) + x0 * v
                    y = y * (1 - v) + y0 * v
            out.append((x, y, r))
        return out

    def frame(self, t):
        run = self.run
        c = self.c
        self.raw[:] = self.bg
        c.save()
        c.scale(self.W / 1080, self.W / 1080)
        c.translate(540, 1010)
        for j, (x, y, r, p) in enumerate(self.sky):
            shift = sin(t * tau * 13 / DURATION + p)
            a = 0.39 + 0.26 * shift
            if j % 16 == 0:
                star(c, x, y, r * 3.9, (180, 219, 255), a)
            else:
                c.drawCircle(x, y, r, brush((165, 188, 255), a))
        age = t - END
        reset = smooth((age - 3.94) / 1.03)
        k, rad, balls = run.state(0 if reset > 0 else t)
        time = (t - DURATION if reset > 0 else t) * run.rate / HZ
        scale = 1 + 0.05 * sin(1.44 * time) + 0.066 * sin(0.69 * time)
        scale *= 1 - 0.145 * smooth((k - 50) / 40)
        if age > 0:
            scale = 0.855 * (1 - reset) + scale * reset
        c.save()
        c.scale(scale, scale)
        lo = bisect_left(self.timings, t - 1.14)
        hi = bisect_right(self.timings, t)
        flashes = [0] * 10
        pop = 0
        hit = 0
        for idx in range(lo, hi):
            tick, kind, x, y, j, n, v = run.events[idx]
            dt = t - self.timings[idx]
            flashes[j] = pulse(dt)
            if kind in ("crack", "pass"):
                pop = pulse(dt)
            if kind == "wall" and k == n:
                hit = pulse(dt)
        if k < N:
            for j in reversed(range(k, min(k + 40, N))):
                r = rad + STEP * (j - k)
                a, om, h = gap(j, time)
                intensity = 0.42 + 0.58 * exp(-(j - k) * 0.102)
                if reset > 0:
                    v = smooth((age - 3.94 - (j - k) * 0.011) / 0.61)
                    r *= 0.01 + 0.99 * v
                    a += 1.6 * (v - 1)
                    intensity *= v
                self.ring(c, j, r, a, h, hit if j == k else 0, intensity, time * 0.55)
        if age > 0:
            pos = self.positions(t)
            p = smooth((age - 0.77) / 0.9) * (1 - smooth((age - 2.87) / 0.82))
            glow(c, 0, 0, 740, (61, 66, 248), p * 0.56)
            for i, (x, y, r) in enumerate(pos):
                x2, y2, _ = pos[(i + 1) % 10]
                a = p * smooth((age - 1.04 - i * 0.055) / 0.35)
                col = self.balls[i]
                for w, b in ((53, 0.06), (25, 0.15), (10, 0.79), (3, 1)):
                    c.drawLine(
                        x, y, x2, y2, brush(WHITE if w == 3 else col, a * b, w, True)
                    )
                for j in range(1, 16):
                    u = j / 16
                    xx = x + (x2 - x) * u
                    yy = y + (y2 - y) * u
                    star(c, xx, yy, (5 + 3 * sin(t * 9 + u * 18)) * a, WHITE, a)
                glow(c, x, y, 128, col, p * 0.45)
                star(c, x, y, 74 * p, WHITE, 0.84 * p)
            for p0, sz in [(0, 1), (3.98, 0.77)]:
                dt = age - p0
                if 0 < dt < 1.4:
                    f = dt / 1.4
                    a = (1 - f) ** 2
                    glow(c, 0, 0, 1020 * sz, (197, 158, 255), 0.77 * a)
                    for j in range(365):
                        u, w, energy, q, b = self.spark[j % len(self.spark)]
                        ang = j * 2.39996 + f * 0.32
                        d = sz * (94 + 1540 * energy * (1 - exp(-dt * 2.5)))
                        x = cos(ang) * d
                        y = sin(ang) * d
                        c.drawLine(
                            x,
                            y,
                            x * (1 + 0.13 * a),
                            y * (1 + 0.13 * a),
                            brush(self.balls[j % 10], a, 1 + b * 0.66, True),
                        )
                        if j % 8 == 1:
                            star(c, x, y, 15 * a, WHITE, a)
        for idx in range(lo, hi):
            self.shards(c, run.events[idx], t - self.timings[idx])
        now = self.positions(t)
        hist = [self.positions(t - j * 0.011) for j in range(23)]
        for i in reversed(range(len(now))):
            x, y, r = now[i]
            col = self.balls[i]
            pts = [s[i][:2] for s in hist if i < len(s)]
            if r < 0.5:
                continue
            if r > 0 and hypot(pts[-1][0] - x, pts[-1][1] - y) > 2:
                trail(c, pts, r, col)
        for i in reversed(range(len(now))):
            marble(c, *now[i], self.balls[i], flashes[i])
        c.restore()
        c.drawRect(sk.Rect.MakeXYWH(-540, -1010, 1080, 1920), self.mask)
        # Minimal, language-neutral live count with a miniature of the active gate.
        if k < N or age < 3.85:
            a = reset if reset else 1 - smooth((age - 2.95) / 0.46)
            c.save()
            c.translate(0, 551 + 35 * (1 - a))
            c.scale(1 + pop * 0.09, 1 + pop * 0.09)
            num = str(N - k).zfill(2)
            font = sk.Font(self.type, 76)
            w = font.measureText(num)
            c.translate(-w / 2 - 37, 0)
            c.drawString(num, 66, 25, font, brush(WHITE, a))
            c.translate(20, 0)
            c.drawArc(circle(22), time * 102 + 45, 286, False, brush(GOLD, a, 7))
            c.drawCircle(0, 0, 5.4, brush(GOLD, a))
            c.restore()
        c.restore()
        return self.raw
