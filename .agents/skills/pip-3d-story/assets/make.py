#!/usr/bin/env python3
"""PIP · run one question. No extra install is needed for the included air episode beyond numpy & the listed executables."""

import argparse, hashlib, json, math, os, re, shutil, subprocess, sys, time, tempfile
from pathlib import Path
import numpy as np
from episode import dump, air, editorial, srt
from score import mix
from qc import check

BASE = Path(__file__).resolve().parent
CABIN = {
    "look": (0, 1.22),
    "vent": (1.28, 2.655),
    "alarm": (2.74, 4.91),
    "click": (5.02, 6.45),
    "snack": (6.53, 9.29),
    "layers": (12.97, 16),
    "tap": (16.05, 18.29),
    "flight": (20.95, 24.96),
    "flow": (25.04, 27.74),
    "match": (27.84, 32.4),
    "load": (32.49, 34.51),
    "spare": (34.61, 36.42),
    "fog": (36.52, 39.74),
    "sigh": (39.82, 41.83),
    "doubt": (41.92, 43.35),
    "gag": (45.74, 47.26),
}
LAB = ["spectrum", "particles", "rays", "waves", "sunset", "orbit", "balance", "drop"]
COLORS = "red milk gold navy stripe sun lemon aqua jade lilac leaf glass shine".split()


def run(cmd, log=None, **kw):
    if log:
        with open(log, "w") as f:
            subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, check=True, **kw)
    else:
        subprocess.run(cmd, check=True, **kw)


def norm(x):
    return re.sub(r"[^\w\u4e00-\u9fff]", "", x.casefold())


def read(p):
    return json.loads(Path(p).read_text())


def known(q):
    for p in (BASE / "episodes").glob("*.json"):
        d = read(p)
        if norm(q) in [norm(s) for s in [d["question"], *d.get("aliases", [])]]:
            return p.stem, d
    return None, None


def verify(d, q):
    def need(ok, msg):
        if not ok:
            raise ValueError(msg)

    need("error" not in d, d.get("error", "unknown issue"))
    need(len(q) > 240 or norm(d["question"]) == norm(q), "question and plan do not match")
    need(1 <= len(d["source_notes"]) <= 20, "add primary evidence")
    for n in d["source_notes"]:
        need(
            n["publisher"] and n["supports"] and re.fullmatch(r"https://[^\s]+", n["url"]),
            "each claim needs evidence",
        )
    models = d.get("models", {})
    need(len(models) <= 4, "at most four new miniatures")
    for name, items in models.items():
        need(
            re.fullmatch(r"prop_[a-z0-9_]{1,25}", name) and 1 <= len(items) <= 26,
            "custom prop ID/count",
        )
        for shape, src, dim, color, to, delay in items:
            need(
                shape in ["ball", "box", "ring", "bar"] and color in COLORS and 0 <= delay <= 0.65,
                "unknown shape / material / delay",
            )
            for k in (src, dim, to):
                need(
                    len(k) == 3
                    and all(
                        isinstance(x, (float, int)) and math.isfinite(x) and abs(x) <= 3 for x in k
                    ),
                    "expected local vectors",
                )
            need(shape == "bar" or min(dim) > 0.001, "empty shape")
    need(6 <= len(d["beats"]) <= 18, "use 6–18 beats")
    for key, en, zh in d["beats"]:
        need(key in CABIN or key in LAB or key in models, "unknown shot " + key)
        need(
            all(type(line) == str and 0 < len(line.strip()) <= 260 for line in [en, zh]),
            "line length",
        )
    return d


def plan_for(q, ref, cache, hosted):
    key, source = known(q)
    if ref:
        return "custom", verify(read(ref), q)
    if source:
        return key, source
    dst = cache / "plan.json"
    if hosted:
        raise SystemExit(
            "New topic: read writer.md, verify evidence and supply the agent-written --plan path."
        )
    if dst.exists():
        return "custom", verify(read(dst), q)
    command = os.environ.get("PIP_WRITER") if not hosted else None
    if not command:
        raise SystemExit(
            "New question: agent reads writer.md, checks sources and saves plan.json, then uses --plan plan.json. For unattended use, configure PIP_WRITER (see SKILL.md)."
        )
    argv = json.loads(command)
    if type(argv) != list or not argv or any(type(a) != str for a in argv):
        raise ValueError("PIP_WRITER must be a JSON argv array")
    pre = (BASE / "writer.md").read_text() + "\nQuestion data: " + json.dumps(q, ensure_ascii=False)
    raw = subprocess.run(
        argv, input=pre, capture_output=True, text=True, timeout=360, check=True
    ).stdout.strip()
    d = verify(json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)), q)
    dump(d, dst)
    return "custom", d


