---
name: map-facts
description: Make a narrated vertical geography short from one topic. Use for map-fact Reels, satellite explainers, place comparisons, date-line stories and great-circle routes with animated labels, captions, cover and evidence. Includes English and Mandarin Diomede masters and a CPU renderer.
---

# Map Facts · 01

Take **one topic, or a whole brief**. A country, two cities, or a geography question is enough; a longer brief with an angle, facts, places or a script is better. Use what the user wrote. Use English narration by default; use a `lang: "zh"` story for a requested Mandarin remix. Never ask for coordinates, a script, a voice or a map when a short topic is all you get.

**Run from this directory**, or use the full path to `make.py`. Use Python 3.11–3.13 on Linux, FFmpeg with libx264, ffprobe, pip and venv. First run installs missing packages in `~/.cache/map-facts/env`. Without `--take`, new scripts go to the online Edge speech service, with word times and MP3 cached in `~/.cache/map-facts`; no key required. Existing sample audio is local. Original code is MIT; retain `LICENSE` and `SOURCES.md`. For skill discovery, copy this whole folder as `map-facts` into the host's skills directory.

```sh
python3 make.py 'Chile' --out out/chile
python3 make.py 'Tokyo to San Francisco' --out out/pacific
python3 make.py Diomede --lang both --out out/islands
```

Each line is a complete run. `--width 1080` for final HD, `720` for the fast default on new topics, `360` for a proof. A bare name generates a shape puzzle for the largest ring in Natural Earth. Two matched cities make a spherical midpoint story. Check homonyms against `calculation.places`: the index prefers the largest namesake. `--plan` writes `story.json` and `voice.txt` without voice or render. The Diomede branch uses the bespoke two-clock sequence and local recordings. Use `python3 check_time.py` before changing its examples.

## One question, one verified answer

For a specific question, a non-atlas topic, or an angle other than those presets, **you are the story editor**. Do not send a full question to the country matcher and accept a different topic. Research the answer, write `story.json` yourself and run:

```sh
python3 make.py --story story.json --out out
```

1. Use public-domain geography and data only. Prefer a primary government observation, tzdata or a calculation on the bundled Natural Earth data. Keep direct source URLs, coordinates, units, assumptions, reference date and arithmetic. Check dates at the actual instant. If the premise is false, make that the reveal. If uncertain, narrow the claim to what can be substantiated.
2. Start with the surprising view. Locate it, mark it, make the comparison visible, show a counterexample or boundary condition, return to the opening question. Aim for 7–10 beats, 145–160 English words or 220–255 Chinese characters. Check the actual duration after synthesis. Spell out tricky numbers in speech and keep labels short. Use the language's own cadence.
3. Copy the shape of `examples/chile/sources.json` or `examples/pacific/sources.json`. Set `title`, `hook`, `center` as `[east longitude,north latitude]`, exact `country` key from `assets/atlas.json`, `sources` (HTTPS list), `calculation` (free-form audit notes) and 4–14 `scenes`. Each scene needs a nonempty `label`, one spoken `line`, `source` (zero-based indices), and `mode`. `target` emphasizes the outline; `outline`, `height`, `width` draw a schematic box; `pin` uses `points:[[lon,lat]]`; `route` connects two points; `cross` is a schematic vertical divider. Center on the country. For regional topics set `world:true` and use `pin`, `target` and `route` only, all points on the visible hemisphere. A world route is exact for a single pair centered on its spherical midpoint. Other connectors are schematic. The renderer checks structure and visibility; you verify factual support.
4. Inspect the saved QC JSON and SRT, then get a contact sheet. Fix clips, off-screen labels, abrupt pauses or inconsistent arithmetic before handoff. Keep the MP4, cover, SRT, `sources.json` and QC file. Reuse the same script and voice to hit the narration cache. If network speech fails after the client's retries, preserve the brief and report the failed step; never substitute another topic or pass a silent video as finished.

```sh
ffmpeg -v error -i out/film.mp4 -vf 'fps=1/5,scale=225:-2,tile=4x3' -frames:v 1 out/check.jpg
```

## Direct the camera

The film is shot with a real camera over the globe. It opens in space, dives to the first scene, and never stops moving. Each `mode` has a default move. Override it per scene with `camera`:

