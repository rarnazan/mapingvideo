"""Original small ensemble and foley, built at 48 kHz. No samples required."""

import numpy as np, subprocess, math, wave, json
from pathlib import Path

RATE = 48000
TAU = np.pi * 2


def mix(voice, out, seconds, when, tempo=1, lead=0.11, custom=None):
    n = round(seconds * RATE)
    rng = np.random.default_rng(72)
    x = np.zeros((n, 2))
    mus = np.zeros_like(x)

    def add(pos, y, gain=0.1, pan=0, bed=False):
        i = max(0, round(pos * RATE))
        q = min(n - i, len(y))
        if q <= 0:
            return
        (mus if bed else x)[i : i + q] += gain * y[:q, None] * np.sqrt([1 - pan, 1 + pan])

    def lin(d):
        return np.arange(int(d * RATE)) / RATE

    def bell(pos, f, g=0.046, d=0.6, pan=0, bed=False):
        t = lin(d)
        env = np.minimum(1, t / 0.003) * np.exp(-t * 6 / d)
        y = (
            np.sin(TAU * t * f)
            + 0.29 * np.sin(TAU * t * f * 2.011)
            + 0.114 * np.sin(TAU * t * f * 4.01)
        ) * env
        add(pos, y, g, pan, bed)

    def boing(pos, f, k, g, d, pan=0):
        t = lin(d)
        p = TAU * (k * t + (f - k) * d / 6 * (1 - np.exp(-6 * t / d)))
        add(pos, np.sin(p) * np.minimum(1, t / 0.004) * np.exp(-t * 4 / d), g, pan)

    def noise(pos, d, gain, w=16, pan=0, bed=False):
        t = lin(d)
        v = rng.normal(size=len(t))
        v = np.convolve(v, np.ones(w) / (w**0.5), "same")
        add(pos, v * np.sin(np.pi * t / d) ** 2, gain, pan, bed)

    def click(t, sc):
        for j, s in enumerate([-0.051, 0, 0.026]):
            noise(t + s, 0.028, 0.051 + j * 0.011, 6, sc * 0.36)
            bell(t + s, [997, 1790, 2573][j] * (1 + 0.08 * sc), 0.065, 0.062 + 0.041 * j, sc * 0.36)
        boing(t, 331, 112, 0.127, 0.18)
        noise(t - 0.247, 0.19, 0.014, 26, sc * 0.28)

    # Pizzicato bass & celeste, a 4-bar question with a spare turnaround
    div = 60 / 116
    toHz = lambda p: 440 * 2 ** ((p - 69) / 12)
    chords = [
        [50, 57, 62, 65, 69, 76],
        [43, 55, 59, 62, 65, 69],
        [48, 55, 60, 64, 67, 74],
        [45, 52, 57, 61, 64, 67],
    ]
    for j in range(int(seconds / div) + 1):
        pos = j * div + 0.04
        ch = chords[(j // 4) % 4]
        b = j % 4
        if not custom and any(
            when(a) < pos < when(c) for a, c in [(2.78, 4.88), (7.52, 8.46), (42.36, 47.3)]
        ):
            continue
        if b in (0, 2):
            f = toHz(ch[0] + (-12 if b == 0 else -5))
            bell(pos, f, 0.036, 0.75, 0.06, True)
            bell(pos, f * 2, 0.012, 0.4, -0.2, True)
        if b in (1, 3):
            for k, p in enumerate(ch[1:5]):
                bell(pos + 0.009 * k, toHz(p), 0.011, 0.246, 0.48 * (-1) ** k, True)
        if (j // 8) % 2 == 0:
            bell(
                pos + div * 0.52,
                toHz(ch[2 + [0, 2, 3, 1, 0, 2, 1, 3][j % 8]] + 12),
                0.011,
                0.42,
                -0.37,
                True,
            )
        noise(pos + div * 0.52, 0.073, 0.0043, 3, -0.44, True)
        if b == 3:
            noise(pos + 0.033, 0.061, 0.0064, 9, 0.55, True)
    noise(-0.011, seconds, 0.002, 60, 0.08, True)
    if not custom:
        boing(when(0.19), 375, 887, 0.065, 0.276, 0.35)
        bell(when(1.54), 1280, 0.058, 0.57, 0.36)
        bell(when(1.63), 1793, 0.049, 0.45, 0.27)
        boing(when(2.86), 770, 228, 0.082, 0.34)
        noise(when(2.67), 0.207, 0.028, 23)
        click(when(5.98), 0.23)
        click(when(8.21), -1)
        bell(when(8.5), 731, 0.048, 0.41, -0.3)
        bell(when(8.658), 1014, 0.04, 0.464, -0.27)
        for t, d in [
            (1.14, 0.34),
            (6.52, 0.47),
            (9.56, 0.759),
            (10.68, 0.965),
            (12.62, 0.4),
            (18.25, 0.24),
            (20.74, 0.384),
            (24.73, 0.46),
            (27.59, 0.31),
            (32.19, 0.361),
            (36.15, 0.46),
            (39.64, 0.295),
            (43.24, 0.312),
            (44.04, 0.77),
        ]:
            noise(when(t), d, 0.02, 42, math.sin(t) * 0.46)
        for t, f in [
            (11.718, 983),
            (13.942, 620),
            (14.28, 798),
            (14.72, 996),
            (16.847, 1427),
            (18.98, 1321),
            (19.64, 1047),
            (20.25, 1320),
            (31.83, 978),
            (33.6, 884),
            (35.11, 761),
            (35.25, 1139),
            (38.79, 1182),
            (39, 1579),
        ]:
            bell(when(t), f, 0.037, 0.44, 0.36 * math.cos(t))
        noise(when(20.97), 4.03, 0.0125, 91)
        boing(when(21.65), 149, 65, 0.029, 3.41)
        noise(when(17.38), 0.405, 0.009, 3)
        for j in range(7):
            boing(
                when(25.55 + j * 0.397), 433 + 47 * j, 940 + 69 * j, 0.032, 0.131, (-1) ** j * 0.32
            )
        for j in range(4):
            boing(when(32.625 + j * 0.113), 330 - 23 * j, 99, 0.061, 0.19)
        noise(when(37.26), 1.471, 0.008, 9)
        boing(when(42.074), 377, 916, 0.043, 0.335)
        bell(when(43.53), 1236, 0.046, 0.664)
        boing(when(45.882), 681, 129, 0.09, 0.453)
        for j, p in enumerate([48, 55, 60, 64, 71, 74]):
            bell(when(46.203 + j * 0.045), toHz(p), 0.055, 0.76, (-1) ** j * 0.32)
    else:
        for j, t in enumerate(custom):
            noise(max(0, t - 0.12), 0.237, 0.012, 30)
            bell(t, [732, 979, 1100, 880][j % 4], 0.026, 0.301)
    # Target consistent dialogue level; duck the bed on voiced 40 ms blocks.
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(voice),
        "-af",
        f"highpass=f=73,atempo={tempo},acompressor=threshold=0.11:ratio=2.2:attack=9:release=95,loudnorm=I=-16:TP=-2:LRA=7",
        "-ac",
        "1",
        "-ar",
        str(RATE),
        "-f",
        "f32le",
        "-",
    ]
    dry = np.frombuffer(subprocess.check_output(cmd), np.float32)
    start = round(lead * RATE)
    v = np.zeros(n)
    v[start : start + len(dry)] = dry[: n - start]
    level = np.sqrt(np.mean(np.pad(v * v, (0, 1920 - n % 1920)).reshape(-1, 1920), axis=1))
    duck = np.interp(
        np.arange(n),
        np.arange(len(level)) * 1920,
        np.clip(1 - np.convolve(level, np.ones(7) / 7, "same") * 7, 0.4, 1),
    )
    x += v[:, None] + mus * duck[:, None]
    x[-7200:] *= np.linspace(1, 0, 7200)[:, None]
    x *= min(1, 0.927 / np.max(abs(x)))
    pcm = (np.clip(x, -0.998, 0.998) * 32767).astype("<i2")
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
