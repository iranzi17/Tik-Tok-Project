from pathlib import Path

from src.media.tools import ffmpeg


def mix(narration: Path, output: Path, duration: float, music: Path | None = None) -> None:
    args = ["-i", str(narration)]
    if music:
        args += ["-stream_loop", "-1", "-i", str(music)]
        graph = (
            "[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[n][key];"
            "[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.12[m];"
            "[m][key]sidechaincompress=threshold=0.025:ratio=8:attack=20:release=350[duck];"
            "[n][duck]amix=inputs=2:duration=first:normalize=0,"
        )
    else:
        graph = "[0:a]aresample=48000,"
    graph += f"afade=t=in:d=0.05,afade=t=out:st={max(0, duration - 0.25)}:d=0.25,loudnorm=I=-16:TP=-1.8:LRA=7,aresample=48000,apad,atrim=duration={duration}[out]"
    ffmpeg(
        *args,
        "-filter_complex",
        graph,
        "-map",
        "[out]",
        "-t",
        str(duration),
        "-ar",
        "48000",
        "-ac",
        "2",
        "-c:a",
        "pcm_s16le",
        output,
    )
