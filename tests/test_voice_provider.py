from pathlib import Path

import pytest

from src.voice.openvoice_local import generate


def test_voice_model_never_loads_without_consent(tmp_path):
    with pytest.raises(PermissionError):
        generate("Test", tmp_path / "reference.wav", tmp_path / "out.wav", consent=False)


def test_unsafe_speed_rejected_before_model_load():
    with pytest.raises(ValueError):
        generate("Test", Path("missing.wav"), Path("out.wav"), consent=True, speed=0)
