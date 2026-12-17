"""Check a flow-mode mix without ears: stems, per-beat levels, spectrograms."""
import sys, json, numpy as np, cv2, skia as sk
sys.path.insert(0, '/home/user/viral-shorts-kit/.agents/skills/map-facts')
from story_draw import Story
from sound import mix
from pathlib import Path
story, out = sys.argv[1], Path(sys.argv[2])
j = json.load(open(story))
m = Story(j, 360, 'tr-TR-AhmetNeural')
K = {}
mix(m, out / 'mix.wav', K)
sr, v, b, fx = K['sr'], K['voice'], K['bed'], K['fx']
np.save(out / 'voice.npy', v.astype('f4'))
db = lambda x: 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)
NAMES = {'stamp': 'damga', 'fill': 'boya', 'line': 'çizgi', 'arrow': 'ok', 'ring': 'halka', 'cross': '✗', 'year': 'yıl', 'remove': 'kaldır'}
ev, last = [], {}
for e in sorted(m.items.values(), key=lambda e: e['t0']):
    if e['t0'] - last.get(e['do'], -9) < 0.15:
        continue
    last[e['do']] = e['t0']
    ev.append(dict(t=e['t0'], do=e['do'], text=e.get('text', '')))
    if e['t1'] < m.duration and not any(x['do'] == 'remove' and abs(x['t'] - e['t1']) < 0.05 for x in ev):
        ev.append(dict(t=e['t1'], do='remove', text=''))
ev += [dict(t=t, do='year', text=str(y)) for t, y in m.yr]
ev.sort(key=lambda e: e['t'])

def band(x, lo, hi):
    F = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / sr)
    return F[(f >= lo) & (f < hi)].sum() + 1e-12, F.sum() + 1e-12

rows = []
for e in ev:
    i = int(max(0, e['t'] - 0.03) * sr); w = slice(i, i + int((0.9 if e['do'] in ('line', 'arrow') else 0.45) * sr))
    F, V, Bd = fx[w], v[w], b[w]
    fdb, vdb = db(F), db(V)
    sb_f, tot_f = band(F, 1000, 4000); sb_v, _ = band(V, 1000, 4000)
    hf = band(F, 6000, 24000)[0] / tot_f
    mask = 10 * np.log10(sb_f / sb_v)
    # audibility: in the octave bands that hold most of the effect, effect vs everything else
    edges = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
    fe = np.array([band(F, a, z)[0] for a, z in zip(edges, edges[1:])])
    oe = np.array([band(V + Bd, a, z)[0] for a, z in zip(edges, edges[1:])])
    top = fe >= fe.max() * 0.25
    snr = 10 * np.log10(fe[top].sum() / oe[top].sum())
    talk = vdb > -32
    flag = []
    if vdb > -22 and mask > -3: flag.append('konuşma bandını örtüyor')
    if snr < -6 and e['do'] != 'remove': flag.append('zor duyulur')
    rows.append(dict(e, snr=round(float(snr), 1), fx=round(fdb, 1), voice=round(vdb, 1), mask=round(float(mask), 1), hf=round(float(hf), 2), talk=bool(talk), flags=flag))
json.dump(rows, open(out / 'beats.json', 'w'), ensure_ascii=False, indent=1)

