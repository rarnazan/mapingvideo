"""Cache by utterance; the engine's WordBoundary times travel with the recording."""

import json, asyncio, hashlib, subprocess, re
from pathlib import Path
import numpy as np, wave


def speak(texts, lang, tmp):
    import edge_tts

    voice = "en-US-AndrewNeural" if lang == "en" else "zh-CN-YunxiNeural"
    rate = "+3%"
    dest = tmp / "speech"
    dest.mkdir(parents=True, exist_ok=True)
    sr = 48000

    async def get(text):
        stem = hashlib.sha256((voice + text + rate).encode()).hexdigest()[:18]
        audio = dest / (stem + ".mp3")
        wc = dest / (stem + ".json")
        if audio.is_file() and wc.is_file():
            return audio, json.loads(wc.read_text())
        req = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary")
        words = []
        buf = bytearray()
        async for msg in req.stream():
            if msg["type"] == "audio":
                buf += msg["data"]
            elif msg["type"] == "WordBoundary":
                words.append(
                    [msg["text"], msg["offset"] / 1e7, (msg["offset"] + msg["duration"]) / 1e7]
                )
        if not words or len(buf) < 500:
            raise RuntimeError("Missing speech or timing; retry with the same output folder.")
        audio.write_bytes(buf)
        wc.write_text(json.dumps(words, ensure_ascii=False))
        return audio, words

    async def talk():
        jobs = []
        for i in range(0, len(texts), 2):
            jobs.extend(await asyncio.gather(*(get(t) for t in texts[i : i + 2])))
        return jobs

    rec = asyncio.run(talk())
    full = []
    starts = []
    sub = []
    pos = 0
    for line, (audio, words) in zip(texts, rec):
        z = np.frombuffer(
            subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    str(audio),
                    "-ar",
                    "48000",
                    "-ac",
                    "1",
                    "-f",
                    "s16le",
                    "-",
                ]
            ),
            "<i2",
        )
        indices = np.flatnonzero(np.abs(z.astype(np.int32)) > 170)
        a = max(0, indices[0] - 4800)
        b = min(len(z), indices[-1] + 3300)
        clip = np.r_[z[a:b], np.zeros(8500, dtype="<i2")]
        full.append(clip)
        starts.append(pos)
        off = pos - a / sr
        for j, (token, u, v) in enumerate(words):
            if j == len(words) - 1:
                token += line[-1] if line[-1] in "。！？.!?" and token[-1] != line[-1] else ""
            t0 = max(pos, off + u)
            t1 = min(pos + len(clip) / sr, off + v + 0.19)
            if sub:
                sub[-1][2] = min(t0, sub[-1][2])
            if t1 > t0:
                sub.append([token, t0, t1])
        pos += len(clip) / sr
    with wave.open(str(tmp / "reader.wav"), "wb") as w:
        w.setsampwidth(2)
        w.setnchannels(1)
        w.setframerate(sr)
        w.writeframes(np.concatenate(full).tobytes())
    starts.append(pos)
    return starts, sub


def from_take(take, texts, lang, tmp):
    """Same result as speak(), timed from one Flowith voice-over of the whole script."""
    from voice import timed

    wav, rows, secs = timed(take, texts, lang == "zh", tmp / "speech")
    with wave.open(str(wav)) as f:
        x = np.frombuffer(f.readframes(f.getnframes()), "<i2")
    with wave.open(str(tmp / "reader.wav"), "wb") as w:
        w.setparams((1, 2, 48000, 0, "NONE", "none"))
        w.writeframes(np.r_[x, np.zeros(8500, "<i2")].tobytes())
    flat = [tok for row in rows for tok in row]
    for a, b in zip(flat, flat[1:]):
        a[2] = min(b[1], a[2] + 0.19)
    starts = [0.0] + [max(0.0, row[0][1] - 0.09) for row in rows[1:]] + [secs + 8500 / 48000]
    return starts, flat


if __name__ == "__main__":
    plan = json.loads((Path(__file__).parent / "episodes/sky.json").read_text())
    print(speak([z[1] for z in plan["beats"]], "en", Path("skytest"))[0])
