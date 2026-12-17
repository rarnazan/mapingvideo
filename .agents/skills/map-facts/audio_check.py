"""Check a film's mix without ears: per-event levels, spectrograms and a speech test.

render() calls run() after encoding. It writes, next to the film:
  <name>-audio.json        per-event measurements, warnings, speech test
  <name>-spec-1..3.png     spectrograms (voice / effects / mix) with event marks
  <name>-closeups.png      one close-up per effect type
Nothing here changes the film; it only reports.
"""
import json, re, difflib
from pathlib import Path
import numpy as np, cv2, skia as sk

A = Path(__file__).parent / "assets"
NAMES = {"stamp": "damga", "fill": "boya", "line": "çizgi", "arrow": "ok", "ring": "halka", "cross": "✗",
         "year": "yıl", "remove": "kaldır", "scene": "sahne"}
COL = {"stamp": 0xFFFF5252, "fill": 0xFFFF9800, "line": 0xFFFFEB3B, "arrow": 0xFF40C4FF, "ring": 0xFFFFFFFF,
       "cross": 0xFFE040FB, "year": 0xFF69F0AE, "remove": 0xFF9E9E9E, "scene": 0xFF80CBC4}
TR = str.maketrans("İIŞĞÜÖÇÂ", "iışğüöçâ")


def db(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)


def events(m):
    if getattr(m, "flow", False):
        ev, last = [], {}
        for e in sorted(m.items.values(), key=lambda e: e["t0"]):
            if e["t0"] - last.get(e["do"], -9) < 0.15:
                continue
            last[e["do"]] = e["t0"]
            ev.append(dict(t=e["t0"], do=e["do"], text=e.get("text", "")))
            if e["t1"] < m.duration and not any(x["do"] == "remove" and abs(x["t"] - e["t1"]) < 0.05 for x in ev):
                ev.append(dict(t=e["t1"], do="remove", text=""))
        ev += [dict(t=t, do="year", text=str(y)) for t, y in m.yr]
    else:
        ev = [dict(t=float(t), do="scene", text=str(i + 1)) for i, t in enumerate(m.hits)]
    return sorted(ev, key=lambda e: e["t"])


def measure(ev, v, b, fx, sr):
    def band(x, lo, hi):
        F = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
        f = np.fft.rfftfreq(len(x), 1 / sr)
        return F[(f >= lo) & (f < hi)].sum() + 1e-12

    edges = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
    rows = []
    for e in ev:
        i = int(max(0, e["t"] - 0.03) * sr)
        w = slice(i, i + int((0.9 if e["do"] in ("line", "arrow") else 0.45) * sr))
        F, V, B = fx[w], v[w], b[w]
        if len(F) < 512:
            continue
        vdb = db(V)
        mask = 10 * np.log10(band(F, 1000, 4000) / band(V, 1000, 4000))
        fe = np.array([band(F, a, z) for a, z in zip(edges, edges[1:])])
        oe = np.array([band(V + B, a, z) for a, z in zip(edges, edges[1:])])
        top = fe >= fe.max() * 0.25
        snr = 10 * np.log10(fe[top].sum() / oe[top].sum())
        flags = []
        if vdb > -22 and mask > -3:
            flags.append("konuşma bandını örtüyor")
        if snr < -6 and e["do"] not in ("remove", "scene"):
            flags.append("zor duyulur")
        rows.append(dict(e, t=round(e["t"], 2), snr=round(float(snr), 1), fx=round(db(F), 1), voice=round(vdb, 1),
                         mask=round(float(mask), 1), flags=flags))
    return rows


