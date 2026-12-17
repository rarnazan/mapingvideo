import numpy as np, subprocess as sp, math

sr = 48000


def mix(m, path, keep=None):
    rng = np.random.default_rng(111)
    N = round(m.duration * sr)
    voice = np.frombuffer(
        sp.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(m.voice),
                "-ar",
                str(sr),
                "-ac",
                "1",
                "-af",
                "highpass=f=78,acompressor=threshold=0.11:ratio=2:attack=8:release=90",
                "-f",
                "f32le",
                "-",
            ]
        ),
        np.float32,
    )
    v = np.zeros(N)
    v[: min(len(voice), N)] = voice[:N]
    v *= 0.121 / max(np.mean(v * v) ** 0.5, 0.001)
    bed = np.zeros((N, 2))
    fx = np.zeros_like(bed)

    def note(pos, d, hz, amp, kind=0, pan=0):
        i = max(0, round(sr * pos))
        n = min(N - i, int(d * sr))
        if n <= 0:
            return
        t = np.arange(n) / sr
        u = t / d
        p = t * math.tau * hz
        env = np.minimum(t / 0.009, 1) * np.minimum((d - t) * 30, 1)
        z = np.sin(p)
        if kind == 0:
            z = (np.sin(p) + 0.45 * np.sin(p * 1.003) + 0.18 * np.sin(2 * p)) * np.sin(
                np.pi * u
            ) ** 0.72
        if kind == 1:
            z = (
                np.sin(p) + 0.37 * np.sin(2.008 * p) + 0.18 * np.sin(3.02 * p)
            ) * np.exp(-u * 5)
        if kind == 2:
            z = np.sin(p + 17 * (1 - np.exp(-52 * t))) * np.exp(-u * 6)
        if kind == 3:
            z = (
                np.convolve(rng.normal(size=n), np.ones(23) / 5, "same")
                * np.sin(np.pi * u) ** 3
            )
        if kind == 4:
            z = (rng.normal(size=n) * 0.38 + z) * np.exp(-11 * u)
        dst = bed if kind < 2 else fx
        dst[i : i + n] += amp * (env * z)[:, None] * np.array([1 - pan, 1 + pan])

    def f(n):
        return 440 * 2 ** ((n - 69) / 12)

    chords = [
        [38, 50, 57, 60, 65, 76],
        [34, 46, 53, 60, 62, 69],
        [41, 48, 57, 64, 67, 72],
        [36, 48, 55, 62, 64, 67],
    ]
    beat = 0.5
    for j, pos in enumerate(np.arange(0, m.duration, 4 * beat)):
        ch = chords[j % 4]
        for i, num in enumerate(ch[:5]):
            note(pos, 2.46, f(num), 0.017 if i == 0 else 0.0065, 0, 0.31 * (-1) ** i)
        for i, step in enumerate([0, 0.75, 1.5]):
            n = ch[[3, 4, 5, 4][(i + j) % 4]]
            note(pos + step, 1.15, f(n), 0.022, 1, 0.45 * sin(j + i))
            note(pos + step + 0.29, 0.6, f(n), 0.005, 1, -0.5)
        for off in [0, 1]:
            note(pos + off, 0.28, 51, 0.052, 2)
            note(pos + off + 0.5, 0.11, 2300, 0.019, 4, 0.4)
    for i, p in enumerate(m.hits):
        note(p + 0.035, 0.22, [230, 410, 335, 518][i % 4], 0.088, 2, 0.21 * (-1) ** i)
    for p in m.whoosh:
        note(p - 0.25, 0.54, 0, 0.039, 3)
    if getattr(m, "flow", False) and m.j.get("sfx", True):
        flow_sfx(m, fx, N, rng)
    if hasattr(m, "e"):
        for pos in np.arange(m.e[14], m.e[22], 0.5):
            note(pos, 0.098, 1280, 0.122, 4)
        for i, num in enumerate([74, 81, 86, 90, 93]):
            note(m.e[22] + i * 0.088, 2, f(num), 0.068, 1, 0.4 * sin(i))
        for i, num in enumerate([81, 76, 74]):
            note(m.e[30] + 0.28 * i, 1.46, f(num), 0.048, 1)
    lev = np.sqrt(np.mean(v[: N // 960 * 960].reshape(-1, 960) ** 2, axis=1))
    duck = np.interp(
        np.arange(N),
        np.arange(len(lev)) * 960,
        np.convolve(np.clip(lev * 12, 0, 1), np.ones(14) / 14, "same"),
    )
    fx = fx * float(m.j.get("sfx_gain", 1.0)) if hasattr(m, "j") else fx   # story "sfx_gain": effects volume, 1 = default
    y = bed * (1.1 - 0.46 * duck[:, None]) + fx + v[:, None]
    if keep is not None:                         # stems for checking the mix without ears
        keep.update(voice=v, bed=(bed * (1.1 - 0.46 * duck[:, None])).mean(1), fx=fx.mean(1), sr=sr)
    y[-19200:] *= np.linspace(1, 0, 19200)[:, None]
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "f32le",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-i",
            "-",
            "-af",
            "loudnorm=I=-15:TP=-1.6:LRA=8",
            "-ar",
            "48000",
            str(path),
        ],
        input=y.astype("f").tobytes(),
        check=True,
    )


def flow_sfx(m, fx, N, rng):
    """Sounds for flow-mode beats: each map event gets its own small, dry effect."""
    def put(pos, z, amp, pan=0.0):
        i = max(0, round(sr * pos))
        n = min(N - i, len(z))
        if n > 0:
            fx[i : i + n] += amp * z[:n, None] * np.array([1 - pan, 1 + pan])

    def t_(d):
        return np.arange(int(d * sr)) / sr

    def noise(d, lo=0, hi=0):
        """White noise band-passed in the frequency domain (lo..hi Hz)."""
        n = int(d * sr)
        F = np.fft.rfft(rng.normal(size=n))
        f = np.fft.rfftfreq(n, 1 / sr)
        F[(f < lo) | ((f > hi) if hi else False)] = 0
        z = np.fft.irfft(F, n)
        return z / (np.abs(z).max() + 1e-9)

    def stamp():
        t = t_(0.42)
        body = np.sin(math.tau * (62 * t + 70 * (1 - np.exp(-28 * t)) / 28)) * np.exp(-t * 11)
        slap = noise(0.42, 900) * np.exp(-t * 55)
        return 1.0 * body + 0.55 * slap

    def bloom():
        t = t_(0.6)
        sw = noise(0.6, 200, 900) * np.sin(np.pi * np.minimum(t / 0.6, 1)) ** 2   # below the voice's presence band
        bell = (np.sin(math.tau * 523 * t) + 0.4 * np.sin(math.tau * 1046 * t)) * np.exp(-t * 7)
        return 0.7 * sw + 0.4 * bell

    def scratch(d):
        """A pen on paper: short strokes of high, narrow noise, above most of the voice."""
        t = t_(d)
        z = noise(d, 4500, 11000)
        gate = np.zeros_like(t)
        k = 0.0
        while k < d:
            ln = rng.uniform(0.05, 0.11)
            m_ = (t >= k) & (t < k + ln)
            gate[m_] = np.sin(np.pi * (t[m_] - k) / ln) * rng.uniform(0.6, 1)
            k += ln + rng.uniform(0.02, 0.05)
        return z * gate * np.minimum((d - t) / 0.08, 1)

    def whoosh(d):
        t = t_(d)
        return noise(d, 90, 700) * np.sin(np.pi * t / d) ** 3

    def tick(hz=1900, d=0.07):
        t = t_(d)
        return np.sin(math.tau * hz * t) * np.exp(-t * 70) + 0.3 * noise(d, 3000) * np.exp(-t * 120)

    def thump(hz=120, d=0.22):
        t = t_(d)
        return np.sin(math.tau * hz * t * (1 + 0.6 * np.exp(-t * 30))) * np.exp(-t * 16)

    def ding():
        """Year marker: a wood-block tock under the voice and a sparkle above it."""
        t = t_(0.7)
        tock = np.sin(math.tau * 720 * t) * np.exp(-t * 38)
        spark = noise(0.7, 6000, 12000) * np.exp(-t * 9) * 0.5 + np.sin(math.tau * 5274 * t) * np.exp(-t * 8) * 0.35
        return tock + spark

    k, last = 0, {}
    for e in sorted(m.items.values(), key=lambda e: e["t0"]):
        p, do, pan = e["t0"], e["do"], 0.25 * (-1) ** k
        k += 1
        if p - last.get(do, -9) < 0.15:          # beats on the same word sound once
            continue
        last[do] = p
        if do == "stamp":
            put(p, stamp(), 0.20, pan)
        elif do == "fill":
            put(p - 0.08, bloom(), 0.16, pan)
        elif do == "line":
            put(p, scratch(min(1.0, max(0.4, e.get("dur", 0.9)))), 0.19, pan)
        elif do == "arrow":
            put(p - 0.1, whoosh(max(0.5, e.get("dur", 0.9)) + 0.2), 0.3, pan)
            put(p + e.get("dur", 0.9), thump(180, 0.15), 0.16, pan)
        elif do == "ring":
            put(p + 0.2, scratch(0.55), 0.12, pan)      # just after the word it marks
        elif do == "cross":
            put(p, tick(5200, 0.05), 0.16, pan)
            put(p + 0.13, tick(4600, 0.05), 0.16, pan)
            put(p + 0.02, thump(), 0.16, pan)
        if e["t1"] < m.duration:
            put(e["t1"] - 0.05, whoosh(0.35)[::-1], 0.035, -pan)
    for i, (p, _) in enumerate(m.yr):
        put(p, ding(), 0.2)


from math import sin
