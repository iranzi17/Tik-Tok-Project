"""Rights-aware local documentary assembly with intact archival photo insets."""

import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from src.audio.mix import mix
from src.media.tools import ffmpeg
from src.quality_control.check import inspect

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "projects/cosby_show_v2"
ASSETS = ROOT / "assets/licensed"


def font(size: int, bold: bool = False):
    return ImageFont.truetype(
        str(Path("C:/Windows/Fonts") / ("segoeuib.ttf" if bold else "segoeui.ttf")), size
    )


def overlay(
    path: Path,
    title: str,
    tag: str,
    photo: str | None = None,
    credit: str = "",
    subtitle: str = "",
    opening: bool = False,
    closing: bool = False,
) -> None:
    image = Image.new("RGBA", (1080, 1920))
    draw = ImageDraw.Draw(image)
    # Gentle top and bottom scrims preserve moving background throughout.
    for y in range(1920):
        alpha = int(max(0, 1 - y / 700) * 180 + max(0, (y - 1200) / 720) * 150)
        if alpha:
            draw.line((0, y, 1080, y), fill=(5, 9, 15, alpha))
    gold = (231, 186, 113, 255)
    draw.rectangle((100, 145, 160, 150), fill=gold)
    draw.text((100, 173), tag, font=font(30, True), fill=gold)
    draw.text((100, 230), title, font=font(65 if len(title) < 22 else 55, True), fill="white")
    if subtitle:
        draw.text((100, 318), subtitle, font=font(37), fill=(220, 224, 229, 255))
    if photo:
        picture = Image.open(ASSETS / photo).convert("RGBA")
        picture.thumbnail((780, 840), Image.Resampling.LANCZOS)
        x = 100 + (800 - picture.width) // 2
        y = 390
        draw.rectangle(
            (x - 5, y - 5, x + picture.width + 5, y + picture.height + 5), fill=(240, 237, 226, 255)
        )
        image.alpha_composite(picture, (x, y))
        draw = ImageDraw.Draw(image)
        draw.text((100, 1263), credit, font=font(27), fill=(225, 228, 231, 255))
    if opening:
        draw.text((100, 340), "Behind the laughter", font=font(62), fill="white")
        draw.text((100, 1210), "Illustrative stock • authentic photographs", font=font(33), fill="white")
        draw.text(
            (100, 1260),
            "AI narration in the creator's approved voice",
            font=font(30),
            fill=(215, 220, 225, 255),
        )
    if closing:
        draw.text((100, 350), "Behind the laughter", font=font(59), fill="white")
        draw.text((100, 1120), "Music: Cylinder Five", font=font(35), fill="white")
        draw.text((100, 1170), "Chris Zabriskie • CC BY 4.0", font=font(30), fill="white")
        draw.text((100, 1215), "chriszabriskie.com/cylinders", font=font(28), fill="white")
    image.save(path)


def render_history_scene(build: Path, target: Path) -> None:
    """Cut historical context on the three actual narration phrase boundaries."""
    specs = [
        ("projector_856593.mp4", 0.7, 105, None, ""),
        (
            "crt_televisions_6955102.mp4",
            3.8,
            106,
            "House used for the Cosby Show (48072660056).jpg",
            "Exterior: Ajay Suresh • CC BY 2.0",
        ),
        ("crt_televisions_6955102.mp4", 7.4, 85, None, ""),
    ]
    paths = []
    for j, (file, offset, frames, photo, credit) in enumerate(specs):
        graphic = build / f"history_overlay_{j}.png"
        overlay(
            graphic,
            "1984–1992",
            "THE BROADCAST YEARS",
            photo,
            credit,
            "A family at the center of American TV",
        )
        if j == 2:
            image = Image.open(graphic).convert("RGBA")
            draw = ImageDraw.Draw(image)
            draw.text((100, 580), "#1", font=font(150, True), fill="white")
            draw.text((100, 790), "FIVE TOP-RATED SEASONS", font=font(46, True), fill="white")
            draw.text((100, 870), "1985–1990", font=font(38), fill="white")
            draw.text((100, 940), "1989–90 tied with Roseanne", font=font(32), fill="white")
            image.save(graphic)
        segment = build / f"history_{j}.mp4"
        graph = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            "setsar=1,fps=30,eq=contrast=1.06:brightness=-0.035:saturation=0.75[bg];"
            "[bg][1:v]overlay=0:0:shortest=1[v]"
        )
        ffmpeg(
            "-ss",
            str(offset),
            "-i",
            ASSETS / file,
            "-loop",
            "1",
            "-framerate",
            "30",
            "-i",
            graphic,
            "-filter_complex",
            graph,
            "-map",
            "[v]",
            "-an",
            "-frames:v",
            str(frames),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            segment,
        )
        paths.append(segment)
    listing = build / "history_list.txt"
    listing.write_text("\n".join("file '" + p.name + "'" for p in paths), encoding="utf-8")
    ffmpeg("-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", target)


