"""Private, offline actor references and per-shot production handoffs."""
import io
import json
from pathlib import Path
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from src.episodes import core


def _asset(folder, state, role):
    asset = state['assets'].get(role)
    if not asset or not asset.get('cleared'):
        raise ValueError(f'Import cleared {role} first')
    path = folder / asset['path']
    if not path.is_file() or core.digest(path) != asset['sha256']:
        raise ValueError(f'{role} changed; import it again')
    return path, asset


def _write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f'{path.name}.{uuid4().hex}.tmp')
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding='utf-8')
    temp.replace(path)


def _verify_image(data):
    with Image.open(io.BytesIO(data)) as image:
        if image.format not in {'JPEG', 'PNG'} or min(image.size) < 256:
            raise ValueError('Use a JPEG or PNG character portrait at least 256 pixels wide and high')
        image.verify()


def save_actor(folder, state, speaker):
    """Store a versioned snapshot of a cleared portrait and profile outside Git."""
    if speaker not in core.CHARACTERS:
        raise ValueError('Unknown actor')
    path, asset = _asset(folder, state, 'face_' + speaker)
    data = path.read_bytes()
    _verify_image(data)
    profile = state['characters'][speaker]
    revision = core.signature({'profile': profile, 'asset': asset})
    library = folder.parent / 'character_library' / speaker / revision
    library.mkdir(parents=True, exist_ok=True)
    portrait = library / ('portrait' + path.suffix.lower())
    portrait.write_bytes(data)
    _write_json(library / 'actor.json', {'profile': profile, 'asset': asset, 'portrait': portrait.name})
    _write_json(library.parent / 'current.json', {'revision': revision})
    return revision


def use_actor(folder, state, speaker):
    """Copy the chosen actor into an episode; old episode assets remain untouched."""
    if speaker not in core.CHARACTERS:
        raise ValueError('Unknown actor')
    library = folder.parent / 'character_library' / speaker
    pointer = json.loads((library / 'current.json').read_text(encoding='utf-8'))
    revision = pointer['revision']
    if len(revision) != 64 or any(c not in '0123456789abcdef' for c in revision):
        raise ValueError('Invalid actor library revision')
    entry = json.loads((library / revision / 'actor.json').read_text(encoding='utf-8'))
    name = entry['portrait']
    if name not in {'portrait.png', 'portrait.jpg', 'portrait.jpeg'}:
        raise ValueError('Invalid portrait path')
    portrait = library / revision / name
    asset = entry['asset']
    if core.digest(portrait) != asset['sha256']:
        raise ValueError('Library portrait changed; save a new cleared reference')
    data = portrait.read_bytes()
    _verify_image(data)
    core.import_asset(folder, state, 'face_' + speaker, name, data,
                      asset['source'], asset['rights'], asset['ai'], asset['cleared'])
    state['characters'][speaker] = entry['profile']
    core.save(folder, state)


def save_correction(folder, state, shot, word, notes, data, source, rights, training_consent):
    """Save an authorized full-line recording as current audio; optionally retain a training example."""
    if shot not in ('a', 'b'):
        raise ValueError('Choose a speaking shot')
    speaker = core.SHOTS[shot][0]
    line = next(line for line in state['dialogue'] if line['speaker'] == speaker)
    if not line['rw'].strip() or not word.strip():
        raise ValueError('Save dialogue and identify a pronunciation correction')
    core.import_asset(folder, state, 'audio_' + shot, 'corrected.wav', data, source, rights, False, True)
    if training_consent:
        asset = state['assets']['audio_' + shot]
        record = {'word': word, 'notes': notes, 'line': line, 'speaker': speaker,
                  'audio': asset, 'training_consent': True, 'episode': folder.name}
        target = folder.parent / 'pronunciation_library' / core.signature(record)
        target.mkdir(parents=True, exist_ok=True)
        (target / 'reference.wav').write_bytes(data)
        _write_json(target / 'example.json', record)


def shot_request(folder, state, shot):
    """Describe exact inputs for one external generation; never send anything over the network."""
    if shot not in core.SHOTS:
        raise ValueError('Unknown shot')
    speaker = core.SHOTS[shot][0]
    face, face_meta = _asset(folder, state, 'face_' + speaker)
    _verify_image(face.read_bytes())
    files = {'character' + face.suffix.lower(): face}
    assets = {'face': face_meta}
    character = state['characters'][speaker]
    direction = ('Silent reaction: mouth closed, listen naturally, glance toward the flooded road.'
                 if shot == 'reaction' else 'Single speaker close-up, natural blinking and restrained gestures; '
                 'match the supplied audio precisely. No other visible speaking face.')
    line = None
    if shot == 'reaction':
        seconds = float(state['shots'][shot]['seconds'])
    else:
        audio_meta = core.validate_speech_asset(folder, state, shot)
        audio = folder / audio_meta['path']
        files['dialogue' + audio.suffix.lower()] = audio
        assets['audio'] = audio_meta
        seconds = core.duration(audio, 'audio')
        line = next(line for line in state['dialogue'] if line['speaker'] == speaker)
    if not 0 < seconds <= 20:
        raise ValueError('Invalid shot length')
    role = 'performance_' + speaker
    if role in state['assets']:
        performance, meta = _asset(folder, state, role)
        files['performance' + performance.suffix.lower()] = performance
        assets['performance'] = meta
    request = {'episode': folder.name, 'shot': shot, 'character': character,
               'dialogue': line, 'duration_seconds': seconds, 'aspect_ratio': '9:16',
               'resolution_target': [1080, 1920], 'direction': direction,
               'setting': state['brief'], 'assets': assets, 'local_only': True,
               'lip_sync_verified': False, 'external_spend_usd': 0}
    request['request_id'] = core.signature({
        'visual': core.visual_signature(folder, state, shot), 'shot': shot, 'episode': folder.name,
        'audio': assets.get('audio', {}).get('sha256'),
        'dialogue': core.dialogue_signature(state, shot) if shot != 'reaction' else None,
        'seconds': seconds,
    })
    return request, files


def shot_package(folder, state, shot):
    request, files = shot_request(folder, state, shot)
    output = io.BytesIO()
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        archive.writestr('request.json', json.dumps(request, indent=2, ensure_ascii=False))
        for name, path in files.items():
            archive.write(path, name)
    return request, output.getvalue()


def import_shot(folder, state, shot, request_id, name, data, source, rights, reviewed):
    """Reject results generated against stale input; review is a human attestation."""
    if not reviewed:
        raise ValueError('Review identity, motion and matching audio before importing')
    current, _ = shot_request(folder, state, shot)
    if request_id.strip() != current['request_id']:
        raise ValueError('Shot inputs changed or request ID does not match; regenerate this shot')
    core.import_asset(folder, state, 'video_' + shot, name, data, source, rights, True, True)
    state['assets']['video_' + shot]['production_request_id'] = current['request_id']
    core.save(folder, state)
