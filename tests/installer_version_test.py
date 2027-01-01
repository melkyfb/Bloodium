#!/usr/bin/env python3
"""Version mapping must preserve upgrade order and reject unsafe input."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("installer_version", Path(__file__).resolve().parents[1] / "scripts/installer-version.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class TestVersions(unittest.TestCase):
    def test_alpha_and_stable(self):
        self.assertEqual(module.convert("v0.1.0-alpha.5"), {
            "deb": "0.1.0~alpha.5", "rpm-version": "0.1.0",
            "rpm-release": "0.alpha.5", "msi": "0.1.5",
        })
        self.assertEqual(module.convert("v0.1.0")["msi"], "0.1.999")
        self.assertEqual(module.convert("v0.1.1-alpha.0")["msi"], "0.1.1000")

    def test_bad_versions(self):
        for text in ("v0.1", "v0.1.0-alpha.999", "v0.1.0-alpha.01",
                     "v256.0.0", "v0.0.66", "v0.1.0-alpha.5\n", "v0.1.0;rm"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                module.convert(text)


if __name__ == "__main__":
    unittest.main()
