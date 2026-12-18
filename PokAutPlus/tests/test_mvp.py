import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pokautplus import hardware
from pokautplus.plugins import discover
from pokautplus.__main__ import main


class PluginTests(unittest.TestCase):
    def test_list_and_load_only_on_request(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            p = root / "demo"
            p.mkdir()
            (p / "manifest.json").write_text(json.dumps(
                {"id": "demo", "name": "Demo", "description": "Test", "api_version": 1}
            ))
            (p / "plugin.py").write_text("from .helper import number\ndef run(argv): return number\n")
            (p / "helper.py").write_text("number = 7\n")
            self.assertEqual(discover(root)["demo"].run([]), 7)
            (p / "plugin.py").write_text("raise RuntimeError('not imported during discovery')\n")
            self.assertIn("demo", discover(root))

    def test_incompatible_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "demo"
            p.mkdir()
            (p / "manifest.json").write_text(json.dumps({"id": "demo", "api_version": 2}))
            with self.assertRaisesRegex(ValueError, "Unsupported API"):
                discover(Path(directory))

    def test_home_plugin_present(self):
        self.assertIn("home-sorter", discover())


class HardwareTests(unittest.TestCase):
    def test_unconfirmed_real_input_rejected_before_loading(self):
        with patch.object(hardware, "bindings") as adapter:
            with self.assertRaises(ValueError):
                hardware.probe("COM3", tap_right=True)
            adapter.assert_not_called()

    def test_explicit_port_required(self):
        with self.assertRaises(ValueError):
            hardware.probe()

    def test_fake_probe_does_not_tap(self):
        result = hardware.probe(fake=True)
        self.assertEqual(result["fake_commands"], [])
        self.assertTrue(result["neutral_acknowledged"])
        self.assertFalse(result["input_sent"])

    def test_fake_probe_sends_only_one_command(self):
        result = hardware.probe(fake=True, tap_right=True)
        self.assertEqual(result["fake_commands"], ["push_dpad"])
        self.assertTrue(result["input_sent"])
        self.assertTrue(result["neutral_acknowledged"])

    def test_unknown_plugin(self):
        with self.assertRaisesRegex(ValueError, "Unknown plugin"):
            main(["run", "not-installed"])


if __name__ == "__main__":
    unittest.main()
