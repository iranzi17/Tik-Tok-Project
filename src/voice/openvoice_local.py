"""Optional local OpenVoice inference. Run with the separate voice environment.

Uses official V1 English base speech + V2 tone conversion; this combination is
experimental and must be auditioned. No network operation receives voice audio.
"""

import argparse
import gc
import hashlib
import json
import sys
import time
from pathlib import Path


def generate(text: str, reference: Path, output: Path, *, consent: bool, speed: float = 1.0) -> dict:
    if not consent:
        raise PermissionError("Authorization for the user's own voice is required")
    if not 0.7 <= speed <= 1.3:
        raise ValueError("Speed must be between 0.7 and 1.3")
    root = Path(__file__).resolve().parents[2]
    private = root / "assets/voice_samples/personal"
    settings = json.loads((private / "settings.json").read_text())
    if not settings.get("consent"):
        raise PermissionError("No authorized personal voice settings")
    reference = reference.resolve(strict=True)
    if not reference.is_relative_to(private.resolve()):
        raise ValueError("Use the locally enrolled private reference")
    models = root / ".tools/openvoice"
    sys.path.insert(0, str(models / "OpenVoice-main"))
    import numpy as np
    import soundfile as sf
    import torch
    from openvoice.api import BaseSpeakerTTS, OpenVoiceBaseClass, ToneColorConverter

    torch.set_num_threads(2)
    torch.manual_seed(42)
    output.parent.mkdir(parents=True, exist_ok=True)
    source = output.with_name(output.stem + "_base_synthetic.wav")
    started = time.monotonic()
    base = BaseSpeakerTTS(str(models / "base_config.json"), device="cpu")
    base.load_ckpt(str(models / "base.pth"))
    base.tts(text, str(source), speaker="default", language="English", speed=speed)
    del base
    gc.collect()

    class LocalToneConverter(ToneColorConverter):
        # Upstream forwards enable_watermark to a base constructor that rejects it.
        # Initialize the documented model directly, without optional wavmark.
        def __init__(self, config_path: str):
            OpenVoiceBaseClass.__init__(self, config_path, device="cpu")
            self.watermark_model = None
            self.version = getattr(self.hps, "_version_", "v1")

    converter = LocalToneConverter(str(models / "converter_config.json"))
    converter.load_ckpt(str(models / "converter.pth"))
    fingerprint = hashlib.file_digest(reference.open("rb"), "sha256").hexdigest()[:16]
    embedding = private / f"openvoice_v2_{fingerprint}.pth"
    if embedding.exists():
        target = torch.load(embedding, map_location="cpu", weights_only=True)
    else:
        target = converter.extract_se(str(reference), se_save_path=str(embedding))
    source_embedding = converter.extract_se(str(source))
    converter.convert(str(source), source_embedding, target, output_path=str(output))
    audio, rate = sf.read(output)
    if not np.isfinite(audio).all() or len(audio) < rate:
        raise RuntimeError("Invalid or empty synthesized audio")
    report = {
        "status": "SYNTHETIC_PERSONAL_VOICE_TEST_REQUIRES_LISTENING_REVIEW",
        "provider": "OpenVoice V1 English base + V2 tone converter (experimental combination)",
        "device": "cpu",
        "text": text,
        "reference": str(reference),
        "output": str(output.resolve()),
        "duration_seconds": len(audio) / rate,
        "sample_rate": rate,
        "peak_dbfs": float(20 * np.log10(max(float(np.abs(audio).max()), 1e-12))),
        "generation_elapsed_seconds": time.monotonic() - started,
        "voice_audio_uploaded": False,
        "external_service_cost_usd": 0,
        "review": {"speaker_likeness": "pending", "accent_preservation": "pending", "naturalness": "pending"},
        "disclosure": "AI-synthesized speech conditioned on the user's authorized voice recording.",
    }
    output.with_suffix(".json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    settings.update(
        {
            "openvoice_embedding": str(embedding.resolve()),
            "provider": report["provider"],
            "status": "VOICE_APPROVED_FOR_DOCUMENTARIES"
            if settings.get("voice_approval", {}).get("approved")
            else "SYNTHESIS_TEST_GENERATED_REVIEW_PENDING",
        }
    )
    (private / "settings.json").write_text(json.dumps(settings, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--own-voice-consent", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            generate(
                args.text, args.reference, args.output, consent=args.own_voice_consent, speed=args.speed
            ),
            indent=2,
        )
    )
