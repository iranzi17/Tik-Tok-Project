"""Offline-first episode state and media assembly. No network or paid calls."""
import csv
import hashlib
import io
import json
import math
import re
import subprocess
import time
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from src.media.tools import binary, ffmpeg, probe
from src.subtitles.captions import export, timestamp

PILOT = "A road flooded even though the drain wasn’t blocked. Where did the water go?"
CHARACTERS = {
    "A": {"name": "Aline", "adult": True, "wardrobe": "olive rain jacket", "voice": "Aline-reference"},
    "B": {"name": "Mugabo", "adult": True, "wardrobe": "navy shirt", "voice": "Mugabo-reference"},
}
SHOTS = {"a": ("A", 7), "reaction": ("B", 3), "b": ("B", 7)}
TREND_FIELDS = ("topic", "search phrase", "region", "date", "source link")


class TTSAdapter(Protocol):
    def synthesize(self, dialogue: dict, character: dict, destination: Path) -> Path: ...


class LipSyncAdapter(Protocol):
    def generate(self, character_reference: Path, audio: Path, destination: Path,
                 performance_reference: Path | None = None) -> Path: ...


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def signature(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def read_trends(data):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    if not reader.fieldnames:
        raise ValueError("CSV has no header")
    names = {name.strip().lower().replace("_", " "): name for name in reader.fieldnames}
    if not set(TREND_FIELDS) <= names.keys():
        raise ValueError("CSV needs: " + ", ".join(TREND_FIELDS))
    rows = [{field: (row[names[field]] or "").strip() for field in TREND_FIELDS} for row in reader]
    return [row for row in rows if row["topic"]]


def draft(brief, evidence=None):
    # A curated pilot, not a general-purpose AI script generator.
    is_pilot = brief.strip() == PILOT
    lines = [
        {"speaker": "A", "rw": "Reba! Umuhanda wuzuye amazi kandi umuyoboro ntuzibye. "
         "Aya mazi yabuze aho ajya?", "en": "The road is flooded, but the drain is clear. Where will the water go?",
         "emotion": "surprised"},
        {"speaker": "B", "rw": "Reka turebe aho umuyoboro usohokera. "
         "Ahari amazi yabuze aho asohokera.", "en": "Let's check the outlet. Maybe the water has nowhere to escape.",
         "emotion": "curious"},
    ] if is_pilot else [
        {"speaker": "A", "rw": "", "en": "", "emotion": "curious"},
        {"speaker": "B", "rw": "", "en": "", "emotion": "thoughtful"},
    ]
    return {"brief": brief, "trend_evidence": evidence, "fictional": True,
            "hooks": ["Umuhanda wuzuye amazi. Kubera iki?", "Umuyoboro ntuzibye! Byagenze bite?"]
            if is_pilot else [f"{brief} — Byagenze bite?", f"{brief} — Ni iki cyabaye?"],
            "dialogue": lines, "characters": CHARACTERS,
            "shots": {key: {"character": speaker, "seconds": seconds,
                           "direction": "Silent reaction" if key == "reaction" else "Speaker close-up"}
                      for key, (speaker, seconds) in SHOTS.items()},
            "caption": "Umuhanda wuzuye amazi. Kubera iki? | Inkuru mpimbano / Fiction."
            if is_pilot else f"{brief} | Inkuru mpimbano / Fiction.",
            "keywords": "Kinyarwanda, Rwanda, drainage, flooding" if is_pilot else "Kinyarwanda, Rwanda",
            "assets": {}, "jobs": {}, "dry_run": True, "spending_cap_usd": 0.0,
            "actual_spend_usd": 0.0, "approval": None, "rendered": None, "subtitle_overrides": {}}


def save(folder, state):
    temp = folder / ("state-" + uuid4().hex + ".tmp")
    temp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(folder / "state.json")


def load(folder):
    return json.loads((folder / "state.json").read_text(encoding="utf-8"))


def create(root, title, brief=PILOT, evidence=None):
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48] or "episode"
    folder = root / (slug + "-" + uuid4().hex[:10])
    folder.mkdir(parents=True)
    for name in ("assets", "cache", "exports"):
        (folder / name).mkdir()
    state = draft(brief, evidence)
    state["title"] = title
    save(folder, state)
    return folder


