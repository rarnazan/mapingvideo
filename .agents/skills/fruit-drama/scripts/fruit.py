#!/usr/bin/env python3
"""Fruit Drama #04: from one premise to two captioned shorts and a cover."""

from pathlib import Path
import argparse, hashlib, json, sys
from finish import compose, read_json, save_json, preflight, check_image, check_clip
from story import author, prices, requests_for, validate
from flow import Production


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("story", nargs="?", help="one sentence, English or Chinese")
    p.add_argument("--tier", choices=["standard", "premium"], default="standard")
    p.add_argument(
        "--job",
        type=Path,
        help="production folder; defaults to a per-premise directory",
    )
    p.add_argument("--out", type=Path, help="default: JOB/out")
    group = p.add_mutually_exclusive_group()
    group.add_argument(
        "--render", type=Path, metavar="JOB", help="local edit, no generation"
    )
    group.add_argument(
        "--plan",
        action="store_true",
        help="print the no-spend writer brief and unpriced plan",
    )
    group.add_argument(
        "--prepare",
        type=Path,
        metavar="JOB",
        help="compile an existing episode.json into requests.json",
    )
    group.add_argument(
        "--check",
        type=Path,
        metavar="JOB",
        help="validate local episode, cast and frames before video jobs",
    )
    group.add_argument(
        "--align",
        type=Path,
        metavar="JOB",
        help="save timing estimates and speech comparison without encoding",
    )
    a = p.parse_args()
    job = a.render or a.prepare or a.check or a.align
    if job:
        if a.story:
            p.error("Use a story for generation OR an existing folder for local work.")
        ep = validate(read_json(job / "episode.json"))
        if a.prepare:
            save_json(job / "requests.json", requests_for(ep, a.tier))
            print(job / "requests.json")
            return
        if a.check:
            check_image(job / "raw/cast.png", 1.5)
            for k in "ABCD":
                check_image(job / f"raw/{k}.png", 9 / 16)
            print(
                "Script, cast and four staged frames decoded. Review continuity before submitting clips."
            )
            return
        if a.align:
            from captions import align
            from align_local import energy_align

            m = preflight(True)
            rows = {}
            stats = {}
            for k, act in zip("ABCD", ep["acts"]):
                media = job / f"raw/{k}.mp4"
                check_clip(media)
                rows[k], stats[k] = (
                    align(media, act["lines"], m)
                    if m is not None
                    else energy_align(media, act["lines"])
                )
            save_json(job / "aligned.json", rows)
            save_json(job / "speech-check.json", stats)
            print(job / "aligned.json")
            return
        compose(job, a.out or job / "out")
        return
    story = (a.story or "").strip()
    if not 1 <= len(story) <= 2000:
        p.error("Provide one premise (1–2,000 characters).")
    if a.plan:
        print(
            json.dumps(
                dict(writer=author(story), steps=prices(a.tier)),
                indent=2,
                ensure_ascii=False,
            )
        )
        return
    job = (
        a.job
        or Path("fruit-runs")
        / hashlib.sha256((a.tier + "\0" + story).encode()).hexdigest()[:12]
    )
    print("Job:", job, flush=True)
    Production(job, story, a.tier).produce(a.out or job / "out")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, KeyError, FileNotFoundError) as error:
        sys.exit("Stopped: " + str(error))
