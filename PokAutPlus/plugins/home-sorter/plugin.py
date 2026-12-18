"""Run the tested offline sorter or recognize a single explicitly captured Judge screen."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
from . import smart_sorter


def run(argv: list[str]) -> int:
    if argv and argv[0] == "judge-camera":
        from pokautplus.video import save_frame
        parser = argparse.ArgumentParser(description="Read Judge ratings from the current HDMI screen")
        parser.add_argument("--camera", type=int, required=True)
        parser.add_argument("--backend", choices=("auto", "dshow", "msmf"), default="auto")
        parser.add_argument("--tesseract")
        parser.add_argument("--out")
        args = parser.parse_args(argv[1:])
        with TemporaryDirectory() as folder:
            screenshot = Path(folder) / "judge.png"
            save_frame(args.camera, screenshot, backend=args.backend)
            forwarded = ["judge", str(screenshot)]
            if args.tesseract:
                forwarded.extend(["--tesseract", args.tesseract])
            if args.out:
                forwarded.extend(["--out", args.out])
            return smart_sorter.main(forwarded)
    return smart_sorter.main(argv)
