"""Render a new simulation from scratch. No network, display or GPU required."""

import argparse, json, shutil, tempfile, time
from pathlib import Path
from collections import Counter
from physics import Run, HZ, END
from music import notes, synth
from render import picture
from title import EN, validate
from finish import ff, finish


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", default=EN)
    parser.add_argument(
        "--palette",
        default="aurora",
        help="aurora | ember | lagoon | RRGGBB,RRGGBB,RRGGBB,...",
    )
    parser.add_argument(
        "--melody",
        default="twinkle",
        help="twinkle | joy | frere | comma-separated MIDI notes",
    )
    parser.add_argument("--seed", type=int, default=105)
    parser.add_argument("--out", type=Path, default=Path("out"))
    parser.add_argument(
        "--draft", action="store_true", help="Same timeline at 360x640 and 30 fps"
    )
    parser.add_argument(
        "--keep-master",
        action="store_true",
        help="Also save the text-free orbit.mp4 with stereo sound",
    )
    parser.add_argument(
        "--events-only",
        action="store_true",
        help="Only simulate, write events.json and report digest",
    )
    args = parser.parse_args()
    started = time.monotonic()
    out = args.out.resolve()
    validate(args.title)
    notes(args.melody)
    run = Run(args.seed)
    out.mkdir(parents=True, exist_ok=True)
    events = dict(
        seed=args.seed,
        integrator_hz=HZ,
        screen_ticks_per_second=run.rate,
        release_seconds=END,
        sha256=run.digest,
        counts=dict(Counter(e[1] for e in run.events)),
        columns=["tick", "type", "x", "y", "ball", "ring", "speed_or_break_radius"],
        events=run.events,
    )
    (out / "events.json").write_text(json.dumps(events, indent=1) + "\n")
    print("Event digest:", run.digest, flush=True)
    if args.events_only:
        return
    width, fps = (360, 30) if args.draft else (1080, 60)
    with tempfile.TemporaryDirectory(prefix="orbit-") as folder:
        d = Path(folder)
        master = d / "orbit.mp4"
        lead = synth(run, args.seed, args.melody, d / "sound.wav")
        picture(run, args.seed, args.palette, width, fps, d / "picture.mp4")
        ff(
            "-i",
            d / "picture.mp4",
            "-i",
            d / "sound.wav",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            master,
        )
        qc = finish(master, args.title, out, fast=False)
        if args.keep_master:
            shutil.copyfile(master, out / "orbit.mp4")
    qc.update(
        seed=args.seed,
        palette=args.palette,
        melody=args.melody,
        lead_notes=lead,
        event_sha256=run.digest,
        total_seconds=round(time.monotonic() - started, 2),
    )
    (out / "qc.json").write_text(
        json.dumps(qc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
