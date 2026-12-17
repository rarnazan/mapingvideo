"""CPU conform, sound and bilingual export. All edit decisions are in the job folder."""

from pathlib import Path
import json, os, re, shutil, subprocess as sp, tempfile
from PIL import Image
from captions import FPS, write_cues, align, words
from cover import cover

HERE = Path(__file__).resolve().parent
RATE = 48000


def run(cmd, **options):
    return sp.run([str(x) for x in cmd], check=True, **options)


def probe(p):
    streams = json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-of", "json", "-show_streams", str(p)]
        )
    )["streams"]
    v = next((x for x in streams if x["codec_type"] == "video"), None)
    a = next((x for x in streams if x["codec_type"] == "audio"), None)
    if not v or not a:
        raise ValueError(f"{p}: picture AND performed sound required")
    return dict(
        width=v["width"],
        height=v["height"],
        seconds=float(v["duration"]),
        frames=int(v.get("nb_frames", 0)),
        fps=v["avg_frame_rate"],
        codec=v["codec_name"],
        audio=a["codec_name"],
        audio_seconds=float(a.get("duration", v["duration"])),
    )


def check_clip(p):
    v = probe(p)
    if (
        abs(v["width"] / v["height"] - 9 / 16) > 0.02
        or not 14.6 <= v["seconds"] <= 15.6
        or v["audio_seconds"] < 14.4
    ):
        raise ValueError(f"{p}: expected full 15s portrait performance, got {v}")
    return v


def check_image(p, ratio):
    with Image.open(p) as im:
        if abs(im.width / im.height - ratio) > 0.045 or min(im.size) < 480:
            raise ValueError(f"{p}: wrong framing {im.size}")
        im.verify()
    with Image.open(p) as im:
        im.load()


def integrated(p):
    r = run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            p,
            "-vn",
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    s = r.stderr.split("Summary:")[-1]
    return [
        float(re.search(pattern, s).group(1))
        for pattern in [r"I:\s+(-?[.\d]+) LUFS", r"Peak:\s+(-?[.\d]+) dBFS"]
    ]


def receipt_grade():
    # Red tights in the wide master: secondary grade restricted to the hem area;
    # retain the coat, the small red hand and the brass. Work at source resolution.
    mix = "clip((r(X,Y)-g(X,Y)*1.78-2)/23,0,1)*clip((Y-44)/18,0,1)"

    def shade(channel, target):
        return f"'{channel}(X,Y)*(1-{mix})+({target})*({mix})'"

    rgb = ":".join(
        ch + "=" + shade(ch, v)
        for ch, v in [
            ("r", "r(X,Y)*0.27+7"),
            ("g", "r(X,Y)*.34+8"),
            ("b", "r(X,Y)*.395+10"),
        ]
    )
    return (
        "[A]split[main][part];[part]crop=350:312:0:1608,pad=350:320:0:0,format=gbrp,"
        + f"geq={rgb},format=yuv420p,crop=338:312:0:0[denim];"
        + "[main][denim]overlay=0:1608:enable='lt(t,3.2)'[g];[g]split[master][trim];"
        + "[trim]crop=1036:1842:22:0,scale=1080:1920:flags=lanczos,setsar=1[closer];"
        + "[master][closer]overlay=enable='between(t,8.885,11.69)'[v0]"
    )


def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def save_json(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
    )
    tmp.replace(p)


def preflight(asr=False):
    for binary in ["ffmpeg", "ffprobe"]:
        if not shutil.which(binary):
            raise RuntimeError("Missing " + binary)
    cap = sp.check_output(["ffmpeg", "-hide_banner", "-filters"], text=True)
    if re.search(r"\bass\s+V->V", cap) is None:
        raise RuntimeError("FFmpeg needs libass")
    if not (HERE / "fonts/NotoSansCJKsc-Bold.otf").is_file() and (
        not shutil.which("fc-match")
        or "Noto Sans CJK SC"
        not in sp.check_output(
            ["fc-match", "-f", "%{family}", "Noto Sans CJK SC:style=Bold"], text=True
        )
    ):
        raise RuntimeError(
            "Put NotoSansCJKsc-Bold.otf in the fonts folder next to this script (Linux: fonts-noto-cjk)."
        )
    if asr:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            print("No ASR engine; pause-based timing will need review.")
            return None
        from model import model_path

        try:
            path = model_path(HERE)
        except RuntimeError as error:
            print(f"{error} Pause-based timing will need review.")
            return None
        return WhisperModel(
            path,
            device="cpu",
            compute_type="int8",
            cpu_threads=min(4, os.cpu_count() or 2),
        )