def dialogue_signature(state, shot):
    speaker = SHOTS[shot][0]
    line = next(line for line in state["dialogue"] if line["speaker"] == speaker)
    return signature({"speaker": speaker, "rw": line["rw"], "emotion": line["emotion"],
                      "character": state["characters"][speaker]})


def validate_speech_asset(folder, state, shot):
    audio = state["assets"].get("audio_" + shot)
    if not audio or audio.get("dialogue_signature") != dialogue_signature(state, shot):
        raise ValueError(f"Reimport audio_{shot} for the current dialogue and character")
    if not audio.get("cleared") or digest(folder / audio["path"]) != audio["sha256"]:
        raise ValueError(f"Audio {shot} changed; import and clear it again")
    return audio


def visual_signature(folder, state, shot):
    speaker = SHOTS[shot][0]
    refs = {}
    for role in ('face_' + speaker, 'performance_' + speaker):
        asset = state['assets'].get(role)
        if asset:
            if not asset.get('cleared') or digest(folder / asset['path']) != asset['sha256']:
                raise ValueError(f'Visual reference {role} changed; import it again')
            refs[role] = asset['sha256']
    return signature({'character': state['characters'][speaker], 'refs': refs,
                      'brief': state['brief'], 'shot': state['shots'][shot]})


def import_asset(folder, state, key, name, data, source, rights, ai, cleared):
    if key not in {"audio_a", "audio_b", "video_a", "video_b", "video_reaction",
                   "face_A", "face_B", "performance_A", "performance_B"}:
        raise ValueError("Unknown asset role")
    if not source.strip() or not rights.strip() or not cleared:
        raise ValueError("Source, usage rights and clearance are required")
    allowed = {"audio": {".wav", ".mp3", ".m4a"}, "video": {".mp4", ".mov"},
               "face": {".png", ".jpg", ".jpeg"}, "performance": {".mp4", ".mov"}}
    suffix = Path(name).suffix.lower()
    if suffix not in allowed[key.split("_")[0]] or not data:
        raise ValueError("Invalid asset type or empty file")
    checksum = hashlib.sha256(data).hexdigest()
    path = folder / "assets" / (key + "-" + checksum + suffix)
    if not path.exists():
        path.write_bytes(data)
    if key.startswith(("audio_", "video_", "performance_")):
        kind = "audio" if key.startswith("audio_") else "video"
        if not any(stream["codec_type"] == kind for stream in probe(path)["streams"]):
            raise ValueError(f"Missing {kind} stream")
    record = {"path": str(path.relative_to(folder)), "sha256": checksum,
              "source": source, "rights": rights, "ai": bool(ai), "cleared": True}
    if key in {"audio_a", "audio_b"}:
        record["dialogue_signature"] = dialogue_signature(state, key[-1])
    if key in {"video_a", "video_b"}:
        audio = validate_speech_asset(folder, state, key[-1])
        record["dialogue_signature"] = audio["dialogue_signature"]
        record["audio_sha256"] = audio["sha256"]
    if key.startswith("video_"):
        record["visual_signature"] = visual_signature(folder, state, key.removeprefix("video_"))
    state["assets"][key] = record
    save(folder, state)


def fingerprint(folder, state):
    fields = ("brief", "trend_evidence", "dialogue", "hooks", "characters", "shots", "caption", "keywords",
              "assets", "dry_run", "subtitle_overrides")
    payload = {key: state[key] for key in fields}
    payload["file_hashes"] = {key: digest(folder / asset["path"]) for key, asset in state["assets"].items()}
    return signature(payload)


