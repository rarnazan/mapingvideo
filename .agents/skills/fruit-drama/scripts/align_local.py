"""No-model fallback: split actual audio at low-energy pauses near the planned turns.
This estimates timing, not what was said. Always flag results for a human check.
"""

import numpy as np
from captions import words, load_audio, distribute


def energy_align(path, lines):
    audio = load_audio(path)
    x = audio[: len(audio) // 320 * 320].reshape(-1, 320)
    rms = np.sqrt(np.mean(x * x, axis=1))
    db = 20 * np.log10(rms + 1e-8)
    high = np.percentile(db, 95)
    low = np.percentile(db, 20)
    threshold = max(high - 18, min(high - 9, low + 9))
    if high < -48 or high - low < 6:
        raise ValueError("No separable dialogue: check " + path.name)
    active = np.convolve((db > threshold).astype(float), np.ones(6) / 6, "same") > 0.4
    voiced = np.flatnonzero(active)
    if len(voiced) < 65:
        raise ValueError("No sustained speech in " + path.name)
    chunks = np.split(voiced, np.flatnonzero(np.diff(voiced) >= 7) + 1)
    segs = [(s[0] * 0.02, s[-1] * 0.02 + 0.02) for s in chunks if len(s) >= 6]
    if not segs:
        raise ValueError("Cannot find speech: " + path.name)
    a, b = segs[0][0], segs[-1][1]
    # Assign boundaries jointly: pauses win, short interjections cannot consume the whole shot.
    edges = np.arange(0, len(db)) * 0.02
    target = np.array([l["t"] for l in lines] + [b])
    target[0] = a
    opts = (
        [[a]]
        + [
            [float(t) for t in edges if abs(t - u) < 2.4 and a + 0.15 < t < b - 0.15]
            for u in target[1:-1]
        ]
        + [[b]]
    )
    dp = {a: (0, [])}
    sm = np.convolve(active.astype(float), np.ones(10) / 10, "same")
    for i, choices in enumerate(opts[1:]):
        new = {}
        nwords = len(words(lines[i]["en"]))
        for t in choices:
            penalty = (
                1.9 * sm[min(round(t * 50), len(sm) - 1)]
                + 0.6 * (t - target[i + 1]) ** 2
            )
            cand = [
                (cost + penalty + 0.04 * (t - s - nwords * 0.32) ** 2, chain + [s])
                for s, (cost, chain) in dp.items()
                if t - s > max(0.24, nwords * 0.115)
            ]
            if cand:
                new[t] = min(cand)
        dp = new
    if b not in dp:
        raise ValueError("Ambiguous pauses in " + path.name + "; supply timing.json.")
    bounds = dp[b][1] + [b]
    rows = []
    for i, l in enumerate(lines):
        ws = words(l["en"])
        v = voiced[(voiced >= bounds[i] * 50) & (voiced < bounds[i + 1] * 50)]
        if len(v) < len(ws) * 3:
            raise ValueError("Short turn; check " + l["en"])
        lengths = np.array([max(2, len(w)) ** 0.7 for w in ws])
        q = np.cumsum(np.r_[0, lengths[:-1]]) / lengths.sum()
        pos = np.quantile(v, q) * 0.02
        end = min(bounds[i + 1], v[-1] * 0.02 + 0.18, 15.0)
        rows.append(
            dict(**l, at=distribute(pos, float(pos[0]), end), end=round(float(end), 3))
        )
    return rows, {"method": "energy only", "needs_review": True}
