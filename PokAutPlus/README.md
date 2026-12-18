# PokAutPlus — hardware and plugin foundation (0.1.0)

A standalone Python companion in the renamed Pokémon Automation fork. It uses
the existing GUI-free CoreLib and Python bindings, not the original desktop
executable. The original Pokémon Automation source/install are unchanged.
This is an unofficial project; there is no affiliation with Nintendo or The
Pokémon Company.

## What works in this milestone

- Serial port listing and explicitly selected PABotBase2 controller handshake.
- Fake-controller diagnostic; optional single D-pad Right diagnostic with an
  explicit Home-menu confirmation. No automatic button sequences.
- HDMI live preview and single screenshot capture using OpenCV.
- Local plugin discovery through versioned JSON manifests; importing a plugin
  happens only when explicitly run.
- First read-only HOME plugin: English Judge OCR on a saved image or the current
  HDMI screen, plus classification of existing unsorted dry-run JSON exports.
- Windows x64/Python 3.12 native build workflow. Native module is independent of
  the Python plugin files.

No account access, save editing, trades, releases, automatic HOME navigation,
box moves, or full desktop UI yet. Judge recognition has been tested on limited
screenshots, not a live scan. A controller handshake may still require compatible
firmware; don't flash or replace your working firmware merely to test this.

## Quick start on Windows (no compiler)

1. Install 64-bit Python **3.12** (with the Windows Python launcher).
2. Download and extract the `PokAutPlus-windows-x64-py312` artifact from the
   successful **PokAutPlus Windows native** GitHub Actions run. The artifact
   contains the Python controller package and native `_pa_core*.pyd` module.
   If a run has not succeeded, the artifact is not available yet.
3. Open PowerShell in the extracted folder. Run:

   ```powershell
   .\setup.ps1
   .\run.ps1 plugins
   .\run.ps1 probe --fake --tap-right
   ```

   If local PowerShell policy blocks these scripts, run them in a fresh session
   with `powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1`;
   this changes policy only for the launched process. You can alternatively
   use the venv interpreter directly: `.\.venv\Scripts\python.exe -m pokautplus plugins`.

## Hardware verification

First use the original application to note your Pico's real COM port and verify
that the device is configured as a supported controller. Then **close the original
application** (or release BOTH its serial port and video device). Do not connect two
applications to the same hardware. Keep your Switch on its console Home menu,
not Pokémon HOME, for the test. The example COM3/index 0 are placeholders.

```powershell
.\run.ps1 devices
.\run.ps1 probe --port COM3
.\run.ps1 preview --camera 0
```

If preview shows a webcam rather than HDMI, close it with Q and choose another
index. On Windows, try `--backend dshow` or `--backend msmf` if needed. No
automatic camera scan or switch inputs are performed by preview. The optional
single-input diagnostic can be done separately from preview:

```powershell
.\run.ps1 probe --port COM3 --tap-right --confirm-home-menu
```

Confirm manually that the Home menu selection moved one position. The command
reports that the device processed the input, not that the game visually changed.
A failed handshake is a reason to stop and investigate, not to change firmware
automatically. Ctrl+C exits the diagnostic; the controller context closes and
cancels outstanding commands. If neutral state isn't acknowledged, disconnect
the Pico if necessary.

## HOME plugin

Install Tesseract OCR with English language data for Judge recognition. It is
not included in the Windows artifact; no need for it until you try OCR.

Manually open HOME, select Check Summary and press Y twice to reach Judge view.
R advances while keeping Judge view, whereas B then reopening resets it.
The plugin verifies the Judge banner and never assumes a mode from key presses.

```powershell
.\run.ps1 run home-sorter judge-camera --camera 0 --out judge-result.json
.\run.ps1 capture --camera 0 --out screen.png
.\run.ps1 run home-sorter judge screen.png
.\run.ps1 run home-sorter inventory --living "C:\path\living_boxes_unsorted.json" --reject "C:\path\reject_boxes_unsorted.json" --out collection-preview.json
```

Unknown or conflicting Judge ratings remain unknown; no moves are generated.
See [plugin documentation](plugins/home-sorter/README.md) for schema, category
priority, annotations, metadata provenance and limitations.

## Source development

```powershell
git clone --branch pokautplus-mvp https://github.com/KaemonIsland/PokAutPlus.git
cd PokAutPlus\PokAutPlus
.\setup.ps1
.\run.ps1 probe --fake --tap-right
```

For live controller access from a source checkout, copy the `native/` folder
from a compatible Windows artifact into this app directory, OR install Visual
Studio 2022 C++ build tools and CMake 3.24+, then run `.\build-native.ps1`.
The script compiles only CoreLib and `_pa_core`, not the GUI or firmware.
The package is loaded lazily from `native/` or the fork's PythonBindings directory.

After the initial native build, edit Python files or add plugins and rerun the
CLI; no C++ recompilation or application reinstall is required for those changes.
A new native artifact is necessary when upgrading the native core, interpreter
ABI, or hardware protocol. Dependencies may need separate updates.

## Add a trusted local plugin

Create `plugins/my-plugin/manifest.json`:

```json
{"id":"my-plugin","name":"My Plugin","description":"Local test","api_version":1}
```

Add `plugins/my-plugin/plugin.py`:

```python
def run(argv: list[str]) -> int:
    print("Plugin arguments:", argv)
    return 0
```

Then `.\run.ps1 plugins` and `.\run.ps1 run my-plugin`. New or changed
plugin code is read on each command. Plugins run with the same privileges as
the Python process; manifests are not a sandbox or security boundary. Only
install code you trust. Do not expose the hardware to untrusted plugins.

## Tests

From this directory:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m unittest discover -s plugins/home-sorter -p "test_*.py" -v
```

The next milestone is hardware validation by the owner, then a guarded HOME
scanner (screen recognition, bounded Y transitions, identity/slot verification,
checkpoints and dry-run review) before any sorting. FastAPI/React UI and SQLite
inventory are planned after the hardware proof.
