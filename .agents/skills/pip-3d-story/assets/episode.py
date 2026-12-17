"""Pip 12A • two official voice takes, one camera negative."""

from pathlib import Path
import json, subprocess, numpy as np, sys, os, time
from score import mix

root = Path(__file__).resolve().parent


def dump(o, path):
    path.write_text(json.dumps(o, ensure_ascii=False, indent=1))
    return path


def editorial(cfg, conf):
    dump(cfg, conf)
    with open(conf.with_suffix(".log"), "w") as l:
        subprocess.run(
            [
                "blender",
                "-b",
                "-t",
                "4",
                "--python-exit-code",
                "10",
                "-P",
                str(root / "edit.py"),
                "--",
                str(conf.resolve()),
            ],
            stdout=l,
            stderr=subprocess.STDOUT,
            check=True,
        )


def srt(cues, path):
    def stamp(t):
        n = round(t * 1000)
        return f"{n // 3600000:02}:{n // 60000 % 60:02}:{n // 1000 % 60:02},{n % 1000:03}"

    path.write_text(
        "\n".join(f"{i + 1}\n{stamp(a)} --> {stamp(b)}\n{w}\n" for i, (w, a, b) in enumerate(cues))
    )


def air(lan, out, plate, width=1080, only=False, save=False):
    src = root / "voice"
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    # anchors: canonical shot time => time in the unprocessed performances
    a = [
        0,
        2.7,
        5.07,
        6.54,
        8.21,
        9.32,
        11.27,
        12.94,
        16.03,
        18.36,
        20.91,
        25.01,
        27.78,
        28.97,
        32.45,
        34.56,
        36.47,
        39.77,
        41.87,
        43.41,
        44.65,
        45.66,
        47.267,
    ]
    b = (
        a
        if lan == "en"
        else [
            0,
            2.76,
            5.28,
            6.81,
            8.43,
            9.18,
            11.36,
            13.14,
            16,
            18.53,
            21.04,
            24.97,
            27.96,
            29.5,
            33.88,
            35.79,
            38.18,
            41.99,
            44.39,
            46.25,
            47.93,
            49.63,
            51.237,
        ]
    )
    tempo = 0.966 if lan == "en" else 1
    lead = 0.1
    seconds = lead + b[-1] / tempo
    frames = round(seconds * 30) + 1
    to = lambda t: float(np.interp(t, a, b) / tempo + lead)
    m = [[0, 0]] + [[round(to(t) * 30), round(30 * t)] for t in a]
    m[-1] = [frames - 1, 1418]
    cues = [
        [w, max(0, x / tempo + lead - 0.026), y / tempo + lead - 0.026]
        for w, x, y in json.loads((src / (lan + ".json")).read_text())
    ]
    # Give very short words a few frames by sharing a beat with the word before them.
    for i in range(len(cues) - 2, 0, -1):
        if cues[i][2] - cues[i][1] < 0.128 and lan == "en":
            cues[i - 1][0] += " " + cues[i][0]
            cues[i - 1][2] = cues[i][2]
            cues.pop(i)
    for i, it in enumerate(cues[:-1]):
        it[2] = min(it[2], cues[i + 1][1])
    srt(cues, out / (lan + ".srt"))
    audio = out / (lan + ".wav")
    mix(src / (lan + ".mp3"), audio, frames / 30, to, tempo, lead)
    cfg = dict(
        language=lan,
        picture=str(Path(plate).resolve()),
        audio=str(audio),
        out=str(out / (lan + ".mp4")),
        frames=frames,
        width=width,
        map=m,
        cues=cues,
        marks=[(f"Beat {i:02}", to(t)) for i, t in enumerate(a[:-1])],
    )
    cf = out / (lan + ".json")
    dump(cfg, cf)
    if save:
        cfg["project"] = str(out / (lan + ".blend"))
    if not only:
        editorial(cfg, cf)
    return cfg


if __name__ == "__main__":
    air(
        sys.argv[1], sys.argv[2], sys.argv[3], only="--sound" in sys.argv, save="--save" in sys.argv
    )
