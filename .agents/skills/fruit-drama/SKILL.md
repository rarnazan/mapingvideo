---
name: fruit-drama
description: Make an original 9:16 fruit-headed 3D short from one premise using Flowith cast references and four acted 15-second clips, then edit English and Simplified Chinese caption versions and a cover. Use for this format or to rebuild an episode from its saved performances.
---

# Fruit Drama · Toolkit 04

From inside this `skill/` directory, set up Python 3.11–3.13, Node 18+, FFmpeg with libx264/libass, Fontconfig, and **Noto Sans CJK SC Bold** (Linux package `fonts-noto-cjk`). Install with `python3 -m pip install -r requirements.txt` in an environment outside the canvas. For paid generation, connect once with `node scripts/cowork/dist/cw.mjs login`. A hosted Flowith agent can use its native model tools and the recipe in [`PROJECT.md`](PROJECT.md) without a second login.

```sh
python3 scripts/fruit.py 'A lime pays a library fine with fourteen seconds of silence.'
```

Change the sentence to make a new episode. Approve the live Flowith budget when prompted. The default uses Magi-2 at 1080p; `--tier premium` uses Seedance 2.5. `--plan` prints the writer instructions and media request types without creating cards or spending. The run prints its work folder under `fruit-runs/`; `--job PATH` pins it. The same command resumes the same job. Outputs are `out/EN.mp4`, `out/ZH.mp4`, `out/Cover.jpg`, edit cues, and `out/qc.json`. The first new episode caches a pinned tiny.en recognizer outside the canvas (78 MB); set `FRUIT_ASR` to an existing CTranslate2 model folder to use it offline. The sample rebuild uses saved timings without a model.

## Direct and review

- Cast two faces with different fruit silhouettes, clothes, voices, and eye lines. Establish one prop, escalate in two comic beats, reframe the prop in act C, and pay off the opening line with an action in act D. Keep explicit quoted English dialogue light enough to act, not recite.
- Generate a single cast portrait and four locked opening frames. Use **only the act's frame and the cast portrait** for each 15-second video. Referencing a prior speaking clip can leak its words into a later take. Ask for clean native dialogue and foley; subtitles and music are added in code.
- Inspect faces, mouth movement, exact lines, prop/wardrobe continuity and the caption safe area. `--align JOB` writes an editable `aligned.json` and speech comparison. Promote a corrected copy to `timing.json` for the next render. Fields `at` and `end` use raw source seconds; provide `zhAt` for intentional Chinese phrase breaks and `y` to clear a mouth or prop. `edit.json` can trim with half-open `[in, out]` spans at 30 fps. Leave a breath after the twist.
- If a shot fails, keep the other three. Confirm the original task's status before spending on a replacement. A card can report done yet download HTML; file validation must pass. See the recovery section of `PROJECT.md` before clearing a receipt or retrying.

Rebuild the shipped episode with no Flowith calls (fetch its takes once with `python3 get_media.py fruit-drama` from the repository root):

```sh
python3 scripts/fruit.py --render example/return-my-dad --out ./return-my-dad
```

The editable recipe, raw takes, and manual timings are in `example/return-my-dad/`. Code is MIT; sample media and third-party fonts/model files are credited separately.

## One-click version

People who don't want to install anything can make one from the Flowith template: https://flowith.io/community/fruit-drama-one-line-one-twist?utm_source=github&utm_medium=skill&utm_campaign=viral-shorts-kit&utm_content=fruit-drama
