"""Replaceable local speech adapter. Heavy dependencies stay in a separate process."""
import json
import subprocess
import uuid
from pathlib import Path


class KinyaFlexTTS:
    """Implements core.TTSAdapter; never calls a hosted API or the English engine."""

    attribution = "Kinya-Flex TTS — C4IR Rwanda and KiNLP — CC BY 4.0"

    def __init__(self, root: Path):
        self.root = root.resolve()
        self.python = self.root / ".venv-kinyarwanda/Scripts/python.exe"
        self.checkpoint = self.root / ".tools/models/kinya-flex/kinya_flex_tts_base_trained.pt"

    def available(self) -> bool:
        return self.python.is_file() and self.checkpoint.is_file()

    def synthesize(self, dialogue: dict, character: dict, destination: Path) -> Path:
        if not self.available():
            raise RuntimeError("Kinya-Flex isolated environment or checkpoint is missing")
        text = dialogue.get("rw", "").strip()
        if not text:
            raise ValueError("Enter Kinyarwanda dialogue before generating speech")
        voice = character.get("tts_speaker_id")
        if voice is None:
            voice = 0 if character.get("name") == "Aline" else 2
        if voice not in (0, 1, 2):
            raise ValueError("Kinya-Flex speaker id must be 0, 1 or 2")
        destination = destination.resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        request_path = destination.parent / f"request-{uuid.uuid4().hex}.json"
        metrics = destination.with_suffix(".metrics.json")
        request = {"checkpoint": str(self.checkpoint), "metrics": str(metrics), "samples": [
            {"text": text, "speaker_id": voice, "seed": 42, "output": str(destination)},
        ]}
        request_path.write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
        try:
            result = subprocess.run(
                [str(self.python), str(self.root / "scripts/kinya_flex_worker.py"),
                 "--request", str(request_path)],
                check=False, cwd=self.root, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=900,
            )
            if result.returncode:
                raise RuntimeError("Local Kinya-Flex inference failed:\n" + result.stderr[-4000:])
            if not destination.is_file():
                raise RuntimeError("Local inference did not create an audio file")
            destination.with_suffix(".credits.json").write_text(json.dumps({
                "attribution": self.attribution,
                "model": "https://huggingface.co/C4IR-RW/kinya-flex-tts",
                "revision": "b4442362fba265bfa4da47420b405d78e5239a99",
                "license": "https://creativecommons.org/licenses/by/4.0/",
                "modifications": "AI speech synthesis with normalized text; optional attenuation for PCM export",
                "ai_generated": True, "speaker_id": voice,
                "pronunciation_reviewed": False, "lip_sync_generated": False,
            }, indent=2), encoding="utf-8")
            return destination
        finally:
            request_path.unlink(missing_ok=True)
