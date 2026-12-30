"""Exercise the offline Markdown gate using temporary manuscript sources."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RENDER = Path(__file__).resolve().parents[1] / ".github/checks/render_manuscript.py"


class ManuscriptManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.base = self.root / "docs/manuscript"
        self.base.mkdir(parents=True)
        self.out = self.root / "render"
        self.manifest = self.out / "render_manifest.json"
        (self.base / "README.md").write_text("Guide", encoding="utf-8")
        (self.base / "references.bib").write_text("@book{one, title={One}}\n", encoding="utf-8")
        (self.base / "first.md").write_text("# First\n", encoding="utf-8")
        (self.base / "config.yaml").write_text(
            'paper:\n  title: Example\n  version: "1.0.0"\nauthors:\n  - name: Author\n'
            "files:\n  - first.md\n",
            encoding="utf-8",
        )
        self.run_gate("--formats", "md")
        self.run_gate("--check")

    def run_gate(self, *args: str, expected: int = 0) -> str:
        result = subprocess.run(
            [sys.executable, "-S", str(RENDER), "--root", str(self.root), "--output-dir", str(self.out), *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def test_changed_input_or_missing_digest_fails(self) -> None:
        original = self.manifest.read_bytes()
        for key, name in (("config", "config.yaml"), ("bibliography", "references.bib")):
            with self.subTest(key=key):
                failure = f"[FAIL] manuscript.render.{key}"
                source = self.base / name
                content = source.read_bytes()
                source.write_bytes(content + b"\n")
                self.assertIn(failure, self.run_gate("--check", expected=1))
                source.write_bytes(content)
                data = json.loads(original)
                del data[key]
                self.manifest.write_text(json.dumps(data), encoding="utf-8")
                self.assertIn(failure, self.run_gate("--check", expected=1))
                self.manifest.write_bytes(original)
        self.run_gate("--check")

    def test_added_section_requires_new_render(self) -> None:
        (self.base / "second.md").write_text("# Second\n", encoding="utf-8")
        with (self.base / "config.yaml").open("a", encoding="utf-8") as config:
            config.write("  - second.md\n")
        output = self.run_gate("--check", expected=1)
        self.assertIn("[FAIL] manuscript.render.config", output)
        self.assertIn("[FAIL] manuscript.render.sources: second.md", output)
        self.run_gate("--formats", "md")
        self.run_gate("--check")

    def test_source_keys_must_exactly_match_config(self) -> None:
        data = json.loads(self.manifest.read_bytes())
        digest = data["sources"]["first.md"]
        (self.base / "extra.md").write_bytes((self.base / "first.md").read_bytes())
        for sources in ({}, None, [], {"first.md": digest, "extra.md": digest}):
            with self.subTest(sources=sources):
                data["sources"] = sources
                self.manifest.write_text(json.dumps(data), encoding="utf-8")
                output = self.run_gate("--check", expected=1)
                self.assertIn("[FAIL] manuscript.render.sources", output)
                self.assertIn("[PASS] manuscript.render.config", output)
