import argparse
import json
import wave
from pathlib import Path

from src.media.tools import ffmpeg, probe
from src.subtitles.captions import export


def assemble(manifest: Path) -> Path:
    data = json.loads(manifest.read_text(encoding="utf-8"))
    folder = manifest.parent
    chunks = data["chunks"]
    rate = chunks[0]["sample_rate"]
    cursor = round(0.12 * rate)
    parts = [bytes(cursor * 2)]
    cues = []
    scenes = {}
    for i, chunk in enumerate(chunks):
        with wave.open(chunk["path"], "rb") as wav:
            if wav.getnchannels() != 1 or wav.getsampwidth() != 2 or wav.getframerate() != rate:
                raise ValueError("Need consistent mono PCM16 speech chunks")
            samples = wav.getnframes()
            raw = wav.readframes(samples)
        start = cursor / rate
        scenes.setdefault(str(chunk["scene"]), {"start": start, "end": start})
        parts.append(raw)
        cursor += samples
        end = cursor / rate
        cues.append({"start": start, "end": end, "text": chunk["caption"], "scene": chunk["scene"]})
        scenes[str(chunk["scene"])]["end"] = end
        if i < len(chunks) - 1:
            pause = 0.18 if chunks[i + 1]["scene"] != chunk["scene"] else 0.06
        else:
            pause = 0.24
        silence = round(pause * rate)
        parts.append(bytes(silence * 2))
        cursor += silence
    raw = folder / "narration_assembled_raw.wav"
    with wave.open(str(raw), "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(parts))
    final = folder / "cosby_show_v2_narration.wav"
    ffmpeg("-i", raw, "-af", "loudnorm=I=-16:TP=-1.5:LRA=7", "-ar", "48000", "-c:a", "pcm_s16le", final)
    ffmpeg("-i", final, "-c:a", "libmp3lame", "-q:a", "2", final.with_suffix(".mp3"))
    duration = float(probe(final)["format"]["duration"])
    if not 30 <= duration <= 35:
        raise ValueError(f"Narration duration {duration:.3f}s outside target; revise model speed")
    export(cues, duration, folder.parent / "subtitles", "cosby_show_v2_subtitles")
    timeline = {
        "duration_seconds": duration,
        "caption_timing_basis": "synthesis_sample_counts",
        "review_status": "Actual phrase boundaries measured; full listening/pronunciation review pending",
        "voice_likeness": "user approved",
        "cues": cues,
        "scenes": scenes,
        "external_cost_usd": 0,
        "voice_audio_uploaded": False,
    }
    (folder / "narration_timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    storyboard = folder.parent / "storyboard/cosby_show_v2_storyboard.json"
    board = json.loads(storyboard.read_text(encoding="utf-8"))
    board["target_seconds"] = duration
    board["script_status"] = (
        "Synthesized with approved personal voice; full narration listening review pending"
    )
    for scene in board["scenes"]:
        start = 0.0 if scene["id"] == 1 else scenes[str(scene["id"])]["start"]
        end = scenes[str(scene["id"] + 1)]["start"] if scene["id"] < 7 else duration
        scene.update(
            start=start,
            target_duration=end - start,
            caption_timing={"status": "generated audio sample counts", "start": start, "end": end},
        )
    storyboard.write_text(json.dumps(board, indent=2), encoding="utf-8")
    return final


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    print(assemble(parser.parse_args().manifest))
