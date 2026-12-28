"""Static validation tests for Omarchy Quattro marketplace standards and Qt 6.12 safety."""

from __future__ import annotations

import json
from pathlib import Path
import re
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent


class PluginStaticValidationTest(unittest.TestCase):
    def test_manifest_schema(self) -> None:
        manifest_path = REPO_ROOT / "manifest.json"
        self.assertTrue(manifest_path.is_file(), "manifest.json must exist at repo root")
        data = json.loads(manifest_path.read_text(encoding="utf-8"))

        self.assertEqual(data.get("schemaVersion"), 1)
        self.assertEqual(data.get("id"), "sumoward.display-modes")
        self.assertEqual(data.get("author"), "sumoward")
        self.assertTrue(data.get("name"))
        self.assertRegex(data.get("version", ""), r"\A\d+\.\d+\.\d+\Z")
        self.assertTrue(data.get("description"))
        self.assertIn("bar-widget", data.get("kinds", []))

        entry_points = data.get("entryPoints", {})
        bar_entry = entry_points.get("barWidget")
        self.assertTrue(bar_entry, "entryPoints.barWidget must be set")
        self.assertTrue((REPO_ROOT / bar_entry).is_file(), f"{bar_entry} must exist")

        bar_widget = data.get("barWidget", {})
        for field in ("displayName", "category", "defaultSection"):
            self.assertTrue(bar_widget.get(field), f"barWidget.{field} must be non-empty")

    def test_qml_qt612_commons_qualification_and_security(self) -> None:
        qml_files = sorted(REPO_ROOT.glob("*.qml"))
        self.assertGreaterEqual(len(qml_files), 2, "Expected DisplayModes.qml and DisplayModesOverlay.qml")

        unqualified_singleton = re.compile(r"(?<!Commons\.)\b(Color|Theme|Config)\.")
        shell_exec_pattern = re.compile(r"""["'](?:sh|bash)["']\s*,\s*["']-c["']""")

        for qml_path in qml_files:
            content = qml_path.read_text(encoding="utf-8")
            self.assertIn(
                "import qs.Commons as Commons",
                content,
                f"{qml_path.name} must import qs.Commons as Commons for Qt 6.12 compatibility",
            )
            self.assertIsNone(
                unqualified_singleton.search(content),
                f"{qml_path.name} contains unqualified Color./Theme./Config. reference",
            )
            self.assertIsNone(
                shell_exec_pattern.search(content),
                f"{qml_path.name} must pass argv arrays to Process, never sh -c",
            )

    def test_cli_security_baseline(self) -> None:
        cli_text = (REPO_ROOT / "omarchy-display-modes").read_text(encoding="utf-8")
        for forbidden in ("shell=True", "os.system(", "eval(", "exec("):
            self.assertNotIn(forbidden, cli_text, f"CLI must not use {forbidden}")

    def test_preview_license_and_readme(self) -> None:
        preview = REPO_ROOT / "preview.png"
        self.assertTrue(preview.is_file(), "preview.png must exist at repo root")
        raw = preview.read_bytes()
        self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"), "preview.png must be a valid PNG")
        self.assertLess(len(raw), 2 * 1024 * 1024, "preview.png must be < 2 MB")

        license_text = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", license_text)
        self.assertIn("2026", license_text)

        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("![Preview](preview.png)", readme)
        self.assertIn("omarchy plugin add https://github.com/sumoward/omarchy-display-modes", readme)
        self.assertIn("omarchy plugin remove sumoward.display-modes", readme)


if __name__ == "__main__":
    unittest.main()
