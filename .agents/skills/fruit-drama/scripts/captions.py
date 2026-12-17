"""Transcript-constrained word cues at 30fps. Manual cues use source seconds."""

from pathlib import Path
import re, json, subprocess as sp, difflib
import numpy as np
from PIL import ImageFont

ROOT = Path(__file__).resolve().parent
PULSE = json.loads((ROOT / "pulse.json").read_text())
FPS = PULSE["fps"]
FONT = ImageFont.truetype(str(ROOT / "fonts/Inter-Black.otf"), 91)


def load_audio(p, sr=16000):
    return np.frombuffer(
        sp.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(p),
                "-vn",
                "-ar",
                str(sr),
                "-ac",
                "1",
                "-f",
                "f32le",
                "-",
            ]
        ),
        dtype="<f4",
    )


def words(s):
    return re.findall(r"[a-z0-9]+(?:'[a-z0-9]+)*", s.replace("’", "'").lower())


def distribute(pos, start, end):
    """Project token times onto increasing grid, with a floor even for tiny words."""
    n = len(pos)
    step = min(0.125, (end - start) / n)
    pos = np.clip(np.asarray(pos) - np.arange(n) * step, start, end - n * step)
    return (np.maximum.accumulate(pos) + np.arange(n) * step).round(3).tolist()


