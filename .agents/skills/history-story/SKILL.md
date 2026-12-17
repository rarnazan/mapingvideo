---
name: history-story
description: Turn one real historical person or event into an illustrated 60–90 second history short in English and Mandarin, animated in layers from still drawings without a video model, with source notes, word-timed yellow captions and two vertical covers. Use for a new sourced short or to re-edit an existing History Story episode.
license: MIT
---

## How it works

Each scene is one drawing. An image model takes it apart: every figure alone on flat green, the place behind it, and a new expression where the story turns. Code cuts the figures out, lines them up with the drawing to the pixel, trims whatever the drawing shows in front of them, and films the stack with a moving camera. No video model, no drifting faces, no shake. A fix costs one drawing, not one clip.

## Make a short

From this directory, after one-time setup in `references/setup.md`:

```sh
python3 make.py "Frederic Tudor" --out history-output
```

- **On Flowith:** follow the stages in `PROJECT.md`. Save native results in the job folder under the names in `requests.json`, look at `--sheet`, then `--assemble`.
- **In a terminal:** the one-name command researches through a signed-in Codex CLI with web search, then queues the priced drawings and voices through a signed-in Flowith CLI. Pass the canvas ID in `HISTORY_CANVAS`. It saves the plan and prompts before charging; reuse the same `--job` to resume. `--plan-only` stops after writing that plan. `--story` accepts a checked script and skips the research call.
- **Rebuild the sample, no account:** `python3 get_media.py history-story` from the repository root, then `python3 make.py --demo --out tudor-rebuild`. `--demo --sheet` draws the review page only. `--preview` renders 432 × 768 proofs.

## What decides the quality

Read `references/director.md` before writing. It covers both halves: the story (compare the popular version to the evidence, write both languages against the same twelve beats, cite each claim) and the stage (what becomes a layer, how it acts, how it enters, where the camera goes).

- **One thing happens in each scene.** A net comes down, a gate slams, a cube drops into a glass. Everything else breathes quietly.
- **Motion is continuous.** Don't add wobble, stepped frame rates or random shake for a hand-made look. Stacked up they read as a fault.
- **Expressions are drawings.** Order a new face instead of stretching the old one.
- **Look at the sheet before rendering.** Two frames of every shot in seconds. Fix positions, focus and acting in `stage.json`, free of charge.
- **Stage around the limits.** Nobody turns around or walks in this method. Cut from before to after, or show the result.

Use the actual narration clock to place cuts and cues. For doubtful caption matches, correct the verified script or take, never use an ASR spelling as a historical correction. Captions sit near 80% of frame height; keep eyes, hands and necessary props clear of that line. If the factual spine or subject is unclear, stop before commission. Legal/source notes go in `sources.md`, separate from the film.

## One-click version

People who don't want to install anything can make one from the Flowith template: https://flowith.io/community/one-person-one-true-story-2d-history-short?utm_source=github&utm_medium=skill&utm_campaign=viral-shorts-kit&utm_content=history-story
