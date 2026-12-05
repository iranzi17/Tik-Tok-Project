import argparse
import logging
from pathlib import Path

from src.rendering.pipeline import render, smoke

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["smoke", "render", "documentary"])
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    if args.command == "render" and not args.manifest:
        parser.error("--manifest required")
    if args.command == "documentary":
        from src.rendering.editorial import render_editorial

        print(render_editorial())
        raise SystemExit(0)
    print(
        render(args.manifest.resolve())
        if args.command == "render"
        else smoke(Path("projects/cosby_show_v2/outputs/smoke").resolve())
    )
