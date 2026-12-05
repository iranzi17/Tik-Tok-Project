"""Download pinned public inference source and checkpoint. No paid services."""
import hashlib
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_REVISION = "c28db6bfb6b80666583717c87e8edaa2a8f384d5"
MODEL_REVISION = "b4442362fba265bfa4da47420b405d78e5239a99"
MODEL_SHA256 = "e7fcd3d65046405a327a8d1ec73e7b66209eec903ba5219aaf6afc2a4ba8b041"


def download(url, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".partial")
    with urllib.request.urlopen(url, timeout=120) as response, partial.open("wb") as target:
        while chunk := response.read(1024 * 1024):
            target.write(chunk)
    partial.replace(path)


def main():
    source = ROOT / ".tools/kinya-flex-source"
    url = f"https://api.github.com/repos/c4ir-rw/ac-ai-models/git/trees/{SOURCE_REVISION}?recursive=1"
    with urllib.request.urlopen(url, timeout=60) as response:
        tree = json.load(response)
    prefix = "DeepKIN-AgAI/"
    for entry in tree["tree"]:
        name = entry["path"]
        if not name.startswith(prefix):
            continue
        relative = name[len(prefix):]
        if not (relative.endswith(".py") or relative in {"LICENSE", "README.md"}):
            continue
        if ".." in Path(relative).parts:
            raise ValueError("Unexpected upstream path")
        path = source / relative
        raw = f"https://raw.githubusercontent.com/c4ir-rw/ac-ai-models/{SOURCE_REVISION}/{name}"
        if not path.exists():
            download(raw, path)
    (source / "UPSTREAM_COMMIT").write_text(SOURCE_REVISION, encoding="utf-8")
    checkpoint = ROOT / ".tools/models/kinya-flex/kinya_flex_tts_base_trained.pt"
    if not checkpoint.exists():
        download(f"https://huggingface.co/C4IR-RW/kinya-flex-tts/resolve/{MODEL_REVISION}/{checkpoint.name}",
                 checkpoint)
    with checkpoint.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    if checksum != MODEL_SHA256:
        raise ValueError("Checkpoint SHA256 does not match the pinned publisher LFS object")
    print("Verified checkpoint:", checkpoint, checksum)


if __name__ == "__main__":
    main()
