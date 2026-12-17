"""Offline picture pass; import Skia only when rebuilding the simulation."""

import subprocess as sp
import time


def picture(run, seed, palette, width, fps, path):
    from graphics import Scene, DURATION

    s = Scene(run, palette, width, seed)
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-video_size",
        f"{s.W}x{s.H}",
        "-framerate",
        str(fps),
        "-i",
        "pipe:0",
        "-an",
        "-vf",
        "scale=out_color_matrix=bt709:flags=accurate_rnd,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-g",
        str(2 * fps),
        "-threads",
        "4",
        "-movflags",
        "faststart",
        str(path),
    ]
    t = time.monotonic()
    with sp.Popen(cmd, stdin=sp.PIPE) as proc:
        for f in range(fps * DURATION):
            proc.stdin.write(memoryview(s.frame(f / fps)))
            if f % (5 * fps) == 0:
                print(
                    f"{f}/{fps * DURATION} frames | {time.monotonic() - t:.1f}s",
                    flush=True,
                )
    if proc.returncode:
        raise RuntimeError("Picture encoding failed")
    print("Picture:", round(time.monotonic() - t, 1), "s", flush=True)
