import json
import re
from pathlib import Path

from src.media.tools import binary, execute, ffmpeg, probe


def inspect(path: Path, *, production: bool) -> dict:
    info = probe(path)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
    duration = float(info["format"]["duration"])
    checks = {
        "resolution": (video["width"], video["height"]) == (1080, 1920),
        "fps": video["avg_frame_rate"] == "30/1",
        "h264": video["codec_name"] == "h264",
        "aac": audio["codec_name"] == "aac",
        "runtime": 30 <= duration <= 35,
        "pixel_format": video["pix_fmt"] == "yuv420p",
    }
    execute([binary("ffmpeg"), "-v", "error", "-i", str(path), "-f", "null", "-"])
    import subprocess

    result = subprocess.run(
        [
            binary("ffmpeg"),
            "-hide_banner",
            "-i",
            str(path),
            "-af",
            "silencedetect=noise=-50dB:d=1,ebur128=peak=true",
            "-vf",
            "blackdetect=d=0.15:pix_th=0.10,freezedetect=n=-50dB:d=2",
            "-f",
            "null",
            "-",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise RuntimeError(result.stderr[-2000:])
    path.with_suffix(".analysis.log").write_text(result.stderr, encoding="utf-8")
    for second in (2, 9, 17, 25, 31):
        ffmpeg("-ss", str(second), "-i", path, "-frames:v", "1", path.with_name(f"frame_{second:02}.png"))
    report = {
        "kind": "production_candidate" if production else "TECHNICAL_SMOKE_TEST_ONLY",
        "technical_pass": all(checks.values()),
        "checks": checks,
        "duration_seconds": duration,
        "streams": info["streams"],
        "decode_integrity": "passed",
        "analysis": {
            "integrated_lufs": (re.findall(r"I:\s+(-?[\d.]+) LUFS", result.stderr) or [None])[-1],
            "true_peak_dbfs": (re.findall(r"Peak:\s+(-?[\d.]+) dBFS", result.stderr) or [None])[-1],
            "black_intervals": re.findall(r"black_start:[^\r\n]+", result.stderr),
            "freeze_events": re.findall(r"lavfi.freezedetect.[^\r\n]+", result.stderr),
            "silence_intervals": re.findall(r"silence_(?:start|end):[^\r\n]+", result.stderr),
            "note": "Detector flags require editorial review; intentional fades can trigger black detection.",
        },
        "editorial_approved": False,
        "editorial_scores": {
            k: None
            for k in [
                "visual_quality",
                "cinematic_realism",
                "narration_naturalness",
                "storytelling",
                "pacing",
                "audio_mixing",
                "subtitle_accuracy",
                "historical_factual_accuracy",
                "visual_relevance",
                "retention_potential",
            ]
        },
        "unresolved": ["Human audiovisual review required; automated checks do not establish quality."],
    }
    if not production:
        report["unresolved"] += [
            "Procedural test pattern and test tone; no cinematic footage or narration.",
            "Not the documentary. No production quality score can be assigned.",
        ]
    path.with_suffix(".quality_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
