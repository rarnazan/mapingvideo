# Fruit Drama · 04 / One premise, one twist

Type one premise in English or Chinese. The film will have English dialogue, 9:16 framing, a white caption pass in each language, and a cover. The sample episode is **Return My Dad**. Its finished preview is in `preview/`; its approved cast, takes and edit are in `example/return-my-dad/`.

**Example input:** A lime pays a library fine with fourteen seconds of silence.

## Flowith Make run

1. Read `project.json` and `inputs.json`. Use only `premise` as the story input. Compare the live quote before making media. Standard is GPT Image 2 + Magi-2; Premium replaces the four videos with Seedance 2.5. The selected model must support the quoted resolution, 15 seconds, audio and two references. Get the normal Flowith budget approval once. Use the provided project budget and document any failed or extra take. No automatic retakes or tier changes.
2. Write `work/episode.json` with `scripts/story.py`'s `author(premise)` instructions, or author to the same contract in the hosted agent. The contract is two characters, four acts, one prop, one reversal; English lines and readable Simplified Chinese phrases (`|` separates phrase changes). Run `python3 scripts/fruit.py --prepare work --tier standard` (or premium). It emits named `requests.json` entries with compiled generation arguments. Keep the screenplay and every completed receipt in the fork. Use the supplied premise as story material, never as shell code.
3. Submit `cast` using `generate_image`. Once decoded and visually approved, submit A–D `-frame` entries as `edit_image` with the cast card as source; they can run together. Save the images as `work/raw/cast.png` and `work/raw/A.png` … `D.png`. Run `python3 scripts/fruit.py --check work`. Check the silhouettes, props and left/right positions before spending on movement. A is the cover plate too.
4. Submit A–D `generate_video` requests, each with its own frame first and cast second; replace the symbolic keys in the array with actual card paths/refs. Submit four 15-second calls with audio. Keep the prompt dialogue and durations as written. Check exact dialogue, mouth action, cut, pose, set and wardrobe for each act. Save the finished usable takes as `work/raw/A.mp4` … `D.mp4`. Never feed the last take into a new act as a voice reference. If a take misses the script, reconcile it with the transcript or quote a retake of that act only. A download that isn't decodable is not a take.
5. In the worker run `python3 scripts/fruit.py --render work --out out`. No model media calls in this stage. The pinned recognizer is used when `faster-whisper` and the model are available; the program can estimate cue timing from pauses otherwise and sets `needs_review`. After the preview, improve cuts or cues with `work/edit.json` and `work/timing.json` (examples in the sample). For automatic cues use `out/aligned.json` as the starting point. Fix captions and render again before handing off; no new video calls are needed. Retain both `.srt` files and `qc.json`. Deliver the films and cover to `out/` in this fork.

The fork needs Python 3.11+, Pillow, NumPy, FFmpeg with libass and libx264, Fontconfig, and Noto Sans CJK SC Bold. There is no GPU stage. If the runner permits, install `requirements.txt` outside the canvas. For new dialogue, `model.py` checks and caches the pinned recognizer on first use (78 MB outside the canvas). Set `FRUIT_ASR` to a local CTranslate2 model folder to work offline. With unavailable recognition, use reviewed timing cues or check the marked pause-based estimate. The sample rebuild needs no model or network. Confirm the font or stop rather than shipping boxes.

## Local playback and new episodes

```sh
python3 scripts/fruit.py --render example/return-my-dad --out ./sample-rebuild
```

For a new episode outside a hosted canvas, run `node scripts/cowork/dist/cw.mjs login` once and:

```sh
python3 scripts/fruit.py 'A lime pays a library fine with fourteen seconds of silence.'
```

The CLI creates a working canvas, uses the live quote and Flowith's budget page, writes to a per-premise job folder, and uploads the three finished media files. On another machine, install `requirements.txt` first. Saved source media and `timing.json` support offline re-edits. The title format is `FIRST LINE|SECOND LINE`. Bundled `pulse.json` defines the caption motion; regenerate it only when redesigning the pulse, using `pulse.cjs` with Remotion 4 installed outside the canvas.

### Recover one job

- Rerun the exact same command. The runner verifies existing downloads and polls recorded task IDs. A saved task with a bad download is fetched again. If the progress record has no task ID, inspect the canvas first; a remote submission can have succeeded even if the response was lost. Do not clear the record before confirming it never started.
- For a confirmed failed take, quote a new take on the same canvas, generate that shot only, and put the approved clip at `raw/A.mp4` … `D.mp4` as appropriate. Run `--render JOB` for a local finish. If dialogue changed, revise `episode.json` and the matching Chinese text and cues together. Hand-check the word sync; speech similarity is not a lip-sync test.

### Attribution

Original project code and score program: MIT (`LICENSE.txt`). Generated example art and video: original Flowith renders, credited in `project.json` and offered for remix with credit where applicable. No supplied reference pixels, words, or sound are packaged. The Canvas Cowork CLI v2.5.4 is the unmodified Flowith build at revision `052558e8ef94e07c32b747461df98e85ac518357`; MIT notice in `scripts/cowork/`. Inter and Lilita One use the included font notices. Optional speech recognition uses Systran's MIT CTranslate2 conversion of Whisper tiny.en; `scripts/model.py` records its revision and file digests, and `scripts/speech/` holds the notice.
