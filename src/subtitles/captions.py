import textwrap
from pathlib import Path


def validate(cues: list[dict], duration: float) -> None:
    previous = 0.0
    for cue in cues:
        if not previous <= cue["start"] < cue["end"] <= duration + 0.05:
            raise ValueError("Captions overlap or exceed actual audio timeline")
        if any(x in cue["text"] for x in ("{", "}", "\\")):
            raise ValueError("ASS control characters are not allowed")
        if len(cue["text"]) > 90:
            raise ValueError("Split long caption into phrases")
        previous = cue["end"]


def timestamp(seconds: float, ass: bool = False) -> str:
    units = round(seconds * (100 if ass else 1000))
    base = 100 if ass else 1000
    sec, sub = divmod(units, base)
    minute, sec = divmod(sec, 60)
    hour, minute = divmod(minute, 60)
    return f"{hour}:{minute:02}:{sec:02}.{sub:02}" if ass else f"{hour:02}:{minute:02}:{sec:02},{sub:03}"


def export(cues: list[dict], duration: float, folder: Path, stem: str) -> Path:
    validate(cues, duration)
    folder.mkdir(parents=True, exist_ok=True)
    srt = []
    ass = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "[V4+ Styles]",
        "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
        "Style: Default,Arial,56,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,0,0,1,3,1,2,100,180,380,1",
        "[Events]",
        "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text",
    ]
    for i, c in enumerate(cues, 1):
        lines = textwrap.wrap(c["text"], 29)
        if len(lines) > 3:
            raise ValueError("Caption exceeds mobile safe region")
        srt.append(f"{i}\n{timestamp(c['start'])} --> {timestamp(c['end'])}\n" + "\n".join(lines))
        ass.append(
            f"Dialogue: 0,{timestamp(c['start'], True)},{timestamp(c['end'], True)},Default,,0,0,0,,"
            + r"\N".join(lines)
        )
    (folder / f"{stem}.srt").write_text("\n\n".join(srt) + "\n", encoding="utf-8")
    target = folder / f"{stem}.ass"
    target.write_text("\n".join(ass) + "\n", encoding="utf-8")
    return target
