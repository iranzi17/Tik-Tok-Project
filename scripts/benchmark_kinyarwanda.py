"""Prepare an auditable speech benchmark; invoke worker only in its isolated environment."""
import csv
import hashlib
import json
import statistics
import subprocess
from pathlib import Path

from src.episodes.core import PILOT, draft

ROOT = Path(__file__).resolve().parents[1]


def summarize(output):
    metrics = json.loads((output / "metrics.json").read_text(encoding="utf-8"))
    voices = {}
    for name in ("Aline", "Aline_alt", "Mugabo"):
        rows = [r for r in metrics["samples"] if r["character"] == name]
        total_generation = sum(r["generation_seconds"] for r in rows)
        total_audio = sum(r["seconds"] for r in rows)
        hashes = {}
        for case in ("pilot", "pilot_repeat"):
            with (output / f"{name}_{case}.wav").open("rb") as stream:
                hashes[case] = hashlib.file_digest(stream, "sha256").hexdigest()
        voices[name] = {
            "speaker_id": rows[0]["speaker_id"], "samples": len(rows),
            "generation_seconds": total_generation, "audio_seconds": total_audio,
            "weighted_real_time_factor": total_generation / total_audio,
            "median_sample_generation_seconds": statistics.median(r["generation_seconds"] for r in rows),
            "seeded_repeat_identical": hashes["pilot"] == hashes["pilot_repeat"],
            "pronunciation_score": None, "perceived_voice_consistency_score": None,
        }
    feedback = output / "listening_feedback.json"
    listening_feedback = json.loads(feedback.read_text()) if feedback.exists() else None
    summary = {"load_seconds": metrics["load_seconds"],
               "peak_rss_mib": metrics["peak_rss_bytes"] / 1024 ** 2,
               "voices": voices, "native_listening_review": "see listening_feedback; other cases pending",
               "lip_sync": "not generated", "production_approved": False,
               "listening_feedback": listening_feedback}
    (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    review = output / "listening_review.csv"
    if not review.exists():
        fields = ["character", "case", "speaker_id", "text", "output", "reviewer",
                  "pronunciation_1_to_5", "tone_1_to_5", "naturalness_1_to_5",
                  "emotion_1_to_5", "voice_consistency_1_to_5", "pauses_notes", "other_notes"]
        with review.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(metrics["samples"])
    print(json.dumps(summary, indent=2))


def main():
    output = ROOT / "projects/mini_dramas/tts_benchmark/kinya_flex"
    output.mkdir(parents=True, exist_ok=True)
    pilot = draft(PILOT)["dialogue"]
    cases = {
        "conversation": "Muraho, Mugabo. Umeze ute uyu munsi?",
        "happiness": "Mbega ibyishimo! Amazi yabonye aho anyura!",
        "anger": "Ibi ntibikwiye! Kuki mutabikosoye mbere?",
        "sadness": "Birambabaje cyane. Amazi yangije ibintu byacu.",
        "surprise": "Yoo! Aya mazi yose avuye he?",
        "question": "Ese uyu muyoboro usohokera he?",
        "pauses": "Tegereza... Reka tubanze turebe. Hanyuma, dufate umwanzuro.",
    }
    samples = []
    for name, voice, line in [("Aline", 0, pilot[0]["rw"]), ("Aline_alt", 1, pilot[0]["rw"]),
                              ("Mugabo", 2, pilot[1]["rw"])]:
        for case, text in {"pilot": line, **cases, "pilot_repeat": line}.items():
            samples.append({"character": name, "case": case, "text": text, "speaker_id": voice,
                            "seed": 42, "output": str(output / f"{name}_{case}.wav")})
    request = {"checkpoint": str(ROOT / ".tools/models/kinya-flex/kinya_flex_tts_base_trained.pt"),
               "metrics": str(output / "metrics.json"), "samples": samples}
    path = output / "request.json"
    path.write_text(json.dumps(request, indent=2, ensure_ascii=False), encoding="utf-8")
    subprocess.run([str(ROOT / ".venv-kinyarwanda/Scripts/python.exe"),
                    str(ROOT / "scripts/kinya_flex_worker.py"), "--request", str(path)], check=True)
    summarize(output)


if __name__ == "__main__":
    main()
