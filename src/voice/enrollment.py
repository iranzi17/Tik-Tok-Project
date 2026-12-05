import json
from pathlib import Path

from src.media.tools import ffmpeg, probe


def enroll(reference: Path, destination: Path, *, own_voice_consent: bool) -> dict:
    if not own_voice_consent:
        raise PermissionError("Explicit authorization for your own recording is required")
    if reference.suffix.lower() not in {".wav", ".mp3", ".m4a"}:
        raise ValueError("Use WAV, MP3 or M4A")
    info = probe(reference)
    duration = float(info["format"]["duration"])
    audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
    if not 10 <= duration <= 600 or int(audio["sample_rate"]) < 16000:
        raise ValueError("Need 10–600 seconds at >=16 kHz; use clean speech without music")
    destination.mkdir(parents=True, exist_ok=True)
    cleaned = destination / "reference.wav"
    ffmpeg(
        "-i",
        reference,
        "-vn",
        "-ac",
        "1",
        "-ar",
        "24000",
        "-af",
        "highpass=f=70,loudnorm=I=-20:TP=-3:LRA=7",
        cleaned,
    )
    settings = {
        "reference": str(cleaned.resolve()),
        "language": "en",
        "speed": 1.0,
        "consent": True,
        "status": "REFERENCE_PREPARED_MODEL_ENROLLMENT_PENDING",
        "quality_review": "Listening, noise, clipping and accent preservation review still required",
    }
    (destination / "settings.json").write_text(json.dumps(settings, indent=2))
    return settings


class VoiceProvider:
    def synthesize(self, text: str, output: Path, speed: float = 1.0) -> Path:
        raise RuntimeError(
            "Voice model not enrolled. Supply approved human narration or licensed synthetic WAV. "
            "No recording is uploaded automatically."
        )