def approved(folder, state):
    approval = state.get("approval")
    rendered = state.get("rendered")
    if not approval or not rendered:
        return False
    try:
        return (approval["fingerprint"] == rendered["fingerprint"] == fingerprint(folder, state)
                and approval["output_hash"] == rendered["output_hash"] == digest(folder / rendered["path"]))
    except (OSError, KeyError):
        return False


def approve(folder, state, reviewed):
    if not reviewed or not state.get("rendered"):
        raise ValueError("Review the full current export first")
    rendered = state["rendered"]
    current = fingerprint(folder, state)
    if current != rendered["fingerprint"] or digest(folder / rendered["path"]) != rendered["output_hash"]:
        raise ValueError("Content changed; export and review again")
    state["approval"] = {"fingerprint": current, "output_hash": rendered["output_hash"],
                         "scope": "technical only" if state["dry_run"] else "manual posting review"}
    save(folder, state)


def duration(path, kind):
    info = probe(path)
    stream = next((x for x in info["streams"] if x["codec_type"] == kind), None)
    if stream is None:
        raise ValueError(f"Missing {kind}: {path.name}")
    seconds = float(stream.get("duration", info["format"]["duration"]))
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("Invalid duration")
    return seconds


def audio_path(folder, state, key):
    return folder / state["assets"]["audio_" + key]["path"]


