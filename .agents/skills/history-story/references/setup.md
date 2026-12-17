# Run History Story from a shell

Use Python 3.10–3.13, FFmpeg with H.264 encoding (`libx264`) and ffprobe. Install the Python packages in `requirements.txt`, preferably in a virtual environment **outside the canvas**. No GPU is needed: two 80-second films render in about two minutes on ten cores and about ten on two. Set `CJK_FONT` to a path to a bold Simplified Chinese font if none of the installed defaults is found (for example Noto Sans CJK SC Bold). Poppins ExtraBold, Lilita One and DM Serif Display ship with their OFL licenses. Whisper downloads the public multilingual `small` weights once; `HISTORY_MODEL_CACHE` optionally sets a local model directory. Subsequent jobs cache ASR timings by audio hash.

For the one-name mode, install and sign in to the Codex CLI (used for the research and the structured script). It is launched read-only; it cannot submit image jobs. Install Node 18+, then use `node scripts/cw.mjs login --agent codex` once and `node scripts/cw.mjs canvases` to find the intended canvas. Set `HISTORY_CANVAS` to its UUID. Don't put account files, session tokens or spend limits in `story.json`. The job estimates prices through Flowith before generation. Native price/approval limits still apply; if the platform requires approval, authorize its budget and rerun with `--budget BUDGET_ID` (or `HISTORY_BUDGET`). `--max-credits N` refuses to start when the live quote is higher.

`--story checked.json --plan-only --job episode-work` validates a script and writes `requests.json` and `sources.md`. Files in the job folder are named after the request: `S04.png` is a key frame, `S04-plate.png` its background without the figures, `S04-ice.png` a cut-out on flat colour, `S04-ice-1.png` its first new expression, `S04-sailor-blink.png` the closed eyes, `voice-en.mp3` and `voice-zh.mp3` the narrations. With those in place:

```sh
python3 make.py --sheet    --job episode-work --out out   # two frames of every shot on one page, in seconds
python3 make.py --assemble --job episode-work --out out   # the films
```

Look at `out/sheet-en.jpg` first. The engine lines each cut-out up with its key frame, trims what the key frame shows in front of it, and fills only the hole behind it from the plate. When something still sits wrong, correct it in `episode-work/stage.json` instead of buying a new drawing:

```json
{"S04": {"focus": [0.5, 0.4], "layers": {"ice": {"nudge": [0, 0.03], "act": "float"}}}}
```

`nudge` moves a layer (share of width, share of height). `near` `front` or `set` decides whether it floats in front of the background or stands in it. `joint` [x, y, x2, y2] swings the part beyond a shoulder or hinge, `arc` degrees wide, `rate` times a second. `drift` [dx, dy, scale] lets something walk off. `whole` true keeps parts the engine would trim. Any field of a scene can be overridden the same way.

`media-state.json` retains card refs, paid task IDs and receipts. On a network interruption, resume in the same folder. If a submission timed out before a task ID was known, check the titled card first; re-send only after checking that it wasn't charged, or download and place the completed asset yourself. Don't automatically retry paid jobs. A cut-out that fails is left in the background, a missing expression keeps the first one; `--no-fallback` stops instead. If the voice differs substantially from the script, the job stops with a reviewable error.

`cut.json` in the job holds the edit. Each shot has its start `t`, scene, `view` (wide, mid, close), camera, and the times of entrances and expressions. Edit it and run `python3 make.py --cut episode-work/cut.json --out out` to re-render without conforming again.
