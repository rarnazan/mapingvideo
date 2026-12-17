"""Decode the deliverable. Reject silent, truncated or blank frames, verify caption intervals."""

import json, subprocess, re, sys, hashlib
from pathlib import Path
import numpy as np


def check(movie, cues=None):
    movie = Path(movie)
    p = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(movie)]
        )
    )
    videos = [x for x in p["streams"] if x["codec_type"] == "video"]
    sounds = [x for x in p["streams"] if x["codec_type"] == "audio"]
    assert len(videos) == len(sounds) == 1
    v = videos[0]
    snd = sounds[0]
    d = float(v["duration"])
    assert (
        45 <= d <= 60
        and v["width"] * 16 == v["height"] * 9
        and v["codec_name"] == "h264"
        and v["r_frame_rate"] == "30/1"
    )
    assert abs(d - float(snd["duration"])) < 0.09 and snd["codec_name"] == "aac"
    data = subprocess.check_output(
        [
            "ffmpeg",
            "-xerror",
            "-loglevel",
            "error",
            "-i",
            str(movie),
            "-vf",
            "scale=54:96,format=gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    frames = np.frombuffer(data, dtype="uint8").reshape(-1, 96, 54)
    means = frames.mean(axis=(1, 2))
    delta = np.abs(np.diff(frames.astype(np.float32), axis=0)).mean(axis=(1, 2))
    frozen = max([len(k) for k in "".join("1" if c < 0.18 else " " for c in delta).split()] + [0])
    assert len(frames) == int(v["nb_frames"])
    db = subprocess.run(
        ["ffmpeg", "-nostdin", "-i", str(movie), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stderr
    peak = float(re.findall(r"Peak:\s+([-.0-9]+) dBFS", db)[-1])
    loud = float(re.findall(r"I:\s+([-.0-9]+) LUFS", db)[-1])
    assert -23 < loud < -10 and peak < 0.5
    if cues:
        assert all(0 <= s < e <= d for _, s, e in cues)
        assert all(cues[i][2] <= cues[i + 1][1] + 0.00001 for i in range(len(cues) - 1))
    q = dict(
        file=movie.name,
        codec="H.264/AAC",
        resolution=[v["width"], v["height"]],
        frame_rate=30,
        frames=len(frames),
        seconds=d,
        sample_rate=int(snd["sample_rate"]),
        integrated_LUFS=loud,
        true_peak_dBTP=peak,
        blank_frames=np.flatnonzero(means < 5).tolist(),
        longest_near_static_run_frames=frozen,
        cues=len(cues or []),
        sha256=hashlib.sha256(movie.read_bytes()).hexdigest(),
    )
    print(q, flush=True)
    return q


if __name__ == "__main__":
    q = check(sys.argv[1], json.loads(Path(sys.argv[2]).read_text())["cues"])
    Path(sys.argv[3]).write_text(json.dumps(q, indent=2))
    assert not q["blank_frames"] and q["longest_near_static_run_frames"] < 33
