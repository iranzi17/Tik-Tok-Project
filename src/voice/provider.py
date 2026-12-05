import json
from pathlib import Path

from src.media.tools import execute, ffmpeg


class OpenVoiceProvider:
    """Calls the isolated local CPU model; never uploads reference audio."""

    def synthesize(self, text: str, output: Path, speed: float = 1.0) -> Path:
        root = Path(__file__).resolve().parents[2]
        private = root / "assets/voice_samples/personal"
        settings = json.loads((private / "settings.json").read_text())
        if not settings.get("consent"):
            raise PermissionError("Own-voice consent is required")
        interpreter = root / ".venv-voice/Scripts/python.exe"
        if not interpreter.exists():
            raise RuntimeError("Install the isolated voice environment first; see docs/VOICE_SETUP.md")
        reference = private / "cloning_reference.wav"
        if not reference.exists():
            reference = Path(settings["reference"])
        output = output.resolve()
        execute(
            [
                str(interpreter),
                "-X",
                "utf8",
                str(root / "src/voice/openvoice_local.py"),
                "--text",
                text,
                "--reference",
                str(reference),
                "--output",
                str(output),
                "--speed",
                str(speed),
                "--own-voice-consent",
            ]
        )
        ffmpeg("-i", output, "-c:a", "libmp3lame", "-q:a", "2", output.with_suffix(".mp3"))
        return output
