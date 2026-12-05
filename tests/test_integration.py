import json
import os

import pytest

from src.media.tools import ffmpeg, probe
from src.rendering.pipeline import render


@pytest.mark.skipif(os.getenv("STUDIO_INTEGRATION") != "1", reason="Opt-in real FFmpeg integration")
def test_real_seven_scene_assembly_and_audio_mix(tmp_path):
    ffmpeg(
        "-f",
        "lavfi",
        "-i",
        "testsrc2=size=360x640:rate=30:duration=8",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        tmp_path / "fixture.mp4",
    )
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=440:duration=32:sample_rate=48000", tmp_path / "voice.wav")
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=110:duration=4:sample_rate=48000", tmp_path / "music.wav")
    rights = {
        "rights_status": "cleared",
        "source_url": "local://original-procedural-test-fixture",
        "license": "Original test fixture; not entertainment footage",
    }
    plan = {
        "narration": "voice.wav",
        "caption_timing_basis": "manually_reviewed_audio",
        "captions": [{"start": 0, "end": 32, "text": "TECHNICAL TEST ONLY"}],
        "music": dict(rights, path="music.wav"),
        "scenes": [{"duration": d, "asset": dict(rights, path="fixture.mp4")} for d in [4] * 6 + [8]],
    }
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(plan))
    result = render(manifest, production=False)
    report = json.loads(result.with_suffix(".quality_report.json").read_text())
    assert report["technical_pass"]
    assert report["kind"] == "TECHNICAL_SMOKE_TEST_ONLY"
    assert abs(float(probe(result)["format"]["duration"]) - 32) < 0.1
    assert len(list((tmp_path / "outputs").glob("segment_*.mp4"))) == 2
    assert (tmp_path / "outputs/cosby_show_v2_subtitles.srt").exists()