def render_shot(folder, state, key, force=False):
    speaker, default = SHOTS[key]
    dry = state["dry_run"]
    job = state["jobs"].setdefault(key, {"attempts": 0, "actual_spend_usd": 0.0})
    started = time.monotonic()
    try:
        relevant = []
        if force or job.get("status") != "complete":
            job["attempts"] += 1
        if not dry:
            relevant.append("video_" + key)
            if key != "reaction":
                relevant.append("audio_" + key)
        for role in relevant:
            if role not in state["assets"]:
                raise ValueError(f"Import cleared {role} first")
            asset = state["assets"][role]
            if not asset["cleared"] or digest(folder / asset["path"]) != asset["sha256"]:
                raise ValueError(f"Asset {role} changed; import and clear it again")
        if not dry and key != "reaction":
            audio = validate_speech_asset(folder, state, key)
            video = state["assets"]["video_" + key]
            if (video.get("audio_sha256") != audio["sha256"]
                    or video.get("dialogue_signature") != audio["dialogue_signature"]):
                raise ValueError(f"Reimport video_{key} synchronized to the current audio")
        if not dry:
            video = state['assets']['video_' + key]
            if video.get('visual_signature') != visual_signature(folder, state, key):
                raise ValueError(f'Reimport video_{key} for the current visual references and shot')
        seconds = default if dry else (float(state["shots"][key]["seconds"]) if key == "reaction"
                                      else duration(audio_path(folder, state, key), "audio"))
        if not 0 < seconds <= 20:
            raise ValueError("Invalid shot duration")
        cache_key = signature({"dry": dry, "shot": key, "seconds": seconds,
                               "assets": [state["assets"][role] for role in relevant],
                               "character": state["characters"][speaker], "v": 1})
        target = folder / "cache" / (key + "-" + cache_key + ".mp4")
        if (not force and target.exists() and job.get("status") == "complete"
                and job.get("key") == cache_key and digest(target) == job.get("sha256")):
            return target, seconds
        if not force and job.get("status") == "complete":
            job["attempts"] += 1
        job["status"] = "running"
        save(folder, state)
        temp = target.with_name(target.stem + ".tmp.mp4")
        if dry:
            color = {"a": "0x173d3c", "reaction": "0x303849", "b": "0x49402f"}[key]
            args = ["-f", "lavfi", "-i", f"color=c={color}:s=1080x1920:r=30:d={seconds}",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        else:
            video = folder / state["assets"]["video_" + key]["path"]
            if duration(video, "video") + 0.034 < seconds:
                raise ValueError("Video is shorter than finished dialogue/reaction; no silent stretching")
            args = ["-i", video]
            args += (["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"] if key == "reaction"
                     else ["-i", audio_path(folder, state, key)])
        ffmpeg(*args, "-t", str(seconds), "-map", "0:v:0", "-map", "1:a:0", "-vf",
               "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30",
               "-c:v", "libx264", "-threads", "2", "-preset", "ultrafast" if dry else "fast", "-crf", "22",
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-af", "apad", temp)
        temp.replace(target)
        job.update(status="complete", key=cache_key, sha256=digest(target), seconds=seconds)
        job.pop("error", None)
        return target, seconds
    except (ValueError, RuntimeError, OSError, KeyError) as error:
        job.update(status="failed", error=str(error))
        raise
    finally:
        job["elapsed_seconds"] = round(time.monotonic() - started, 3)
        save(folder, state)


def assemble(folder, state):
    if any(not line["rw"].strip() or not line["en"].strip() for line in state["dialogue"]):
        raise ValueError("Complete both Kinyarwanda dialogue lines and English translations")
    stamp = fingerprint(folder, state)
    segments, cues, elapsed = [], [], 0.0
    for key in SHOTS:
        segment, seconds = render_shot(folder, state, key)
        segments.append(segment)
        if key != "reaction":
            line = state["dialogue"][0 if key == "a" else 1]
            override = state["subtitle_overrides"].get(key, {})
            start, end = float(override.get("start", 0)), float(override.get("end", seconds))
            if not 0 <= start < end <= seconds:
                raise ValueError("Subtitle timing exceeds line audio or dry-run slot")
            cues.append({"start": elapsed + start, "end": elapsed + end, "text": line["en"]})
        elapsed += seconds
    if not 15 <= elapsed <= 20:
        raise ValueError(f"Pilot duration {elapsed:.2f}s is outside 15–20s")
    # Complete subtitles also supplied separately; dry preview visibly labeled throughout.
    out = folder / "exports" / stamp
    out.mkdir(parents=True, exist_ok=True)
    ass = export(cues, elapsed, out, "english")
    if state["dry_run"]:
        with ass.open("a", encoding="utf-8") as stream:
            stream.write(f"Dialogue: 1,0:00:00.00,{timestamp(elapsed, True)},Default,,0,0,0,,"
                         + r"{\an8\pos(540,180)}DRY RUN - NO LIP-SYNC" + "\n")
    # Copy/hard-link cached segments into the concat directory without global cwd changes.
    import shutil
    for idx, segment in enumerate(segments):
        shutil.copyfile(segment, out / f"segment-{idx}.mp4")
    listing = out / "concat.txt"
    listing.write_text("\n".join(f"file 'segment-{idx}.mp4'" for idx in range(3)), encoding="utf-8")
    final = out / ("DRY_RUN_NOT_FOR_POSTING.mp4" if state["dry_run"] else "episode_draft.mp4")
    cmd = [binary("ffmpeg"), "-hide_banner", "-nostdin", "-y", "-f", "concat", "-safe", "0", "-i",
           listing.name, "-vf", f"ass={ass.name}", "-c:v", "libx264", "-threads", "2", "-preset", "fast",
           "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", final.name]
    subprocess.run(cmd, cwd=out, check=True, capture_output=True)
    info = probe(final)
    video = next(x for x in info["streams"] if x["codec_type"] == "video")
    if (video["width"], video["height"]) != (1080, 1920) or not 15 <= float(info["format"]["duration"]) <= 20.1:
        raise ValueError("Output failed dimensions/duration check")
    ffmpeg("-v", "error", "-xerror", "-i", final, "-f", "null", "-")
    (out / "caption.txt").write_text(state["caption"] + "\n" + state["keywords"], encoding="utf-8")
    (out / "credits.json").write_text(json.dumps({"fictional": True, "dry_run": state["dry_run"],
                                               "assets": state["assets"], "lip_sync_verified": False},
                                              indent=2, ensure_ascii=False), encoding="utf-8")
    state["rendered"] = {"fingerprint": stamp, "path": str(final.relative_to(folder)),
                         "output_hash": digest(final), "duration": float(info["format"]["duration"]),
                         "lip_sync_verified": False}
    save(folder, state)
    return final