def custom_reel(models, tmp):
    key = hashlib.sha256(json.dumps(models).encode()).hexdigest()[:16]
    path = tmp / ("model_" + key + ".mp4")
    if not path.is_file():
        args = dump(models, tmp / "models.json")
        fr = tmp / key
        run(
            [
                "blender",
                "-b",
                "-t",
                "4",
                "--python-exit-code",
                "10",
                "-P",
                str(BASE / "theatre.py"),
                "--",
                "--episode",
                str(args),
                "--fps",
                "12",
                "--width",
                "432",
                "--samples",
                "3",
                "--out",
                str(fr),
                "--range",
                "1:0",
                "--save",
                str(tmp / "props.blend"),
            ],
            tmp / "props.log",
        )
        run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-framerate",
                "12",
                "-start_number",
                "1",
                "-i",
                str(fr / "f_%04d.jpg"),
                "-crf",
                "14",
                "-pix_fmt",
                "yuv420p",
                str(path),
            ]
        )
        shutil.rmtree(fr)
    return path


def push(i, n, width, acting):
    """Slow camera move on every shot: in on one, out on the next. Acting shots get half of it."""
    w, h = width, width * 16 // 9
    span = 0.06 if acting else 0.15
    e = f"(0.5-0.5*cos(PI*min(1,on/{max(1, n - 1)})))"
    z = f"1+{span}*{e}" if i % 2 == 0 else f"{1 + span}-{span}*{e}"
    y = "0.40" if acting else "0.46"
    return f"scale={w * 2}:{h * 2}:flags=lanczos,zoompan=z='{z}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)*{y}':d=1:s={w}x{h}:fps=30,"


