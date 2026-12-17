"""Original, sample-free toy piano, plucked bass and tuned metal. Time in seconds."""

import wave
import numpy as np

SR = 48000


def music(path, duration, starts, lines, arrangement="light"):
    n = round(SR * duration)
    buf = np.zeros((n, 2), dtype=np.float32)

    def strike(at, key, len_s, amp, voice="felt", pan=0):
        start = round(SR * at)
        size = min(round(len_s * SR), n - start)
        if size < 1 or start < 0:
            return
        t = np.arange(size) / SR
        f = 440 * 2 ** ((key - 69) / 12)
        q = 2 * np.pi * f * t
        if voice == "bell":
            sig = sum(
                g * np.exp(-t * tau) * np.sin(q * h)
                for h, g, tau in [
                    (1, 1, 3.8),
                    (1.005, 0.42, 4.6),
                    (2.64, 0.34, 6.8),
                    (4.36, 0.12, 16),
                    (5.07, 0.08, 18),
                ]
            )
            sig *= 1 - np.exp(-3000 * t)
        elif voice == "pluck":
            sig = (
                (
                    np.sin(q + 0.8 * np.exp(-18 * t))
                    + np.sin(q * 2.002) * 0.45 * np.exp(-9 * t)
                    + np.sin(q * 3.04) * 0.24 * np.exp(-20 * t)
                )
                * np.exp(-5.1 * t)
                * (1 - np.exp(-500 * t))
            )
        else:
            sig = (
                (
                    0.68 * np.sin(q)
                    + 0.32 * np.sin(q * 1.002)
                    + 0.37 * np.sin(q * 2.002) * np.exp(-5 * t)
                    + 0.18 * np.sin(q * 3.015) * np.exp(-9 * t)
                )
                * np.exp(-2.95 * t / max(1, len_s * 0.68))
                * (1 - np.exp(-130 * t))
            )
        sig *= np.minimum(1, (size - np.arange(size)) / (0.05 * SR))
        buf[start : start + size] += np.float32(amp * sig[:, None]) * np.array(
            [1 - pan, 1 + pan]
        )

    a, b, c, d = starts
    # The first four notes return outside, twice as fast. Leave the confession exposed.
    for base, key in [
        (a + 0.24, 48),
        (a + 3, 45),
        (a + 6.5, 50),
        (a + 9, 43),
        (b + 0.13, 48),
        (b + 4.35, 43),
        (b + 7.13, 45),
    ]:
        strike(base, key, 0.77, 0.053, "pluck", -0.11)
        for j, k in enumerate([19, 24, 28]):
            strike(
                base + 0.12 + j * 0.132, key + k, 0.60, 0.015, "pluck", j * 0.18 - 0.25
            )
    for base, notes in [
        (b + 9.68, [41, 57, 60, 67]),
        (b + 12.15, [40, 55, 59, 64]),
        (c + 0.12, [38, 57, 60, 65]),
        (c + 3.36, [43, 53, 59, 62]),
        (c + 6.06, [45, 55, 60, 64]),
        (c + 11.36, [41, 57, 60, 69]),
        (c + 13.18, [43, 55, 62, 65]),
    ]:
        for j, k in enumerate(notes):
            strike(
                base + 0.061 * j, k, 2.4, 0.022 if j else 0.038, "felt", j * 0.09 - 0.13
            )
    for i, base in enumerate([48, 45, 41, 43, 48, 45, 41, 43, 48, 41, 43, 48]):
        start = d + 0.05 + i * 1.22
        strike(start, base, 0.83, 0.052, "pluck", -0.15)
        for j, key in enumerate(
            [(64, 67, 72), (64, 69, 72), (65, 69, 72), (62, 67, 71)][
                [0, 1, 2, 3, 0, 1, 2, 3, 0, 2, 3, 0][i]
            ]
        ):
            strike(start + 0.277 + j * 0.025, key, 1.3, 0.014, "felt", j * 0.12 - 0.2)
        if 5 <= i < 10:
            strike(start + 0.61, base + 7, 0.6, 0.035, "pluck", 0.07)
    for delta, k in [
        (0.09, 76),
        (0.4, 79),
        (0.7, 84),
        (1.01, 83),
        (8.33, 76),
        (8.64, 79),
        (8.94, 84),
        (9.24, 83),
        (11.95, 79),
        (12.3, 76),
        (14.16, 72),
        (14.22, 79),
        (14.31, 84),
    ]:
        strike(d + delta, k, 1.28, 0.018, "felt", 0.18)
    # Duck the accompanying instruments with a short, soft knee around each utterance.
    envelope = np.ones(n, dtype="f4")
    for row in lines:
        i = max(0, round(SR * (row["at"][0] - 0.2)))
        j = min(n, round(SR * (row["end"] + 0.26)))
        t = np.arange(i, j) / SR
        p = np.clip(
            np.minimum((t - row["at"][0] + 0.2) / 0.19, (row["end"] + 0.26 - t) / 0.26),
            0,
            1,
        )
        envelope[i:j] = np.minimum(envelope[i:j], 1 - 0.62 * p * p * (3 - 2 * p))
    buf *= envelope[:, None]
    if arrangement == "receipt":
        strike(0.034, 88, 1.4, 0.11, "bell", -0.07)
        strike(c + 0.115, 92, 0.88, 0.064, "bell", 0.065)
        strike(c + 0.258, 92, 0.9, 0.038, "bell", 0.065)
        strike(d + 7.18, 88, 0.48, 0.015, "bell", -0.1)
        strike(d + 7.45, 92, 0.56, 0.017, "bell", 0.1)
    for seconds, g in [(0.078, 0.08), (0.153, 0.055), (0.218, 0.034)]:
        off = int(seconds * SR)
        buf[off:] += g * buf[:-off, ::-1]
    k = int(SR * 0.38)
    buf[-k:] *= np.cos(np.linspace(0, np.pi / 2, k))[:, None] ** 2
    with wave.open(str(path), "wb") as w:
        w.setparams((2, 2, SR, 0, "NONE", "not compressed"))
        w.writeframes((np.clip(buf, -1, 1) * 32766).astype("<i2").tobytes())
