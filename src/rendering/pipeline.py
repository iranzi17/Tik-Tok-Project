import hashlib
import json
from pathlib import Path

from src.audio.mix import mix
from src.media.tools import ffmpeg, probe
from src.quality_control.check import inspect
from src.subtitles.captions import export
from src.video_providers.base import ImportedVideo


def render(manifest: Path, *, production: bool = True) -> Path:
    plan = json.loads(manifest.read_text(encoding="utf-8"))
    folder = manifest.parent.resolve()
    out = folder / "outputs"
    out.mkdir(exist_ok=True)
    if plan.get("caption_timing_basis") not in {"manually_reviewed_audio", "forced_alignment_reviewed"}:
        raise ValueError("Caption timing must be reviewed against actual narration")
    if len(plan["scenes"]) != 7:
        raise ValueError("Seven scenes required")
    narration = folder / plan["narration"]
    if production:
        narration_rights = dict(plan.get("narration_rights", {}))
        narration_rights["path"] = narration
        ImportedVideo().acquire(narration_rights)
    duration = float(probe(narration)["format"]["duration"])
    if not 30 <= duration <= 35:
        raise ValueError("Narration must run 30–35 seconds; revise delivery instead of silently accelerating")
    if abs(sum(s["duration"] for s in plan["scenes"]) - duration) > 0.1:
        raise ValueError("Scene durations must match measured narration")
    segments = []
    for i, scene in enumerate(plan["scenes"]):
        asset = dict(scene["asset"])
        asset["path"] = folder / asset["path"]
        source = ImportedVideo().acquire(asset)
        metadata = probe(source)
        stream = next(s for s in metadata["streams"] if s["codec_type"] == "video")
        if (
            int(stream.get("nb_frames", "2")) <= 1
            or float(metadata["format"]["duration"]) < scene["duration"]
        ):
            raise ValueError("Need moving video at least as long as scene")
        signature = hashlib.sha256(
            source.read_bytes() + json.dumps(scene, sort_keys=True).encode()
        ).hexdigest()[:16]
        target = out / f"segment_{signature}.mp4"
        if not target.exists():
            ffmpeg(
                "-i",
                source,
                "-t",
                str(scene["duration"]),
                "-an",
                "-vf",
                "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "19",
                "-pix_fmt",
                "yuv420p",
                target,
            )
        segments.append(target)
    listing = out / "concat.txt"
    listing.write_text("\n".join("file '" + p.name + "'" for p in segments))
    joined = out / "picture.mp4"
    ffmpeg("-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", joined)
    music = plan.get("music")
    if music:
        music = dict(music)
        music["path"] = folder / music["path"]
        music_path = ImportedVideo().acquire(music)
    else:
        music_path = None
    mixed = out / "mix.wav"
    mix(narration, mixed, duration, music_path)
    ffmpeg("-i", narration, "-c:a", "pcm_s16le", out / "cosby_show_v2_narration.wav")
    ffmpeg("-i", narration, "-c:a", "libmp3lame", "-q:a", "2", out / "cosby_show_v2_narration.mp3")
    ass = export(plan["captions"], duration, out, "cosby_show_v2_subtitles")
    # Relative ASS path avoids Windows drive-colon filter escaping.
    import os

    previous = Path.cwd()
    try:
        os.chdir(out)
        final = out / ("cosby_show_v2_final.mp4" if production else "technical_assembly.mp4")
        ffmpeg(
            "-i",
            joined,
            "-i",
            mixed,
            "-vf",
            f"ass={ass.name}",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-crf",
            "19",
            "-preset",
            "fast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-t",
            str(duration),
            final,
        )
    finally:
        os.chdir(previous)
    inspect(final, production=production)
    return final


def smoke(folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    final = folder / "technical_smoke_test.mp4"
    export([{"start": 0, "end": 32, "text": "TECHNICAL TEST ONLY"}], 32, folder, "smoke")
    import os

    previous = Path.cwd()
    try:
        os.chdir(folder)
        ffmpeg(
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=1080x1920:rate=30:duration=32",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:sample_rate=48000:duration=32",
            "-vf",
            "ass=smoke.ass",
            "-af",
            "volume=0.03,afade=t=in:d=0.2,afade=t=out:st=31.5:d=0.5",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-crf",
            "28",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            final,
        )
    finally:
        os.chdir(previous)
    inspect(final, production=False)
    return final
