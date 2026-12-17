"""Cache the pinned MIT recognizer without writing weights into the canvas."""

import hashlib
import os
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen

MODEL = "Systran/faster-whisper-tiny.en"
REVISION = "0d3d19a32d3338f10357c0889762bd8d64bbdeba"
FILES = {
    "config.json": "14b1b421a90349bc551b881461426b561a874049cb9e4c4864f2ca384f6a7cc5",
    "tokenizer.json": "929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df",
    "vocabulary.txt": "ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf",
    "model.bin": "1a5afae06a4db91c975c9a9d78be5cc110ee4ea022ad57d55492e4550e936b2a",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def model_path(_root):
    if os.getenv("FRUIT_ASR"):
        return os.environ["FRUIT_ASR"]
    cache = Path.home() / ".cache" / "fruit-drama" / REVISION[:12]
    cache.mkdir(parents=True, exist_ok=True)
    for filename, expected in FILES.items():
        dest = cache / filename
        if dest.exists() and digest(dest) == expected:
            continue
        try:
            with tempfile.TemporaryDirectory(dir=cache) as t:
                tmp = Path(t) / filename
                req = Request(
                    f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{filename}",
                    headers={"User-Agent": "fruit-drama/1"},
                )
                with urlopen(req, timeout=25) as response, tmp.open("wb") as out:
                    count = 0
                    for chunk in iter(lambda: response.read(524288), b""):
                        count += len(chunk)
                        if count > 90_000_000:
                            raise ValueError(
                                "Unexpectedly large speech weight download"
                            )
                        out.write(chunk)
                if digest(tmp) != expected:
                    raise ValueError("Speech file checksum mismatch: " + filename)
                tmp.replace(dest)
        except OSError as error:
            raise RuntimeError(
                "Speech model download unavailable. Set FRUIT_ASR to a local tiny.en model or use the saved timing.json."
            ) from error
    return str(cache)
