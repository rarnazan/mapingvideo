---
name: ball-escape
description: Render a deterministic 9:16 bouncing-ball escape film with rotating glass rings, collision-played music, a star-shaped loop ending and a matching cover. Use for a fresh simulation or a change of title, color palette, melody or seed. CPU only.
---

# Ball Escape · Open Toolkit 05

Run from this folder. For installation as a named skill, copy the entire folder as `ball-escape/`, keeping `scripts/fonts/` in place. Python 3.11–3.13, FFmpeg with libx264 and AAC, and ffprobe must be on PATH. Install dependencies once with `python3 -m pip install -r requirements.txt`. The renderer itself runs offline.

```sh
python3 -B scripts/make.py --title 'CAN IT ESCAPE 100 RINGS?' --palette aurora --melody twinkle --seed 105 --out out
```

The command writes `film.mp4` (1080 × 1920, 60 fps, 51 s, stereo), `cover.jpg`, `events.json` and `qc.json`. Give each new take its own `--out` folder. `--draft` renders the same event timeline at 360 × 640 and 30 fps. `--keep-master` adds a title-free, scored `orbit.mp4` for future retitling. The community edition uses that master directly.

- **Title:** One literal line, up to 42 characters. Use English or Chinese, ideally under 28 Latin or 14 Chinese characters, without emoji. Preserve the user's capitalization. Example: `--title '小球能逃出100层圆环吗？'`. When automating, pass the title as an argument, never as shell source.
- **Color:** `aurora`, `ember`, `lagoon` or a comma-separated cycle of at least three six-digit RGB hex values, e.g. `--palette '7BFFF0,238BFF,9848FF,FF4488'`. The first ball stays gold for tracking.
- **Score:** `twinkle`, `joy`, `frere` or a repeating comma-separated MIDI sequence from 42 to 83, e.g. `--melody '60,64,67,72,67,64'`. Use original or cleared melodies. The music box transposes the lead up five semitones; the collision times supply the rhythm. A fixed five-second coda follows the escape.
- **Seed:** An integer. Try `244` for an earlier break, or `105` for the even opening. `--events-only` writes a cheap deterministic simulation trace. For seed 105 on the tested Linux build, expect 329 wall and 115 pair contacts, 70 passes, 30 impact breaks and 9 births. Time in the film is `tick / screen_ticks_per_second`.

For a new look, use `--draft` first. Check that the title fits on screen, impacts produce taps, the counter reaches zero at 46 s, the star reads at 48 s and the last frame cuts back to the first in motion. Deliver a full render only after every `qc.json` check passes. The result needs no additional music track.

The simulation is in `physics.py`; `graphics.py` draws the optical effects and post-release choreography. `music.py` reads the event log, `render.py` pipes frames to FFmpeg, and `title.py` / `finish.py` typeset, encode and verify the delivery. Code: MIT. Included font notices: `scripts/fonts/OFL.txt`.

## One-click version

People who don't want to install anything can make one from the Flowith template: https://flowith.io/community/can-it-escape-100-rings?utm_source=github&utm_medium=skill&utm_campaign=viral-shorts-kit&utm_content=ball-escape