```json
{"mode": "pin", "label": "Suez", "points": [[32.55, 29.97]], "line": "…", "source": [0],
 "camera": {"move": "dive", "zoom": 1.3, "pitch": 55, "heading": 40}}
```

| `move` | What happens | Good for |
|---|---|---|
| `orbit` | circles the place while pushing in | `target`, `outline` |
| `dive` | falls from high up to one point | `pin` |
| `follow` | flies along the arrow, then pulls back to show all of it | `route`, `height`, `width` |
| `top` | looks almost straight down | `outline`, `cross`, comparing shapes |
| `pullback` | leaves the ground and ends on the whole planet | the last scene |

`zoom` 0.4–3 (1 fits the subject), `pitch` 0–62 degrees of tilt, `heading` degrees of turn. Change the move from scene to scene, keep at most two `top` scenes, and end on `pullback`. A country in focus rises out of the map by itself. Numbers in `height`, `width` and `route` labels count up.

## Flow mode: a still map that changes on the word

Set `"flow": true` and the camera holds a top-down view; motion comes from the map instead. Each scene's `camera` may give `center` and `fit` (points to frame). Give scenes `beats`, each tied to a word of that scene's line (prefix, case and suffix ignored) or to seconds from the scene start:

```json
{"at": "Maan", "do": "fill", "id": "south", "region": {"country": "Jordan", "clip": [["lat", "<", 30.45]]}, "color": "#ce1126"}
{"at": "sınır", "do": "line", "id": "l25", "points": [[34.98, 29.47], [36.45, 29.47]], "dash": true, "dur": 1.6}
{"at": "sabitler", "do": "stamp", "id": "gec", "text": "GEÇİCİ", "pt": [37.0, 29.5], "dy": 75, "rot": -8}
{"at": "silinir", "do": "remove", "ids": ["l25", "gec"]}
```

`do` is one of `fill` (country, clipped country or `poly`), `line`, `arrow`, `stamp`, `ring`, `cross`, `year` (moves the bar from story-level `"timeline": {"years": [...]}`), `remove`. Elements stay until removed. `"base": false` leaves the focus country unpainted so beats can build it. A missing word stops the build; gaps over 5 s without a new event are reported (`Story.gaps()`). Every beat gets its own generated sound effect (`"sfx": false` turns them off). `"note"` prints a small caveat line, for example when borders are schematic.

Scene `camera` may set `"max_r"` (default 9000) to zoom closer than about 1°; the satellite texture softens past ~20000.

`"rate"` (story key, e.g. "-5%") sets the Edge TTS speaking rate, to land a target length without padding the script. `"sfx_gain"` (story key, default 1.0) scales every sound effect; 0.6 is about 4 dB quieter.

## Audio check

After encoding, `render` checks the mix without ears (`audio_check.py`) and writes `film-audio.json`, `film-spec-1..3.png` and `film-closeups.png`: spectrograms of voice, effects and mix with every event marked, per-event audibility in the effect's own bands, a warning when an effect covers the 1–4 kHz speech band under loud voice, and a speech test that transcribes the voice alone and the mix and compares both with the script. The summary lands in `film-qc.json`. It reports and never blocks. `--no-asr` skips the speech test (about a minute); `--no-audio-check` or `"audio_check": false` skips it all.

## Voice

`--plan` writes `out/voice.txt`, the exact prompt for a Flowith voice-over (`generate_audio`, voiceover, Seed Audio 1.5). Save the result and pass it with `--take voice.mp3`. Captions keep your spelling; only the timing comes from the recording. Without `--take` the film uses the online Edge voice.

For a new custom graphic, add the mode in `story.validate` and `Story.frame`. `art.py` supplies timed labels, shadows, flags, pointers and per-word captions in 1080×1920 design units. `episode.py` shows how to attach the same graphics to independent language timelines. Keep audio events tied to speech marks, not a fixed frame count.

## One-click version

People who don't want to install anything can make one from the Flowith template: https://flowith.io/community/map-facts-one-place-one-short?utm_source=github&utm_medium=skill&utm_campaign=viral-shorts-kit&utm_content=map-facts