def render_editorial() -> Path:
    from src.video_providers.base import ImportedVideo

    manifest = json.loads((PROJECT / "sources/asset_rights_manifest.json").read_text(encoding="utf-8"))
    for asset in manifest["assets"]:
        if asset.get("used_in_cut"):
            request = dict(asset, path=ROOT / asset["path"])
            ImportedVideo().acquire(request)
    timeline = json.loads((PROJECT / "audio/narration_timeline.json").read_text(encoding="utf-8"))
    storyboard = json.loads(
        (PROJECT / "storyboard/cosby_show_v2_storyboard.json").read_text(encoding="utf-8")
    )
    out = PROJECT / "outputs"
    build = out / "editorial_build"
    build.mkdir(parents=True, exist_ok=True)
    configs = [
        (
            "crt_televisions_6955102.mp4",
            0.0,
            "THE COSBY SHOW",
            "A TELEVISION LEGACY",
            None,
            "",
            "",
            True,
            False,
        ),
        (
            "projector_856593.mp4",
            0.7,
            "1984–1992",
            "THE BROADCAST YEARS",
            "House used for the Cosby Show (48072660056).jpg",
            "Exterior: Ajay Suresh • CC BY 2.0",
            "A family at the center of American TV",
            False,
            False,
        ),
        (
            "curtain_7946010.mp4",
            1.3,
            "Phylicia Rashad",
            "BEYOND THE HUXTABLES",
            "PhyliciaRashad-byPhilipRomano.jpg",
            "Photo: Wiki-nPhoenix, 2025 • CC BY 4.0",
            "Directing Purpose",
            False,
            False,
        ),
        (
            "camera_10253357.mp4",
            0.1,
            "Keshia Knight Pulliam",
            "LIFE AFTER RUDY",
            "Keshia Knight Pulliam.jpg",
            "Photo: Paula R. Lively, 2015 • CC BY 2.0",
            "Wife Stalker • 2025",
            False,
            False,
        ),
        (
            "theater_3975494.mp4",
            5.0,
            "Malcolm-Jamal Warner",
            "REMEMBERING THEO",
            "Malcolm-Jamal Warner.jpg",
            "Photo: Sean Coon, 2007 • CC BY-SA 2.0",
            "1970–2025",
            False,
            False,
        ),
        (
            "projector_856593.mp4",
            11.0,
            "A complicated legacy",
            "BEHIND THE LAUGHTER",
            None,
            "",
            "Bill Cosby's sexual assault cases",
            False,
            False,
        ),
        (
            "crt_televisions_6955102.mp4",
            9.3,
            "THE COSBY SHOW",
            "THE STORY CONTINUES",
            None,
            "",
            "",
            False,
            True,
        ),
    ]
    previous = Path.cwd()
    shots = []
    try:
        os.chdir(build)
        for i, (scene, config) in enumerate(zip(storyboard["scenes"], configs)):
            if i == 1:
                target = build / "shot_02.mp4"
                render_history_scene(build, target)
                shots.append(target)
                print("Rendered historical context as three phrase-timed moving shots", flush=True)
                continue
            file, offset, title, tag, photo, credit, sub, first, last = config
            start_frame = round(scene["start"] * 30)
            end_frame = round((scene["start"] + scene["target_duration"]) * 30)
            frames = end_frame - start_frame
            duration = frames / 30
            graphic = build / f"overlay_{i + 1:02}.png"
            overlay(graphic, title, tag, photo, credit, sub, first, last)
            target = build / f"shot_{i + 1:02}.mp4"
            graph = (
                "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
                "crop=1080:1920,setsar=1,fps=30,"
                "eq=contrast=1.06:brightness=-0.035:saturation=0.75[bg];"
                "[1:v]format=rgba[fg];[bg][fg]overlay=0:0:shortest=1"
            )
            if first:
                graph += ",fade=t=in:d=0.18"
            if last:
                graph += f",fade=t=out:st={duration - 0.35}:d=0.35"
            graph += "[v]"
            ffmpeg(
                "-ss",
                str(offset),
                "-i",
                ASSETS / file,
                "-loop",
                "1",
                "-framerate",
                "30",
                "-i",
                graphic,
                "-filter_complex",
                graph,
                "-map",
                "[v]",
                "-an",
                "-frames:v",
                str(frames),
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "19",
                "-pix_fmt",
                "yuv420p",
                target,
            )
            shots.append(target)
            print(f"Rendered scene {i + 1}/7 ({duration:.3f}s)", flush=True)
        listing = build / "shots.txt"
        listing.write_text("\n".join("file '" + p.name + "'" for p in shots), encoding="utf-8")
        picture = build / "picture.mp4"
        ffmpeg("-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", picture)
        mixed = build / "mix.wav"
        mix(
            PROJECT / "audio/cosby_show_v2_narration.wav",
            mixed,
            timeline["duration_seconds"],
            ROOT / "assets/music/cylinder_five.m4a",
        )
        ass = PROJECT / "subtitles/cosby_show_v2_subtitles.ass"
        import shutil

        shutil.copyfile(ass, build / "captions.ass")
        final = out / "cosby_show_v2_final.mp4"
        ffmpeg(
            "-i",
            picture,
            "-i",
            mixed,
            "-vf",
            "ass=captions.ass",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-movflags",
            "+faststart",
            "-af",
            "apad",
            "-t",
            str(round(timeline["duration_seconds"] * 30) / 30),
            final,
        )
    finally:
        os.chdir(previous)
    inspect(final, production=True)
    return final


if __name__ == "__main__":
    print(render_editorial())
