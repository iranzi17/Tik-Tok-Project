"""The optional engine must fail clearly without changing documentary dependencies."""
import subprocess

import pytest

from src.episodes.native_tts import KinyaFlexTTS


def installed(tmp_path):
    engine = KinyaFlexTTS(tmp_path)
    for path in (engine.python, engine.checkpoint):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    return engine


def test_missing_local_engine_is_explicit(tmp_path):
    engine = KinyaFlexTTS(tmp_path)
    with pytest.raises(RuntimeError, match="missing"):
        engine.synthesize({"rw": "Muraho"}, {"name": "Aline"}, tmp_path / "a.wav")


def test_bad_voice_and_empty_script_do_not_start_worker(tmp_path, monkeypatch):
    engine = installed(tmp_path)

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid requests must not launch the worker")

    monkeypatch.setattr(subprocess, "run", forbidden)
    with pytest.raises(ValueError, match="dialogue"):
        engine.synthesize({"rw": " "}, {"name": "Aline"}, tmp_path / "a.wav")
    with pytest.raises(ValueError, match="speaker"):
        engine.synthesize({"rw": "Muraho"}, {"tts_speaker_id": 9}, tmp_path / "a.wav")


def test_worker_failure_does_not_claim_generation(tmp_path, monkeypatch):
    engine = installed(tmp_path)
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "bad weights"))
    with pytest.raises(RuntimeError, match="bad weights"):
        engine.synthesize({"rw": "Muraho"}, {"name": "Mugabo"}, tmp_path / "a.wav")
    assert not list(tmp_path.glob("request-*.json"))
    assert not (tmp_path / "a.credits.json").exists()