def align(path, lines, model, tolerance=0.81):
    x = load_audio(path)
    segments, _ = model.transcribe(
        x,
        word_timestamps=True,
        beam_size=4,
        language="en",
        condition_on_previous_text=False,
    )
    raw = [
        [w.start, w.end, t]
        for seg in segments
        for w in seg.words
        for t in words(w.word)
    ]
    text = [w for line in lines for w in words(line["en"])]
    actual = [t[2] for t in raw]
    sm = difflib.SequenceMatcher(a=text, b=actual, autojunk=False)
    if sm.ratio() < tolerance:
        raise ValueError(
            f"{path.name}: check audio before rendering ({sm.ratio():.0%}). Heard: "
            + " ".join(actual)
            + ". Supply timing.json after review."
        )
    m = {a + i: b + i for a, b, n in sm.get_matching_blocks() for i in range(n)}
    starts = np.interp(range(len(text)), list(m), [raw[v][0] for v in m.values()])
    ends = np.interp(range(len(text)), list(m), [raw[v][1] for v in m.values()])
    energy = np.sqrt((x[: len(x) // 160 * 160].reshape(-1, 160) ** 2).mean(1))
    rows = []
    k = 0
    for line in lines:
        n = len(words(line["en"]))
        a = k
        k += n
        if not any(i in m for i in range(a, k)):
            raise ValueError("Unmatched dialogue; check " + line["en"])
        s, e = float(starts[a]), float(ends[k - 1])
        end = min(
            len(x) / 16000 - 0.01,
            (starts[k] - 0.01 if k < len(text) else e + 0.22),
            e + 0.22,
        )
        if end - s < n * 0.081:
            raise ValueError("Crowded cue: " + line["en"])
        # A bell, a laugh or a long inhale can be assigned to the first token.
        # Search only around this speaker's first two words for a sustained onset.
        i = max(0, round((s - 0.12) * 100))
        limit = min(e, s + 1.9, ends[a + 1] if n > 1 else ends[a])
        j = min(round((limit + 0.09) * 100), len(energy))
        y = energy[i:j]
        if len(y) > 12:
            v = y > max(0.009, 0.19 * np.max(y))
            hits = np.flatnonzero(
                np.convolve(v.astype(int), np.ones(9), mode="valid") >= 6
            )
            if len(hits):
                onset = (i + hits[0]) / 100
                if onset - s > 0.42 and n > 1 and starts[a + 1] < onset:
                    starts[a + 1] = onset + 0.15
                s = max(0.0, min(onset, end - 0.10 * n))
                starts[a] = s
        end = min(14.99, end)
        rows.append(
            dict(**line, at=distribute(starts[a:k], s, end), end=round(float(end), 3))
        )
    for prior, cur in zip(rows, rows[1:]):
        if cur["at"][0] < prior["end"]:
            split = round(max(cur["at"][0], prior["at"][-1] + 0.08), 3)
            prior["end"] = split
            cur["at"] = distribute(cur["at"], split, cur["end"])
    return rows, dict(ratio=round(sm.ratio(), 3), heard=" ".join(actual))


def stamp(t, ass=False):
    unit = 100 if ass else 1000
    whole, part = divmod(round(t * unit), unit)
    m, s = divmod(whole, 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02}:{s:02}.{part:02}" if ass else f"{h:02}:{m:02}:{s:02},{part:03}"


HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: EN,Inter Black,100,&H00FFFFFF,&H00FFFFFF,&H08110C0B,&H78110806,-1,0,0,0,100,100,0,0,1,5,4,5,0,0,0,1
Style: ZH,Noto Sans CJK SC,111,&H00FFFFFF,&H00FFFFFF,&H08110C0B,&H78110806,-1,0,0,0,100,100,1,0,1,5,4,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def pulse(t0, t1, word, style, y):
    if re.search(r"[{}\\\n]", word):
        raise ValueError("Caption control characters not allowed")
    size = (
        round(100 * min(1, 720 / max(1, FONT.getlength(word))))
        if style == "EN"
        else min(111, round(965 / len(word)))
    )
    ms = round((t1 - t0) * 1000)
    tags = rf"\pos(540,{y})\fs{size}\blur0.65\xshad1\yshad5"
    tags += r"\fscx90\fscy90\1a&H10&"
    for f, (scale, _, alpha) in enumerate(PULSE["ins"][1:], 1):
        stop = round(1000 * f / FPS)
        if stop > ms - 20:
            break
        tags += rf"\t({stop - 33},{stop},\fscx{scale}\fscy{scale}\1a&H{alpha:02X}&)"
    if ms > 185:
        tags += rf"\t({ms - 45},{ms},2.3,\fscx96\fscy96\1a&H35&)"
    return f"Dialogue: 0,{stamp(t0, True)},{stamp(t1, True)},{style},,0,0,0,,{{{tags}}}{word}\n"


def write_cues(rows, out):
    frame = lambda t: round(t * FPS) / FPS
    for lang in ["EN", "ZH"]:
        events = []
        srt = []
        last = 0
        for n, line in enumerate(rows, 1):
            at = line["at"]
            end = line["end"]
            y = line.get("y", 1360)
            if (
                len(at) != len(words(line["en"]))
                or any(a >= b for a, b in zip(at, at[1:] + [end]))
                or at[0] < last - 0.001
            ):
                raise ValueError(f"Check timings: {line}")
            last = end
            txt = line[lang.lower()]
            srt.append(
                f"{n}\n{stamp(at[0])} --> {stamp(end)}\n{txt.replace('|', '')}\n\n"
            )
            if lang == "EN":
                tokens = [w.upper() for w in words(txt)]
                pos = at
            else:
                tokens = txt.split("|")
                pos = line.get("zhAt") or [
                    at[round(j * len(at) / len(tokens))] for j in range(len(tokens))
                ]
                if len(tokens) != len(pos) or any(len(t) > 14 for t in tokens):
                    raise ValueError("Check translation breaks: " + txt)
            for j, (word, t, u) in enumerate(zip(tokens, pos, pos[1:] + [end])):
                start = frame(t)
                stop = frame(u)
                if lang == "EN" and j < len(pos) - 1 and u - t > 0.72:
                    stop = frame(t + 0.58)
                if stop <= start:
                    raise ValueError("Sub-frame cue: " + txt)
                events.append(pulse(start, stop, word, lang, y))
        (out / f"{lang}.ass").write_text(HEADER + "".join(events), encoding="utf8")
        (out / f"{lang}.srt").write_text("".join(srt), encoding="utf8")
