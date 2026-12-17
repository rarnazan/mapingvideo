---
name: pip-3d-story
description: Make a 45–60 second portrait Blender story from an everyday “why” question using Pip, the tangerine passenger. Includes an editable cabin, cutaway scenes, bilingual narration, word-synced captions, a miniature prop builder and decoded-video checks. Use for original short explainers, not for a literal recreation of another cartoon.
---

# Pip • a question in seat 12A

Start with one question. Answer it in its language (English or Mandarin) unless another cut was requested. Run the commands below from this folder. To install the skill, copy this whole folder with the name `pip-3d-story`. Its assets are relative to the scripts; keep the folder intact.

**Tools:** Blender 5.3 with Cycles, FFmpeg/ffprobe with libx264 and ebur128, Python 3.11+ with NumPy. For new narration install `python3 -m pip install -r assets/requirements.txt`. Use a virtual environment if needed. The window film includes both studio performances; its remake runs offline. New lines use the online Edge speech service and send it only the spoken text. For a better voice, add `--validate` to get `out/voice.txt`, make that voice-over on Flowith (Seed Audio 1.5), and render with `--take voice.mp3`. No paid video or image model is needed.

## Make a film

```bash
python3 assets/make.py 'Why is there a tiny hole in an airplane window?' --lang both --plate assets/clean.mp4 --out out/window
```

This reproduces the editorial workflow from the 1080p Blender negative. That file and the editable cuts are large: fetch them once with `python3 get_media.py 3d-story` from the repository root. For a fast 720p remake, omit `--plate`. For a different topic with its own demonstration:

```bash
python3 assets/make.py 'Why is the sky blue?' --out out/sky
```

`--lang en|zh|both` overrides language detection. `--draft` produces 360×640 proofs. `--save-edit` adds a Blender edit, a stereo mix and intermediates; keep these outside the delivery folder unless requested. Output includes `Pip-EN.mp4` or `Pip-ZH.mp4`, SRT, source notes in `story.json`, QC and a contact sheet. Use a fresh destination per question.

## When the question changes

1. Compare the question with the two included episodes in `assets/episodes/`. For a new subject, **you are the writer**. Read `assets/writer.md` for the shot catalog, evidence and JSON format. Read at least one primary source directly. Verify each causal claim against it. Write `plan.json` in your work directory; the user should not have to write a script. Do not pass an unverified plan to speech. If evidence is insufficient, say what is missing. The validator checks structure, not truth.
2. Reuse reactions and appropriate demonstrations. Design small missing diagrams with the `models` grammar. Do not illustrate unrelated science with the airplane pressure sequence. Use 9–13 short beats, one visible cause per beat, and a visual payoff. Plan to change camera or action within each long line. Read `assets/episodes/sky.json` for an example. Keep the original question in `question`.
3. Run `python3 assets/make.py 'YOUR QUESTION' --plan plan.json --out out/new`. To check a plan without rendering add `--validate`. Pass the question as a single argument, never executable shell text. On a length error change only the lines needed to fit 38–68 seconds of raw speech. Rerun once; unchanged lines are cached locally. After a second failure report the failed step and preserve the plan. No silent fallback to a different topic or a paid voice.
4. Check `*-qc.json` and view `*-shots.jpg`. Inspect the actual hook, the explanation and the last beat in the MP4. Confirm that the language, words, visible mechanism and attribution match. Fix only an affected shot or line before delivering. Do not call a diagram a simulation.

**Standalone automation.** For arbitrary topics without an agent in the conversation, configure `PIP_WRITER` once with the JSON argument list of a trusted, already installed, research-capable text CLI. The adapter sends `writer.md` and the quoted question on stdin and expects pure JSON on stdout. Example for a configured Claude Code installation: `export PIP_WRITER='["claude","-p","--tools","WebSearch,WebFetch","--allowedTools","WebSearch,WebFetch","--output-format","text"]'`. Provider usage is separate. Then `python3 assets/make.py 'Why do rainbows form?' --out out/rainbow` is the single command. Verify the returned evidence before publication. Without a writer or an approved plan, new subjects stop before generation. Hosted `--inputs` mode always uses the host agent or a bundled story, never this environment hook.

## Revise the Blender work

- `assets/Pip-12A.blend`: the actual 1,419-frame Cycles set. Jump by camera markers. Head, pupil aim, brow, leaf, mittens, seat buckles and the three panels have independent animation. The first three collections hold the passenger, snack and cabin. `assets/Lab.blend` holds eight more demonstrations.
- `assets/cuts/en.blend` and `zh.blend`: open in Blender's Video Sequencer. Track 1 is `../clean.mp4`; track 2 remaps time, 3 is the matching WAV, 4–5 are editable words. Render Animation exports the edit next to the project. `assets/voice/` holds separate unprocessed takes and times; `score.py` creates music and effects. A new voice needs new boundaries.
- `assets/rig.py` contains shared lighting, materials and camera helpers. `studio.py` creates this episode; `theatre.py` creates the demo stage. To render a proof: `blender -b --python-exit-code 10 -P assets/studio.py -- --proof 0.35,3,15,22,31,41 --width 360 --samples 5 --out proof`. To rebuild all frames, use `--range 1:1419 --width 1080 --samples 24 --out frames` instead, adding `--gpu` only on an available OptiX device. Use an empty frame directory if you changed the scene, since existing frames are preserved. Encode with `ffmpeg -framerate 30 -start_number 1 -i frames/f_%04d.jpg -vf 'scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p' -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:v libx264 -crf 13 new-plate.mp4` and pass the new plate to the first command.
- For a new cover reuse a clean reaction shot with breathing room. `assets/cover.py` rebuilds this episode's two covers. Keep the subject and title inside a centered 3:4 crop; inspect at phone size.

See `LICENSE` and `CREDITS.md` for reusable art, code, fonts and voice terms.

## One-click version

People who don't want to install anything can make one from the Flowith template: https://flowith.io/community/pip-asks-why-a-3d-short?utm_source=github&utm_medium=skill&utm_campaign=viral-shorts-kit&utm_content=3d-story