def compose(d, lan, tmp, work, width, save=False, take=None):
    from say import speak, from_take

    spoken = [row[1 if lan == "en" else 2] for row in d["beats"]]
    marks, subs = from_take(take, spoken, lan, tmp) if take else speak(spoken, lan, tmp)
    # Calibrate once against the measured performance, preserve pitch.
    tempo = max(0.83, min(1.18, marks[-1] / 49))
    lead = 0.073
    duration = marks[-1] / tempo + lead + 0.38
    if not 45 <= duration <= 59.92:
        raise ValueError(
            f"Measured length {marks[-1]:.1f} s. Edit dialogue to 38–68 voiced seconds, then make the changed voice again."
        )
    N = round(duration * 30)
    beats = [round((x / tempo + lead) * 30) for x in marks]
    beats[0] = 0
    beats[-1] = N
    parts = []
    cues = []
    for w, u, v in subs:
        u = u / tempo + lead
        v = v / tempo + lead
        if (
            len(cues)
            and (v - u < 0.14 or cues[-1][2] - cues[-1][1] < 0.135)
            and u - cues[-1][2] < 0.065
            and len(cues[-1][0] + w) < 13
        ):
            cues[-1][0] += (" " if lan == "en" else "") + w
            cues[-1][2] = v
        else:
            cues.append([w, u, v])
    models = d.get("models", {})
    custom = custom_reel(models, tmp) if models else None
    for i, (name, _, _) in enumerate(d["beats"]):
        if name in CABIN:
            path = BASE / "cabin.mp4"
            a, b = CABIN[name]
            fps = 30
        elif name in LAB:
            path = BASE / "lab.mp4"
            a = LAB.index(name) * 3
            b = a + 3
            fps = 20
        else:
            path = custom
            a = list(models).index(name) * 3
            b = a + 3
            fps = 12
        n = beats[i + 1] - beats[i]
        assert n >= 5
        dst = tmp / f"shot{i:02}.mp4"
        parts.append("file " + dst.name)
        num = round(b * fps) - round(a * fps)
        vf = f"trim=start_frame={round(a * fps)}:end_frame={round(b * fps)},settb=1/90000,setpts=(PTS-STARTPTS)*{n * fps / (30 * num):.9f},fps=30:round=near,tpad=stop_mode=clone:stop_duration=1,trim=end_frame={n},{push(i, n, width, name in CABIN)}setsar=1,format=yuv420p"
        run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-threads",
                "3",
                "-i",
                str(path),
                "-vf",
                vf,
                "-an",
                "-pix_fmt",
                "yuv420p",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "15",
                "-threads",
                "3",
                str(dst),
            ]
        )
    (tmp / "shots.txt").write_text("\n".join(parts) + "\n")
    plate = work / f"{lan}-picture.mp4"
    run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            str(tmp / "shots.txt"),
            "-c",
            "copy",
            str(plate),
        ]
    )
    score = work / f"{lan}.wav"
    mix(tmp / "reader.wav", score, N / 30, lambda t: t, tempo, lead, [x / 30 for x in beats[:-1]])
    cfg = dict(
        language=lan,
        picture=str(plate),
        audio=str(score),
        out=str(work / f"{lan}.mp4"),
        frames=N,
        width=width,
        cues=cues,
        marks=[[name, beats[i] / 30] for i, (name, *_) in enumerate(d["beats"])],
    )
    if save:
        cfg["project"] = str(work / f"{lan}.blend")
    srt(cues, work / f"{lan}.srt")
    editorial(cfg, work / f"{lan}.json")
    return cfg


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("question", nargs="?")
    ap.add_argument("--inputs", type=Path)
    ap.add_argument("--lang", choices=["en", "zh", "both"])
    ap.add_argument("--out", type=Path, default=Path("out"))
    ap.add_argument("--plan", type=Path)
    ap.add_argument("--take", type=Path, help="Flowith voice-over of out/voice.txt; the film is timed to it")
    ap.add_argument("--save-edit", action="store_true")
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--validate", action="store_true")
    ap.add_argument(
        "--plate",
        type=Path,
        help="Optional replacement 1419-frame clean negative for the aircraft episode",
    )
    args = ap.parse_args()
    q = read(args.inputs)["question"] if args.inputs else args.question
    if type(q) != str or not 2 <= len(q.strip()) <= 2000:
        ap.error("give one question or brief, 2–2,000 characters")
    languages = args.lang or ("zh" if re.search(r"[\u4e00-\u9fff]", q) else "en")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    uid = hashlib.sha256(q.encode()).hexdigest()[:12]
    tmp = Path(tempfile.gettempdir()) / ("pip-" + uid)
    tmp.mkdir(exist_ok=True, parents=True)
    kind, d = plan_for(q, args.plan, tmp, bool(args.inputs))
    dump(d, out / "story.json")
    if args.validate:
        from voice import brief

        zh = languages == "zh"
        (out / "voice.txt").write_text(brief([b[2 if zh else 1] for b in d["beats"]], zh))
        print("Valid episode:", kind, "| needs a voice-over of out/voice.txt" if kind != "window" else "| voice is bundled")
        return
    width = 360 if args.draft else (1080 if args.plate else 720)
    started = time.monotonic()
    for lang in ["en", "zh"] if languages == "both" else [languages]:
        work = out if args.save_edit else tmp
        job = tmp / lang
        job.mkdir(exist_ok=True)
        if kind == "window":
            cfg = air(lang, work, args.plate or BASE / "cabin.mp4", width, save=args.save_edit)
        else:
            cfg = compose(d, lang, job, work, width, args.save_edit, args.take)
        f = out / ("Pip-" + lang.upper() + ".mp4")
        run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                cfg["out"],
                "-pix_fmt",
                "yuv420p",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "17",
                "-threads",
                "4",
                "-movflags",
                "+faststart",
                "-c:a",
                "copy",
                str(f),
            ]
        )
        shutil.copy(work / (lang + ".srt"), f.with_suffix(".srt"))
        qc = check(f, cfg["cues"])
        qc["seconds_on_machine"] = round(time.monotonic() - started, 2)
        dump(qc, out / (lang + "-qc.json"))
        if qc["blank_frames"] or qc["longest_near_static_run_frames"] > 32:
            raise RuntimeError("Inspect blank/frozen frames; see QC file.")
        run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(f),
                "-vf",
                f"fps=12/{qc['seconds']},scale=180:320,tile=4x3:padding=2:margin=2",
                "-frames:v",
                "1",
                str(out / (lang + "-shots.jpg")),
            ]
        )
        print("Delivered:", f, flush=True)


if __name__ == "__main__":
    main()
