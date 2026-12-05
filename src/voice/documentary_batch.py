"""Generate cached, short speech chunks locally; sample counts drive caption timing."""

import argparse
import gc
import hashlib
import json
import sys
from pathlib import Path


def generate_batch(plan_path: Path) -> Path:
    root = Path(__file__).resolve().parents[2]
    private = root / "assets/voice_samples/personal"
    settings = json.loads((private / "settings.json").read_text())
    if not settings.get("consent") or not settings.get("voice_approval", {}).get("approved"):
        raise PermissionError("Approved personal voice required")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    reference = (root / plan["reference"]).resolve(strict=True)
    if not reference.is_relative_to(private.resolve()):
        raise PermissionError("Reference must be the user's locally enrolled recording")
    models = root / ".tools/openvoice"
    sys.path.insert(0, str(models / "OpenVoice-main"))
    import numpy as np
    import soundfile as sf
    import torch
    from openvoice.api import BaseSpeakerTTS, OpenVoiceBaseClass, ToneColorConverter
    from openvoice.text import cleaners

    original_pronunciation = cleaners.english_to_ipa2

    def checked_pronunciation(text: str) -> str:
        phones = original_pronunciation(text)
        phones = phones.replace("phylicia*", "fəˈliʃə").replace("keshia*", "ˈkiʃə")
        if "*" in phones:
            raise ValueError(f"Unrecognized word needs pronunciation review: {text}")
        return phones

    cleaners.english_to_ipa2 = checked_pronunciation

    torch.set_num_threads(2)
    torch.manual_seed(42)
    folder = plan_path.resolve().parent.parent / "audio/chunks"
    folder.mkdir(parents=True, exist_ok=True)
    speed = float(plan.get("speed", 1.0))
    if not 0.7 <= speed <= 1.3:
        raise ValueError("Speed must be 0.7-1.3")
    fingerprint = hashlib.file_digest(reference.open("rb"), "sha256").hexdigest()
    items = []
    for chunk in plan["chunks"]:
        payload = {
            "spoken": chunk["spoken"],
            "speed": speed,
            "reference": fingerprint,
            "model": "OpenVoice-V1-base-V2-converter",
        }
        if any(name in chunk["spoken"] for name in ("Phylicia", "Keshia")):
            payload["pronunciation_override"] = "v1"
        signature = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:20]
        items.append(
            dict(chunk, source=folder / f"{signature}_base.wav", output=folder / f"{signature}_voice.wav")
        )
    base = None
    for i, item in enumerate(items):
        if not item["source"].exists() and not item["output"].exists():
            if base is None:
                base = BaseSpeakerTTS(str(models / "base_config.json"), device="cpu")
                base.load_ckpt(str(models / "base.pth"))
            base.tts(item["spoken"], str(item["source"]), speaker="default", language="English", speed=speed)
            print(f"Base chunk {i + 1}/{len(items)} generated", flush=True)
    del base
    gc.collect()

    class LocalConverter(ToneColorConverter):
        def __init__(self):
            OpenVoiceBaseClass.__init__(self, str(models / "converter_config.json"), device="cpu")
            self.watermark_model = None
            self.version = getattr(self.hps, "_version_", "v1")

    converter = LocalConverter()
    converter.load_ckpt(str(models / "converter.pth"))
    embedding = private / f"openvoice_v2_{fingerprint[:16]}.pth"
    target = (
        torch.load(embedding, map_location="cpu", weights_only=True)
        if embedding.exists()
        else converter.extract_se(str(reference), se_save_path=str(embedding))
    )
    result = []
    for i, item in enumerate(items):
        if not item["output"].exists():
            source_embedding = converter.extract_se(str(item["source"]))
            converter.convert(str(item["source"]), source_embedding, target, output_path=str(item["output"]))
        audio, rate = sf.read(item["output"])
        if not np.isfinite(audio).all() or len(audio) < rate * 0.2:
            raise RuntimeError("Invalid synthesized speech chunk")
        result.append(
            {
                "scene": item["scene"],
                "caption": item["caption"],
                "spoken": item["spoken"],
                "path": str(item["output"].resolve()),
                "samples": len(audio),
                "sample_rate": rate,
                "duration_seconds": len(audio) / rate,
            }
        )
        print(f"Personal-voice chunk {i + 1}/{len(items)} ready", flush=True)
    manifest = folder.parent / "narration_chunks.json"
    manifest.write_text(
        json.dumps(
            {"provider": "OpenVoice local CPU", "speed": speed, "voice_approved": True, "chunks": result},
            indent=2,
        ),
        encoding="utf-8",
    )
    print("TOTAL SPEECH SECONDS", sum(x["duration_seconds"] for x in result), flush=True)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", type=Path)
    print(generate_batch(parser.parse_args().plan))
