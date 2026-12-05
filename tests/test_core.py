import pytest

from src.subtitles.captions import export, timestamp, validate
from src.video_providers.base import ImportedVideo, UnavailableProvider
from src.voice.enrollment import enroll


def test_reject_unlicensed(tmp_path):
    media = tmp_path / "clip.mp4"
    media.touch()
    with pytest.raises(ValueError):
        ImportedVideo().acquire({"path": media})


def test_unavailable_provider_never_spends():
    with pytest.raises(RuntimeError):
        UnavailableProvider("Runway").acquire({})


def test_captions_reject_overlap():
    with pytest.raises(ValueError):
        validate([{"start": 0, "end": 2, "text": "First"}, {"start": 1, "end": 3, "text": "Second"}], 4)


def test_caption_outputs(tmp_path):
    result = export([{"start": 0.5, "end": 2, "text": "A real audio phrase."}], 3, tmp_path, "captions")
    assert "0:00:00.50" in result.read_text()
    assert "00:00:00,500" in result.with_suffix(".srt").read_text()
    assert timestamp(59.9999) == "00:01:00,000"


def test_consent_required(tmp_path):
    with pytest.raises(PermissionError):
        enroll(tmp_path / "voice.wav", tmp_path, own_voice_consent=False)
