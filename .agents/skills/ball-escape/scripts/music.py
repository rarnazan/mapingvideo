"""All voices begin as oscillators and seeded noise; no sample library."""

import wave
from math import pi, tau, cos, sin
import numpy as np
from physics import END, DURATION

SR = 48000
SCORES = {
    "twinkle": "60 60 67 67 69 69 67 65 65 64 64 62 62 60 67 67 65 65 64 64 62 67 67 65 65 64 64 62 60 60 67 67 69 69 67 65 65 64 64 62 62 60",
    "joy": "64 64 65 67 67 65 64 62 60 60 62 64 64 62 62 64 64 65 67 67 65 64 62 60 60 62 64 62 60 60",
    "frere": "60 62 64 60 60 62 64 60 64 65 67 64 65 67 67 69 67 65 64 60 67 69 67 65 64 60 60 55 60 60 55 60",
}


def notes(name):
    seq = [int(n) for n in SCORES.get(name, name.replace(",", " ")).split()]
    if not seq or min(seq) < 42 or max(seq) > 83:
        raise ValueError("Use MIDI numbers 42 through 83")
    return seq


def phase(n, t):
    return t * tau * 440 * (2 ** ((n - 69) / 12))


def synth(run, seed, melody, path):
    rng = np.random.default_rng(seed % 2**32)
    song = notes(melody)
    buf = np.zeros((SR * DURATION, 2), np.float64)

    def add(time, data, pan=0):
        i = round(SR * time)
        j = min(i + len(data), len(buf))
        if j <= i:
            return
        angle = pi * (1 + min(0.87, max(-0.87, pan))) * 0.25
        buf[i:j, 0] += cos(angle) * data[: j - i]
        buf[i:j, 1] += sin(angle) * data[: j - i]

    def grid(length):
        return np.arange(round(SR * length)) / SR

    def chime(time, key, amp, pan, decay):
        t = grid(6 * decay)
        z = phase(key, t)
        # Tap a pair of slightly detuned tines plus a hollow wood resonator.
        body = np.sin(z + 0.29 * np.exp(-36 * t) * np.sin(z * 2.002)) + 0.21 * np.sin(
            z * 1.0021
        )
        body += 0.33 * np.sin(z * 2.006) * np.exp(-6 * t) + 0.175 * np.sin(
            3.985 * z
        ) * np.exp(-15 * t)
        add(time, amp * body * np.exp(-t / decay) * (1 - np.exp(-t * 990)), pan)

    def pluck(time, key, amp):
        t = grid(1.58)
        ph = phase(key, t)
        add(
            time,
            amp
            * (np.sin(ph) + 0.29 * np.sin(2 * ph) + 0.08 * np.sin(4 * ph))
            * np.exp(-t * 3.6)
            * (1 - np.exp(-t * 80)),
        )

    def marble(time, key, amp, pan):
        t = grid(0.139)
        z = phase(key, t)
        s = (
            np.sin(z + 0.74 * (1 - np.exp(-320 * t))) + 0.33 * np.sin(2.07 * z)
        ) * np.exp(-53 * t)
        s += rng.normal(0, 0.119, len(t)) * np.exp(-326 * t)
        add(time, amp * s * (1 - np.exp(-t * 3800)), pan)

    def bloom(time, power, pan):
        t = grid(0.42)
        low = np.sin(tau * (82 * t + 2.04 * (1 - np.exp(-t * 53)))) * np.exp(-t * 17)
        hiss = rng.normal(0, 1, len(t))
        hiss = np.diff(hiss, prepend=0) * 0.067
        add(
            time,
            power * (low + hiss * np.exp(-t * 12)) * (1 - np.exp(-t * 680)),
            pan * 0.42,
        )

    n = 0
    next_note = -1
    key = song[0]
    last = -1
    chord = 48
    for tick, kind, x, y, i, k, v in run.events:
        t = tick / run.rate
        pan = 0.66 * x / 420
        if kind in ("pair", "wall", "pass"):
            # Rapid rebounds become quieter upper-voice taps, never dropped.
            if t >= next_note:
                key = song[n % len(song)]
                n += 1
                next_note = t + 0.26 - 0.103 * (k / 100) ** 1.5
                chime(t, key + 5, 0.415, pan * 0.62, 0.285 if k < 8 else 0.175)
                if n % 2 == 1:
                    chord = {0: 48, 2: 43, 4: 48, 5: 41, 7: 43, 9: 41, 11: 43}.get(
                        key % 12, key - 12
                    )
                    pluck(t, chord + 5, 0.203)
                if k > 25 and n % 4 == 1:
                    chime(t, key + 17, 0.063, -pan, 0.24)
            marble(
                t,
                key + 5 + (12 if i % 2 else 0),
                (0.093 if t - last > 0.055 else 0.048)
                * (0.55 + 0.45 * min(v / 850, 1)),
                pan,
            )
            last = t
        if kind in ("pass", "crack"):
            bloom(t, 0.168 if kind == "pass" else 0.226, pan)
            chime(t, key + 17, 0.062, -pan, 0.102)
        if kind == "birth":
            for j, step in enumerate((0, 7, 12)):
                chime(t + j * 0.042, chord + 17 + step, 0.098, pan, 0.125)

    # Two post-release gestures: the constellation and its collapse.
    def rise(start, duration, gain):
        t = grid(duration)
        p = t / duration
        noise = np.convolve(rng.normal(0, 1, len(t)), np.ones(30) / 5.5, "same")
        add(
            start,
            gain
            * (noise * 0.24 + np.sin(tau * (102 * t + 237 * p**3)) * 0.43)
            * p**2
            * np.minimum(1, (duration - t) * 75),
        )

    rise(END - 0.74, 0.74, 0.23)
    bloom(END, 0.66, 0)
    pluck(END, 41, 0.48)
    for j, d in enumerate([0, 7, 12, 16, 19, 24, 26, 28, 31, 36]):
        chime(END + 0.04 + 0.144 * j, 53 + d, 0.232, -0.6 * cos(j * 2.3), 0.36)
    for j, d in enumerate([0, 7, 12, 16, 19]):
        chime(END + 1.56 + j * 0.042, 53 + d, 0.206, (-1) ** j * 0.36, 0.51)
    pluck(END + 1.56, 41, 0.38)
    rise(END + 2.75, 1.25, 0.32)
    bloom(END + 4, 0.58, 0)
    for j, d in enumerate([0, 12, 19, 24]):
        chime(END + 4 + j * 0.052, 53 + d, 0.194, 0.42 * cos(j * pi), 0.27)
    for delay, level in [
        (0.079, 0.123),
        (0.157, 0.097),
        (0.273, 0.065),
        (0.38, 0.043),
        (0.57, 0.031),
    ]:
        m = int(SR * delay)
        buf[m:] += level * buf[:-m, ::-1]
    buf[-13000:] *= np.linspace(1, 0, 13000)[:, None]
    buf = 0.84 * np.tanh(buf * 1.16)
    with wave.open(str(path), "wb") as f:
        f.setparams((2, 2, SR, 0, "NONE", "NONE"))
        f.writeframes((buf * 32767).astype("<i2").tobytes())
    return n
