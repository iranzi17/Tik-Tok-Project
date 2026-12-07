import io
import json
from zipfile import ZipFile

import pytest
from PIL import Image

from src.episodes import core, production


@pytest.fixture
def pilot(tmp_path, monkeypatch):
    folder = core.create(tmp_path, 'Pilot')
    state = core.load(folder)
    state['dry_run'] = False
    monkeypatch.setattr(core, 'probe', lambda path: {'streams': [
        {'codec_type': 'audio' if path.suffix == '.wav' else 'video', 'duration': '7'}],
        'format': {'duration': '7'}})
    image = io.BytesIO()
    Image.new('RGB', (256, 256)).save(image, format='PNG')
    core.import_asset(folder, state, 'face_A', 'a.png', image.getvalue(), 'fictional', 'test', True, True)
    core.import_asset(folder, state, 'audio_a', 'a.wav', b'fixture', 'test', 'test', False, True)
    return folder, state


def test_actor_reuse(pilot):
    folder, state = pilot
    production.save_actor(folder, state, 'A')
    another = core.create(folder.parent, 'Another')
    target = core.load(another)
    production.use_actor(another, target, 'A')
    assert target['assets']['face_A']['sha256'] == state['assets']['face_A']['sha256']
    assert (another / target['assets']['face_A']['path']).is_file()


def test_zip_contains_actual_inputs_and_rejects_stale_result(pilot):
    folder, state = pilot
    request, package = production.shot_package(folder, state, 'a')
    with ZipFile(io.BytesIO(package)) as archive:
        assert set(archive.namelist()) == {'request.json', 'character.png', 'dialogue.wav'}
        assert archive.read('dialogue.wav') == b'fixture'
        assert json.loads(archive.read('request.json'))['request_id'] == request['request_id']
    state['dialogue'][0]['en'] = 'New English subtitle'
    assert production.shot_request(folder, state, 'a')[0]['request_id'] == request['request_id']
    core.import_asset(folder, state, 'audio_a', 'a.wav', b'replacement', 'test', 'test', False, True)
    with pytest.raises(ValueError, match='request ID'):
        production.import_shot(folder, state, 'a', request['request_id'], 'out.mp4', b'video', 'test', 'test', True)


def test_correction_consent(pilot):
    folder, state = pilot
    production.save_correction(folder, state, 'a', 'umuyoboro', 'tone', b'first', 'test', 'test', False)
    assert not (folder.parent / 'pronunciation_library').exists()
    production.save_correction(folder, state, 'a', 'umuyoboro', 'tone', b'next', 'test', 'test', True)
    entries = list((folder.parent / 'pronunciation_library').glob('*/example.json'))
    assert len(entries) == 1
    assert json.loads(entries[0].read_text())['training_consent'] is True


def test_visual_change_requires_new_footage(pilot):
    folder, state = pilot
    request, _ = production.shot_request(folder, state, 'a')
    production.import_shot(folder, state, 'a', request['request_id'], 'out.mp4', b'video', 'test', 'test', True)
    state['shots']['a']['direction'] = 'New shot'
    with pytest.raises(ValueError, match='current visual references'):
        core.render_shot(folder, state, 'a')