def compose(job, out, model=None):
    from sound import music

    job = Path(job).resolve()
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    edit = read_json(job / "edit.json") if (job / "edit.json").is_file() else {}
    script = read_json(job / "episode.json")
    raw = job / "raw"
    inputs = [raw / (k + ".mp4") for k in "ABCD"]
    specs = [check_clip(p) for p in inputs]
    timings = job / "timing.json"
    manual = timings.is_file()
    preflight()
    if not manual and model is None:
        model = preflight(True)
    cue = read_json(timings) if manual else {}
    qc = {"source": specs, "speech": {}, "files": {}}
    cuts = edit.get("cuts", [[0, min(450, round(i["seconds"] * FPS))] for i in specs])
    starts = []
    n = 0
    rows = []
    filters = []
    args = []
    audio = []
    video = []
    for i, (p, key, clip) in enumerate(zip(inputs, "ABCD", script["acts"])):
        a, b = cuts[i]
        length = (b - a) / FPS
        if not (0 <= a < b <= round(specs[i]["seconds"] * FPS)):
            raise ValueError("Bad in/out " + key)
        starts.append(n / FPS)
        shift = (n - a) / FPS
        n += b - a
        if not manual:
            if model is None:
                from align_local import energy_align

                cue[key], qc["speech"][key] = energy_align(p, clip["lines"])
            else:
                cue[key], qc["speech"][key] = align(p, clip["lines"], model)
        else:
            qc["speech"][key] = "supplied timings"
        if [words(l["en"]) for l in clip["lines"]] != [
            words(l["en"]) for l in cue[key]
        ]:
            raise ValueError("Timing text differs from script in " + key)
        for row in cue[key]:
            if row["at"][0] < a / FPS - 0.001 or row["end"] > b / FPS + 0.001:
                raise ValueError(f"Trim crosses a line: {key}: {row}")
            row = {**row, "end": round(row["end"] + shift, 4)}
            for k in ("at", "zhAt"):
                if k in row:
                    row[k] = [round(t + shift, 4) for t in row[k]]
            rows.append(row)
        args += ["-threads", "2", "-i", p]
        vf = f"[{i}:v]setpts=PTS-STARTPTS,fps={FPS},scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1,format=yuv420p"
        if i == 0 and edit.get("denim"):
            filters += [vf + "[A]", receipt_grade()]
        else:
            filters += [vf + f"[v{i}]"]
        filters += [
            f"[v{i}]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[p{i}]"
        ]
        video += [f"[p{i}]"]
        level, peak = integrated(p)
        if level < -40:
            raise ValueError(f"{p} is almost silent")
        gain = min(15.0, -16.5 - level)
        qc["source"][i].update(LUFS=level, truePeak=peak, gainDB=round(gain, 2))
        fade = 0.105 if i == 3 else 0.026
        audio += [
            f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,atrim=start_sample={a * 1600}:end_sample={b * 1600},asetpts=PTS-STARTPTS,apad=whole_len={(b - a) * 1600},highpass=f=58,volume={gain:.2f}dB,afade=in:d=0.012,afade=out:st={length - fade:.6f}:d={fade}[a{i}]"
        ]
    if len(cue) != 4 or not 54 * FPS <= n <= 61 * FPS:
        raise ValueError("Expected four complete beats")
    if not manual:
        save_json(out / "aligned.json", cue)
    duration = n / FPS
    qc.update(
        duration=duration,
        frames=n,
        lines=len(rows),
        words=sum(len(r["at"]) for r in rows),
        starts=starts,
    )
    with tempfile.TemporaryDirectory(prefix="fruit-cut-") as name:
        wd = Path(name)
        shutil.copytree(HERE / "fonts", wd / "fonts")
        write_cues(rows, wd)
        poster = raw / "poster.png" if (raw / "poster.png").exists() else raw / "A.png"
        check_image(poster, 9 / 16)
        cover(poster, script["title"], wd / "Cover.jpg")
        music(wd / "score.wav", duration, starts, rows, edit.get("score", "light"))
        audio += [
            "[a0][a1][a2][a3]concat=n=4:v=0:a=1[dialogue]",
            "[dialogue][4:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.80:level=false:attack=4:release=65:latency=true,aresample=48000[master]",
        ]
        base = [
            "ffmpeg",
            "-hide_banner",
            "-v",
            "error",
            "-y",
            "-filter_complex_threads",
            "3",
        ]
        run(
            base
            + args
            + [
                "-i",
                "score.wav",
                "-filter_complex",
                ";".join(audio),
                "-map",
                "[master]",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "48000",
                "-t",
                str(duration),
                "mix.m4a",
            ],
            cwd=wd,
        )
        filters += [
            "".join(video)
            + "concat=n=4:v=1:a=0,settb=1/30,setpts=N,format=yuv420p,split[ec][zc]",
            "[ec]ass=EN.ass:fontsdir=fonts[e]",
            "[zc]ass=ZH.ass:fontsdir=fonts[z]",
        ]
        names = ["EN", "ZH"]
        cmd = base + args + ["-i", "mix.m4a", "-filter_complex", ";".join(filters)]
        for lang in names:
            cmd += [
                "-map",
                "[" + lang[0].lower() + "]",
                "-map",
                "4:a",
                "-c:v",
                "libx264",
                "-fps_mode",
                "cfr",
                "-r",
                "30",
                "-preset",
                "veryfast",
                "-threads",
                "3",
                "-crf",
                "16",
                "-maxrate",
                "12M",
                "-bufsize",
                "24M",
                "-g",
                "60",
                "-pix_fmt",
                "yuv420p",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-c:a",
                "copy",
                "-movflags",
                "+faststart",
                "-metadata:s:a:0",
                "language=eng",
                "-metadata",
                "title=" + script["title"].replace("|", " ") + " / " + lang,
                lang + ".mp4",
            ]
        print(f"Encoding {n} frames x 2 languages…", flush=True)
        run(cmd, cwd=wd)
        for lang in names:
            p = wd / (lang + ".mp4")
            info = probe(p)
            if (
                info["width"],
                info["height"],
                info["frames"],
                info["fps"],
                info["codec"],
                info["audio"],
            ) != (1080, 1920, n, "30/1", "h264", "aac") or abs(
                info["audio_seconds"] - duration
            ) > 0.066:
                raise ValueError(f"Bad streams: {info}")
            info["LUFS"], info["truePeak"] = integrated(p)
            if not (-21 < info["LUFS"] < -12 and info["truePeak"] <= -0.5):
                raise ValueError("Review mix level " + lang + ": " + str(info))
            info["audio_hash"] = sp.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    p,
                    "-map",
                    "0:a",
                    "-c",
                    "copy",
                    "-f",
                    "hash",
                    "-hash",
                    "sha256",
                    "-",
                ],
                text=True,
            ).strip()
            qc["files"][lang] = info
        if qc["files"]["EN"]["audio_hash"] != qc["files"]["ZH"]["audio_hash"]:
            raise ValueError("Audio did not null")
        save_json(wd / "qc.json", qc)
        for fname in ["qc.json", "Cover.jpg"] + [
            lang + ext for lang in names for ext in [".mp4", ".srt", ".ass"]
        ]:
            shutil.move(str(wd / fname), str(out / fname))
    print("Done:", out)
    return qc
