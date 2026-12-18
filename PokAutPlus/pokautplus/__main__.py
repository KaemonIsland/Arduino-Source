"""Development CLI: diagnostics and read-only plugins, no automated HOME moves."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, hardware, video
from .plugins import discover


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="pokautplus", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("devices", help="List candidate serial ports (does not connect)")
    probe = sub.add_parser("probe", help="Check controller connection; no input by default")
    source = probe.add_mutually_exclusive_group(required=True)
    source.add_argument("--port", help="Explicit COM port, e.g. COM3")
    source.add_argument("--fake", action="store_true", help="Test without real hardware")
    probe.add_argument("--tap-right", action="store_true", help="Send one D-pad Right diagnostic")
    probe.add_argument("--confirm-home-menu", action="store_true", help="Confirm Switch is on Home menu")

    for command in ("capture", "preview"):
        camera = sub.add_parser(command, help="Capture HDMI without controller access")
        camera.add_argument("--camera", required=True, type=int, help="Capture device index")
        camera.add_argument("--backend", choices=("auto", "dshow", "msmf"), default="auto")
        if command == "capture":
            camera.add_argument("--out", type=Path, required=True)
    sub.add_parser("plugins", help="List plugin manifests (does not execute plugins)")
    run = sub.add_parser("run", help="Run a trusted, installed plugin")
    run.add_argument("plugin_id")
    run.add_argument("plugin_args", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    if args.command == "devices":
        answer = hardware.bindings().list_serial_ports()
    elif args.command == "probe":
        answer = hardware.probe(args.port, fake=args.fake, tap_right=args.tap_right,
                                confirmed_home_menu=args.confirm_home_menu)
    elif args.command == "capture":
        answer = video.save_frame(args.camera, args.out, backend=args.backend)
    elif args.command == "preview":
        video.preview(args.camera, backend=args.backend)
        return 0
    elif args.command == "plugins":
        answer = [{"id": p.id, "name": p.name, "description": p.description} for p in discover().values()]
    else:
        plugins = discover()
        if args.plugin_id not in plugins:
            raise ValueError(f"Unknown plugin: {args.plugin_id}")
        return plugins[args.plugin_id].run(args.plugin_args)
    print(json.dumps(answer, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        sys.exit(130)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
