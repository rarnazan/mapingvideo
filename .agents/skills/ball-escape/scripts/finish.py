"""Composite a literal one-line title, produce a cover and check both streams."""

import json, subprocess, time, tempfile
from fractions import Fraction
from pathlib import Path
from PIL import Image
from title import overlay, validate


def ff(*args):
    subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-y", *map(str, args)],
        check=True,
    )


def probe(path):
    return json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-of",
                "json",
                "-show_entries",
                "stream=codec_name,pix_fmt,width,height,channels,sample_rate,r_frame_rate,duration,nb_frames",
                str(path),
            ]
        )
    )["streams"]


def finish(master, text, out, fast=True):
    started = time.monotonic()
    text = validate(text)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    vid, sound = probe(master)
    width = vid["width"]
    fps = int(Fraction(vid["r_frame_rate"]))
    if width * 16 != vid["height"] * 9 or abs(float(vid["duration"]) - 51) > 0.01:
        raise ValueError("Unexpected master")
    layer = overlay(text, width)
    with tempfile.TemporaryDirectory(prefix="ball-finish-", dir=out) as tmp:
        tmp = Path(tmp)
        label = tmp / "label.png"
        layer.save(label)
        ff("-ss", "24.333333", "-i", master, "-frames:v", 1, tmp / "still.png")
        with Image.open(tmp / "still.png") as frame:
            im = frame.convert("RGBA")
            im.alpha_composite(overlay(text, width, True))
            im.convert("RGB").save(tmp / "cover.jpg", quality=96, subsampling=0)
        ff(
            "-i",
            master,
            "-i",
            label,
            "-filter_complex",
            "[0:v][1:v]overlay=0:0:format=yuv420:repeatlast=1[v]",
            "-map",
            "[v]",
            "-map",
            "0:a:0",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-threads",
            "4",
            "-preset",
            "veryfast" if fast else "faster",
            "-crf",
            "18" if fast else "16",
            "-g",
            2 * fps,
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            tmp / "film.mp4",
        )
        v, a = probe(tmp / "film.mp4")
        checks = {
            "picture": v["codec_name"] == "h264"
            and v["pix_fmt"] == "yuv420p"
            and v["width"] == width
            and v["height"] == vid["height"],
            "timing": int(v["nb_frames"]) == fps * 51
            and Fraction(v["r_frame_rate"]) == fps
            and abs(float(v["duration"]) - 51) < 0.01,
            "sound": a["codec_name"] == "aac"
            and a["channels"] == 2
            and int(a["sample_rate"]) == 48000
            and abs(float(a["duration"]) - 51) < 0.025,
            "cover": Image.open(tmp / "cover.jpg").size == (width, vid["height"]),
            "title": layer.getbbox() is not None
            and layer.getbbox()[0] >= 0.03 * width
            and layer.getbbox()[2] <= 0.97 * width,
        }
        if not all(checks.values()):
            raise RuntimeError(checks)
        ff("-i", tmp / "film.mp4", "-map", "0:v", "-map", "0:a", "-f", "null", "-")
        checks["decode"] = True
        qc = dict(
            title=text,
            checks=checks,
            video=v,
            audio=a,
            finish_seconds=round(time.monotonic() - started, 2),
        )
        (tmp / "qc.json").write_text(
            json.dumps(qc, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
        )
        for name in ["film.mp4", "cover.jpg", "qc.json"]:
            (tmp / name).replace(out / name)
        print(
            out / "film.mp4", out / "cover.jpg", qc["finish_seconds"], "s", flush=True
        )
        return qc
