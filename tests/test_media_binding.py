"""Prevent stale speech and footage from entering a fresh episode export."""
import pytest

from src.episodes import core


@pytest.fixture
def episode(tmp_path, monkeypatch):
    folder = core.create(tmp_path, "Binding test")
    state = core.load(folder)
    state["dry_run"] = False
    monkeypatch.setattr(core, "probe", lambda path: {"streams": [
        {"codec_type": "audio" if path.suffix == ".wav" else "video"}
    ]})
    return folder, state


def add(folder, state, role, payload):
    name = "sample.wav" if role.startswith("audio") else "sample.mp4"
    core.import_asset(folder, state, role, name, payload, "test", "test", False, True)


def test_video_requires_current_audio(episode):
    folder, state = episode
    with pytest.raises(ValueError, match="Reimport audio_a"):
        add(folder, state, "video_a", b"clip")
    assert "video_a" not in state["assets"]


def test_script_change_blocks_stale_audio(episode):
    folder, state = episode
    add(folder, state, "audio_a", b"speech")
    add(folder, state, "video_a", b"clip")
    state["dialogue"][0]["rw"] += " Hindura."
    with pytest.raises(ValueError, match="Reimport audio_a"):
        core.render_shot(folder, state, "a")
    assert state["jobs"]["a"]["status"] == "failed"


def test_replacement_audio_blocks_stale_video(episode):
    folder, state = episode
    add(folder, state, "audio_a", b"speech")
    add(folder, state, "video_a", b"clip")
    add(folder, state, "audio_a", b"new speech")
    with pytest.raises(ValueError, match="Reimport video_a"):
        core.render_shot(folder, state, "a")
    add(folder, state, "video_a", b"new clip")
    assert state["assets"]["video_a"]["audio_sha256"] == state["assets"]["audio_a"]["sha256"]


def test_translation_edit_does_not_stale_audio(episode):
    folder, state = episode
    add(folder, state, "audio_a", b"speech")
    state["dialogue"][0]["en"] = "Revised subtitle."
    assert core.validate_speech_asset(folder, state, "a") == state["assets"]["audio_a"]
