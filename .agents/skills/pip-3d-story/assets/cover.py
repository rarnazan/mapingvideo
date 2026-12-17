"""Produce the two portrait covers with their own camera and Blender typography."""

from pathlib import Path
from episode import editorial
import argparse, subprocess, tempfile

root = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--out", type=Path, default=Path("out"))
ap.add_argument("--proof", action="store_true")
args = ap.parse_args()
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
width = 360 if args.proof else 1080
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    subprocess.run(
        [
            "blender",
            "-b",
            "-t",
            "4",
            "--python-exit-code",
            "10",
            "-P",
            str(root / "studio.py"),
            "--",
            "--proof",
            "2.9",
            "--episode",
            "cover",
            "--width",
            str(width),
            "--samples",
            "3" if args.proof else "20",
            "--out",
            str(tmp),
        ],
        check=True,
    )
    for lan, title in [
        ("en", [["WHY THE", 0.5, 0.272, 103, 0], ["TINY HOLE?", 0.5, 0.201, 139, 1]]),
        (
            "zh",
            [["飞机舷窗", 0.5, 0.277, 111, 0], ["怎么有个洞？", 0.525, 0.201, 142, 1]],
        ),
    ]:
        editorial(
            dict(
                language=lan,
                still=str(tmp / "02.90.jpg"),
                width=width,
                out=str(out / f"Cover-{lan.upper()}.jpg"),
                title=title,
            ),
            tmp / f"{lan}.json",
        )
