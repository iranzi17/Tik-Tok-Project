"""Fetch pinned public Mbaza/NVIDIA research inputs; no inference APIs or charges."""
import concurrent.futures
import hashlib
import threading
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
NVIDIA_REV = "a43ffd01cb002b23a98c97c3c5a231e24a57fa71"
MBAZA_CODE_REV = "161c350f7621e7cfcc915db807c0bffab97bf1e8"
MODEL_REV = "d0d3497a6f027348d513e3d2e993198a8d393ca6"
FILES = [
    ("kinyarwanda_fastpitch_checkpoint_2000.pt", 554995331,
     "5209cebfb30f43c7744541993da2b3422506322bf6da02d404b5e679daa54429"),
    ("nvidia_waveglow256pyt_fp16.pt", 1055053279,
     "96a639ba2177f6605952f76c469fd9e089573057f56303d1ffbca98818f7f249"),
]


def fetch(url, destination):
    response = requests.get(url, timeout=90)
    response.raise_for_status()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(response.content)


def main():
    source = ROOT / ".tools/mbaza-source"
    tree = requests.get(
        f"https://api.github.com/repos/NVIDIA/DeepLearningExamples/git/trees/{NVIDIA_REV}?recursive=1",
        timeout=90,
    )
    tree.raise_for_status()
    prefix = "PyTorch/SpeechSynthesis/FastPitch/"
    for item in tree.json()["tree"]:
        name = item["path"]
        if not name.startswith(prefix) or not name.endswith((".py", "LICENSE")):
            continue
        relative = Path(name[len(prefix):])
        if ".." in relative.parts:
            raise ValueError("Invalid upstream path")
        destination = source / relative
        if not destination.exists():
            fetch(f"https://raw.githubusercontent.com/NVIDIA/DeepLearningExamples/{NVIDIA_REV}/{name}",
                  destination)
    base = f"https://raw.githubusercontent.com/MBAZA-NLP/mbaza-tts-rest-api/{MBAZA_CODE_REV}/"
    for name in ["fastpitch/common/text/cleaners.py", "fastpitch/common/text/symbols.py",
                 "app/apis/fastpitch/kinyar_transliterations.csv"]:
        destination = ROOT / ".tools/mbaza-text" / Path(name).name
        fetch(base + name, destination)
        if name.endswith(".py"):
            (source / "common/text" / Path(name).name).write_bytes(destination.read_bytes())
    for name, old, new in [
        ("common/stft.py", "pad_center(fft_window, filter_length)", "pad_center(fft_window, size=filter_length)"),
        ("common/audio_processing.py", "librosa_util.pad_center(win_sq, n_fft)",
         "librosa_util.pad_center(win_sq, size=n_fft)"),
    ]:
        path = source / name
        path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    folder = ROOT / ".tools/models/mbaza"
    folder.mkdir(parents=True, exist_ok=True)
    for name, size, expected in FILES:
        target = folder / name
        if not target.exists():
            partial = target.with_suffix(".partial")
            with partial.open("wb") as stream:
                stream.truncate(size)
            lock = threading.Lock()

            def block(start, filesize=size, filename=name, output=partial, write_lock=lock):
                end = min(filesize, start + 8 * 1024 * 1024) - 1
                url = f"https://huggingface.co/mbazaNLP/kinyarwanda-tts-model/resolve/{MODEL_REV}/{filename}?download=true"
                response = requests.get(url, headers={"Range": f"bytes={start}-{end}"}, timeout=(30, 120))
                response.raise_for_status()
                expected_range = f"bytes {start}-{end}/{filesize}"
                if (response.status_code != 206 or response.headers.get("Content-Range") != expected_range
                        or len(response.content) != end - start + 1):
                    raise ValueError("Unexpected checkpoint range response")
                with write_lock, output.open("r+b") as stream:
                    stream.seek(start)
                    stream.write(response.content)

            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(block, range(0, size, 8 * 1024 * 1024)))
            with partial.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                    raise ValueError("Checkpoint hash mismatch")
            partial.replace(target)
        with target.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError("Cached checkpoint hash mismatch")
        print("Verified", target)


if __name__ == "__main__":
    main()
