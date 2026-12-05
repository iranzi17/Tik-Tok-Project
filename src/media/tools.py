import json
import logging
import os
import shutil
import subprocess
from pathlib import Path

log = logging.getLogger(__name__)


def binary(name: str) -> str:
    local = Path(__file__).resolve().parents[2] / ".tools" / f"{name}.exe"
    configured = os.getenv(name.upper()) or shutil.which(name) or (str(local) if local.exists() else None)
    if configured:
        return configured
    if name == "ffmpeg":
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    from static_ffmpeg import run

    return run.get_or_fetch_platform_executables_else_raise()[0 if name == "ffmpeg" else 1]


def execute(args: list[str]) -> str:
    result = subprocess.run(
        args, check=False, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if result.returncode:
        raise RuntimeError(result.stderr[-6000:])
    return result.stdout


def ffmpeg(*args: str) -> str:
    return execute([binary("ffmpeg"), "-hide_banner", "-nostdin", "-y", *map(str, args)])


def probe(path: Path) -> dict:
    return json.loads(
        execute([binary("ffprobe"), "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)])
    )
