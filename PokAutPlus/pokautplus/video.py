"""Explicitly selected HDMI capture; never opens a microphone or sends inputs."""
from __future__ import annotations

import time
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def capture(index: int, width: int = 1920, height: int = 1080, backend: str = "auto"):
    if index < 0:
        raise ValueError("Camera index must be nonnegative")
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("Install opencv-python using setup.ps1.") from exc
    api = {"auto": cv2.CAP_ANY, "dshow": cv2.CAP_DSHOW, "msmf": cv2.CAP_MSMF}[backend]
    camera = cv2.VideoCapture(index, api)
    try:
        if not camera.isOpened():
            raise RuntimeError(f"Cannot open camera {index}. Close other apps using the capture card.")
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        yield cv2, camera
    finally:
        camera.release()


def save_frame(index: int, output: Path, *, backend: str = "auto") -> dict:
    """Warm up capture briefly and save one frame, reporting actual resolution."""
    output = Path(output)
    if output.suffix.lower() != ".png":
        raise ValueError("Screenshot output must use .png")
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite {output}")
    with capture(index, backend=backend) as (cv2, camera):
        deadline = time.monotonic() + 5
        frame = None
        start = time.monotonic()
        while time.monotonic() < deadline:
            ok, candidate = camera.read()
            if ok and candidate is not None and time.monotonic() - start >= 0.3:
                frame = candidate
                break
            if not ok:
                time.sleep(0.05)
        if frame is None:
            raise RuntimeError("No usable HDMI frame received.")
        ok, encoded = cv2.imencode(".png", frame)
        if not ok:
            raise RuntimeError("Failed to encode screenshot")
        with output.open("xb") as file:
            file.write(encoded.tobytes())
        return {"file": str(output), "width": int(frame.shape[1]), "height": int(frame.shape[0])}


def preview(index: int, *, backend: str = "auto") -> None:
    with capture(index, backend=backend) as (cv2, camera):
        title = "PokAutPlus HDMI preview — Q to close"
        try:
            while True:
                ok, frame = camera.read()
                if not ok or frame is None:
                    raise RuntimeError("HDMI capture interrupted")
                cv2.imshow(title, frame)
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
                if cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                    break
        finally:
            cv2.destroyAllWindows()