# ---------- spectrogram pictures ----------
def spec(x, t0, t1, w, h, top=9000):
    a, z = int(max(0, t0) * sr), int(t1 * sr)
    x = x[a:z]
    hop = max(1, len(x) // w); n = 2048
    x = np.pad(x, (n, n))
    cols = []
    for k in range(w):
        s = x[n + k * hop - n // 2: n + k * hop + n // 2] * np.hanning(n)
        cols.append(np.abs(np.fft.rfft(s))[: int(top / (sr / n))])
    S = 20 * np.log10(np.array(cols).T + 1e-6)
    S = np.clip((S + 30) / 70, 0, 1)[::-1]
    S = cv2.resize(S, (w, h), interpolation=cv2.INTER_AREA)
    return cv2.applyColorMap((S * 255).astype('u1'), cv2.COLORMAP_MAGMA)

FONT = sk.Typeface.MakeFromFile('/home/user/viral-shorts-kit/.agents/skills/map-facts/assets/Inter-SemiBold.otf')
COL = {'stamp': 0xFFFF5252, 'fill': 0xFFFF9800, 'line': 0xFFFFEB3B, 'arrow': 0xFF40C4FF, 'ring': 0xFFFFFFFF, 'cross': 0xFFE040FB, 'year': 0xFF69F0AE, 'remove': 0xFF9E9E9E}

def board(W, H, parts, marks, t0, t1, title, labels=True):
    surf = sk.Surface(W, H); c = surf.getCanvas(); c.clear(0xFF0B1220)
    c.drawString(title, 20, 34, sk.Font(FONT, 24), sk.Paint(Color=0xFFFFFFFF, AntiAlias=True))
    y = 50
    for name, im in parts:
        rgba = cv2.cvtColor(im, cv2.COLOR_BGR2RGBA)
        c.drawImage(sk.Image.fromarray(rgba, colorType=sk.kRGBA_8888_ColorType), 110, y)
        c.drawString(name, 14, y + im.shape[0] / 2 + 6, sk.Font(FONT, 17), sk.Paint(Color=0xFFCFD8DC, AntiAlias=True))
        y += im.shape[0] + 8
    pw = parts[0][1].shape[1]
    X = lambda t: 110 + (t - t0) / (t1 - t0) * pw
    for k, e in enumerate(marks):
        if not (t0 <= e['t'] <= t1): continue
        x = X(e['t'])
        c.drawLine(x, 50, x, y - 8, sk.Paint(Color=(COL[e['do']] & 0x00FFFFFF) | 0xAA000000, StrokeWidth=2))
        if labels:
            lab = NAMES[e['do']] + (' ' + e['text'] if e['text'] and e['do'] != 'remove' else '')
            c.drawString(lab, x + 3, y + 14 + 18 * (k % 3), sk.Font(FONT, 15), sk.Paint(Color=COL[e['do']], AntiAlias=True))
    for s in range(int(t0) + 1, int(t1) + 1, 5 if t1 - t0 > 20 else 1):
        c.drawString(f'{s}s', X(s) - 8, H - 8, sk.Font(FONT, 13), sk.Paint(Color=0xFF90A4AE, AntiAlias=True))
    return surf.makeImageSnapshot()

D = m.duration
mixv = v + b + fx
for k, (a, z) in enumerate([(0, 31), (30, 61), (60, D)]):
    W = 1700
    parts = [('anlatım', spec(v, a, z, W - 130, 120)), ('efekt', spec(fx, a, z, W - 130, 120)), ('karışım', spec(mixv, a, z, W - 130, 150))]
    img = board(W, 50 + 3 * 8 + 390 + 80, parts, ev, a, z, f'Spektrogram {a:.0f}–{z:.0f} sn · üst: anlatım, orta: efektler, alt: hepsi (0–9 kHz)')
    img.save(str(out / f'spec-{k + 1}.png'), sk.kPNG)

# one close-up per effect type
seen, tiles = set(), []
for e in rows:
    if e['do'] in seen: continue
    seen.add(e['do'])
    a = max(0.0, e['t'] - 0.35); z = a + 1.6
    parts = [('anlatım', spec(v, a, z, 420, 80)), ('efekt', spec(fx, a, z, 420, 80)), ('karışım', spec(mixv, a, z, 420, 100))]
    tiles.append(board(560, 50 + 3 * 8 + 260 + 40, parts, [e], a, z, f"{NAMES[e['do']]} @ {e['t']:.1f} sn · kendi bandında {e['snr']:+.0f} dB", labels=False))
cols = 4; Wt, Ht = 560, tiles[0].height()
surf = sk.Surface(Wt * cols, Ht * ((len(tiles) + cols - 1) // cols)); c = surf.getCanvas(); c.clear(0xFF0B1220)
for i, t in enumerate(tiles):
    c.drawImage(t, (i % cols) * Wt, (i // cols) * Ht)
surf.makeImageSnapshot().save(str(out / 'closeups.png'), sk.kPNG)
print(json.dumps([r for r in rows if r['flags']], ensure_ascii=False))
print('events', len(rows), 'flagged', sum(1 for r in rows if r['flags']))
