"""Discover trusted local plugins without importing them until explicitly run."""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent / "plugins"
API_VERSION = 1


@dataclass(frozen=True)
class Plugin:
    id: str
    name: str
    description: str
    directory: Path

    def run(self, argv: list[str]) -> int:
        entry = self.directory / "plugin.py"
        module_name = "_pokautplus_plugin_" + self.id.replace("-", "_")
        # Treat the entry point as a package so plugin-local relative imports work.
        spec = importlib.util.spec_from_file_location(
            module_name, entry, submodule_search_locations=[str(self.directory)]
        )
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Cannot load plugin {self.id}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        try:
            spec.loader.exec_module(module)
            run = getattr(module, "run", None)
            if not callable(run):
                raise ValueError(f"Plugin {self.id} has no run(argv) entry point")
            result = run(argv)
            if type(result) is not int:
                raise ValueError("Plugin entry point must return an integer exit code")
            return result
        finally:
            for name in list(sys.modules):
                if name == module_name or name.startswith(module_name + "."):
                    sys.modules.pop(name, None)


def discover(root: Path = PLUGIN_ROOT) -> dict[str, Plugin]:
    result: dict[str, Plugin] = {}
    root = root.resolve()
    for folder in sorted(root.iterdir()) if root.is_dir() else ():
        manifest = folder / "manifest.json"
        if not folder.is_dir() or not manifest.is_file():
            continue
        if folder.resolve().parent != root or manifest.resolve().parent != folder.resolve():
            raise ValueError(f"Plugin path escapes the plugin directory: {folder}")
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"Invalid manifest: {manifest}")
        plugin_id = data.get("id")
        if not isinstance(plugin_id, str) or not re.fullmatch(r"[a-z][a-z0-9-]*", plugin_id):
            raise ValueError(f"Invalid plugin ID in {manifest}")
        if folder.name != plugin_id or plugin_id in result:
            raise ValueError(f"Plugin directory must match its unique ID: {plugin_id}")
        if type(data.get("api_version")) is not int or data["api_version"] != API_VERSION:
            raise ValueError(f"Unsupported API version for {plugin_id}")
        if not all(isinstance(data.get(key), str) and data[key].strip() for key in ("name", "description")):
            raise ValueError(f"Missing plugin name or description: {plugin_id}")
        entry = folder / "plugin.py"
        if not entry.is_file() or entry.resolve().parent != folder.resolve():
            raise ValueError(f"Invalid plugin.py: {plugin_id}")
        result[plugin_id] = Plugin(plugin_id, data["name"], data["description"], folder.resolve())
    return result
