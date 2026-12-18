"""Adapter for the fork's actual SwitchProController bindings; no firmware changes."""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_BINDINGS = APP_ROOT.parent / "SerialPrograms" / "Source" / "PythonBindings"


def bindings():
    for directory in (APP_ROOT / "native", UPSTREAM_BINDINGS):
        if (directory / "pokemon_automation").is_dir():
            if str(directory) not in sys.path:
                sys.path.insert(0, str(directory))
            break
    try:
        return importlib.import_module("pokemon_automation")
    except ImportError as exc:
        raise RuntimeError("Controller bindings not found. Use the Windows artifact or run build-native.ps1.") from exc


def probe(port: str | None = None, *, fake: bool = False, tap_right: bool = False,
          confirmed_home_menu: bool = False) -> dict:
    """Handshake only by default. An explicit diagnostic can send exactly one D-pad tap."""
    if not fake and not port:
        raise ValueError("Specify the exact COM port; no automatic connection attempts.")
    if tap_right and not fake and not confirmed_home_menu:
        raise ValueError("Put the Switch on its Home menu and pass --confirm-home-menu first.")
    pa = bindings()
    backend = pa.FakeController() if fake else None
    with pa.SwitchProController(port, backend=backend) as controller:
        result = {
            "mode": "fake" if fake else "hardware",
            "ready": controller.is_ready(),
            "status": controller.current_status(),
            "controller": controller.controller_name(),
            "input_sent": False,
        }
        if not result["ready"]:
            raise RuntimeError("Controller disconnected before the test.")
        if tap_right:
            controller.push_dpad("right", hold_ms=80, release_ms=120)
            controller.wait_for_all_requests()
            result["input_sent"] = True
        result["neutral_acknowledged"] = controller.cancel_all_and_wait()
        if not result["neutral_acknowledged"]:
            raise RuntimeError("Controller did not acknowledge neutral state. Disconnect the Pico if necessary.")
        if fake:
            result["fake_commands"] = backend.commands()
        return result
