import pytest

from src.episodes import core
from src.media.tools import ffmpeg, probe


def test_project_isolation_and_trend(tmp_path):
    cosby = tmp_path / "cosby_show_v2"
    cosby.mkdir()
    sentinel = cosby / "project_status.json"
    sentinel.write_text("unchanged")
    evidence = core.read_trends(b"topic,search_phrase,region,date,source_link\nflood,drain,RW,2026-12-05,example\n")[0]
    a = core.create(tmp_path / "mini_dramas", "Flood", core.PILOT, evidence)
    b = core.create(tmp_path / "mini_dramas", "Flood", "Other")
    assert a != b and core.load(a)["trend_evidence"] == evidence
    assert core.load(b)["dialogue"][0]["rw"] == ""
    assert sentinel.read_text() == "unchanged"


def test_rights_required(tmp_path):
    folder = core.create(tmp_path, "Flood")
    state = core.load(folder)
    with pytest.raises(ValueError):
        core.import_asset(folder, state, "audio_a", "test.wav", b"not audio", "", "", False, False)
    assert state["assets"] == {}


def test_retry_missing_asset(tmp_path):
    folder = core.create(tmp_path, "Flood")
    state = core.load(folder)
    state["dry_run"] = False
    with pytest.raises(ValueError, match="video_a"):
        core.render_shot(folder, state, "a")
    assert state["jobs"]["a"]["status"] == "failed"
    assert state["jobs"]["a"]["attempts"] == 1
    assert set(state["jobs"]) == {"a"}


def test_real_ffmpeg_dry_run_and_approval(tmp_path):
    folder = core.create(tmp_path, "Flood")
    state = core.load(folder)
    output = core.assemble(folder, state)
    info = probe(output)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert (video["width"], video["height"]) == (1080, 1920)
    assert 15 <= float(info["format"]["duration"]) <= 20
    assert "DRY RUN" in (output.parent / "english.ass").read_text()
    assert (output.parent / "english.srt").exists()
    core.approve(folder, state, True)
    assert core.approved(folder, state)
    assert state["approval"]["scope"] == "technical only"
    before = {key: job["attempts"] for key, job in state["jobs"].items()}
    core.render_shot(folder, state, "reaction", force=True)
    assert state["jobs"]["reaction"]["attempts"] == before["reaction"] + 1
    assert state["jobs"]["a"]["attempts"] == before["a"]
    assert state["jobs"]["b"]["attempts"] == before["b"]
    wave = tmp_path / "fixture.wav"
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=440:duration=1", wave)
    core.import_asset(folder, state, "audio_a", wave.name, wave.read_bytes(), "test fixture", "local test", False, True)
    assert not core.approved(folder, state)
    with pytest.raises(ValueError, match="Content changed"):
        core.approve(folder, state, True)


def test_imported_fixture_timing_and_retry(tmp_path):
    """Real FFmpeg media operations on synthetic fixtures, not speech or lip-sync."""
    folder = core.create(tmp_path, "Import fixture")
    state = core.load(folder)
    state["dry_run"] = False
    for key, seconds in (("a", 6), ("b", 7)):
        path = tmp_path / f"{key}.wav"
        ffmpeg("-f", "lavfi", "-i", f"sine=frequency=400:duration={seconds}", path)
        core.import_asset(folder, state, "audio_"+key, path.name, path.read_bytes(),
                          "synthetic test fixture", "local test", False, True)
    video = tmp_path / "fixture.mp4"
    ffmpeg("-f", "lavfi", "-i", "testsrc2=s=180x320:r=30:d=7", "-c:v", "libx264", video)
    for key in ("a", "b"):
        core.import_asset(folder, state, "video_"+key, video.name, video.read_bytes(),
                          "synthetic test fixture", "local test", False, True)
    core.render_shot(folder, state, "a")
    with pytest.raises(ValueError, match="video_reaction"):
        core.render_shot(folder, state, "reaction")
    core.import_asset(folder, state, "video_reaction", video.name, video.read_bytes(),
                      "synthetic test fixture", "local test", False, True)
    core.render_shot(folder, state, "reaction", force=True)
    result = core.assemble(folder, state)
    assert state["jobs"]["a"]["attempts"] == 1
    assert state["jobs"]["reaction"]["attempts"] == 2
    assert "00:00:09,000 --> 00:00:16,000" in (result.parent / "english.srt").read_text()
    core.approve(folder, state, True)
    assert core.approved(folder, state)
    replacement = tmp_path / "replacement.wav"
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=500:duration=6", replacement)
    core.import_asset(folder, state, "audio_a", replacement.name, replacement.read_bytes(),
                      "synthetic test fixture", "local test", False, True)
    assert not core.approved(folder, state)