def spec(x, sr, t0, t1, w, h, top=9000):
    a, z = int(max(0, t0) * sr), int(t1 * sr)
    x = x[a:z]
    hop, n = max(1, len(x) // w), 2048
    x = np.pad(x, (n, n))
    cols = [np.abs(np.fft.rfft(x[n + k * hop - n // 2: n + k * hop + n // 2] * np.hanning(n)))[: int(top / (sr / n))]
            for k in range(w)]
    S = np.clip((20 * np.log10(np.array(cols).T + 1e-6) + 30) / 70, 0, 1)[::-1]
    S = cv2.resize(S, (w, h), interpolation=cv2.INTER_AREA)
    return cv2.applyColorMap((S * 255).astype("u1"), cv2.COLORMAP_MAGMA)


def board(W, H, parts, marks, t0, t1, title, labels=True):
    face = sk.Typeface.MakeFromFile(str(A / "Inter-SemiBold.otf"))
    paint = lambda c: sk.Paint(Color=c, AntiAlias=True)
    surf = sk.Surface(W, H)
    c = surf.getCanvas()
    c.clear(0xFF0B1220)
    c.drawString(title, 20, 34, sk.Font(face, 24), paint(0xFFFFFFFF))
    y = 50
    for name, im in parts:
        c.drawImage(sk.Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGBA), colorType=sk.kRGBA_8888_ColorType), 110, y)
        c.drawString(name, 14, y + im.shape[0] / 2 + 6, sk.Font(face, 17), paint(0xFFCFD8DC))
        y += im.shape[0] + 8
    pw = parts[0][1].shape[1]
    X = lambda t: 110 + (t - t0) / (t1 - t0) * pw
    for k, e in enumerate(marks):
        if not t0 <= e["t"] <= t1:
            continue
        x = X(e["t"])
        c.drawLine(x, 50, x, y - 8, sk.Paint(Color=(COL[e["do"]] & 0xFFFFFF) | 0xAA000000, StrokeWidth=2))
        if labels:
            lab = NAMES[e["do"]] + (" " + e["text"] if e["text"] and e["do"] != "remove" else "")
            c.drawString(lab, x + 3, y + 14 + 18 * (k % 3), sk.Font(face, 15), paint(COL[e["do"]]))
    step = 5 if t1 - t0 > 20 else 1
    for s in range(int(t0) + 1, int(t1) + 1, step):
        c.drawString(f"{s}s", X(s) - 8, H - 8, sk.Font(face, 13), paint(0xFF90A4AE))
    return surf.makeImageSnapshot()


def speech(m, mixed, sr, voice):
    """Transcribe the voice alone and the mix; the mix should not lose words."""
    try:
        from faster_whisper import WhisperModel
    except Exception as e:
        return dict(skipped=f"faster_whisper yok: {e}")
    norm = lambda s: re.sub(r"[^\w\s]", " ", s.translate(TR).lower()).split()
    ref = norm(" ".join(s["line"] for s in m.j["scenes"]))
    try:
        mdl = WhisperModel("small", device="cpu", compute_type="int8")
    except Exception as e:
        return dict(skipped=f"model yüklenemedi: {e}")
    lang = "zh" if m.zh else (m.j.get("lang") or "en")
    out = {}
    for name, a in (("anlatım", voice), ("karışım", mixed)):
        a16 = a[:: sr // 16000].astype(np.float32)
        a16 = a16 / (np.abs(a16).max() + 1e-9) * 0.9
        seg, _ = mdl.transcribe(a16, language=lang, beam_size=1, vad_filter=False)
        w = norm(" ".join(s.text for s in seg))
        sm = difflib.SequenceMatcher(None, ref, w)
        ok = sum(x.size for x in sm.get_matching_blocks())
        out[name] = dict(oran=round(100 * ok / max(1, len(ref)), 1),
                         farklar=[" ".join(ref[a:b]) + " → " + " ".join(w[c:d])
                                  for op, a, b, c, d in sm.get_opcodes() if op != "equal"][:25])
    out["kayıp"] = round(out["anlatım"]["oran"] - out["karışım"]["oran"], 1)
    return out


def run(m, K, out, name="film", asr=True):
    out = Path(out)
    sr, v, b, fx = K["sr"], K["voice"], K["bed"], K["fx"]
    ev = events(m)
    rows = measure(ev, v, b, fx, sr)
    mixed = v + b + fx
    D = m.duration
    for k, (a, z) in enumerate([(0, D / 3 + 1), (D / 3, 2 * D / 3 + 1), (2 * D / 3, D)]):
        W = 1700
        parts = [("anlatım", spec(v, sr, a, z, W - 130, 120)), ("efekt", spec(fx, sr, a, z, W - 130, 120)),
                 ("karışım", spec(mixed, sr, a, z, W - 130, 150))]
        board(W, 544, parts, ev, a, z, f"Spektrogram {a:.0f}–{z:.0f} sn · üst: anlatım, orta: efektler, alt: hepsi (0–9 kHz)") \
            .save(str(out / f"{name}-spec-{k + 1}.png"), sk.kPNG)
    seen, tiles = set(), []
    for e in rows:
        if e["do"] in seen:
            continue
        seen.add(e["do"])
        a = max(0.0, e["t"] - 0.35)
        z = a + 1.6
        parts = [("anlatım", spec(v, sr, a, z, 420, 80)), ("efekt", spec(fx, sr, a, z, 420, 80)), ("karışım", spec(mixed, sr, a, z, 420, 100))]
        tiles.append(board(560, 374, parts, [e], a, z, f"{NAMES[e['do']]} @ {e['t']:.1f} sn · kendi bandında {e['snr']:+.0f} dB", labels=False))
    if tiles:
        cols = 4
        surf = sk.Surface(560 * cols, 374 * ((len(tiles) + cols - 1) // cols))
        c = surf.getCanvas()
        c.clear(0xFF0B1220)
        for i, t in enumerate(tiles):
            c.drawImage(t, (i % cols) * 560, (i // cols) * 374)
        surf.makeImageSnapshot().save(str(out / f"{name}-closeups.png"), sk.kPNG)
    report = dict(events=len(rows), flagged=[r for r in rows if r["flags"]], rows=rows)
    if asr:
        report["speech"] = speech(m, mixed, sr, v)
    warn = []
    if report["flagged"]:
        warn.append(f"{len(report['flagged'])} olay işaretli (ayrıntı: {name}-audio.json)")
    if asr and report["speech"].get("kayıp", 0) > 3:
        warn.append(f"karışım anlatıma göre %{report['speech']['kayıp']} kelime kaybediyor")
    report["warnings"] = warn
    (out / f"{name}-audio.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    summary = dict(audio_events=len(rows), audio_flagged=len(report["flagged"]), audio_warnings=warn)
    if asr and "kayıp" in report.get("speech", {}):
        summary.update(speech_voice=report["speech"]["anlatım"]["oran"], speech_mix=report["speech"]["karışım"]["oran"])
    print("audio check", summary, flush=True)
    return summary
