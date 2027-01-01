"""Black-box checks against temporary projects. No credentials or network needed."""

import hashlib
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.cli = self.root / "ew"
        self.project = self.root / "new project"
        self.project.mkdir()
        self.file = self.project / "AGENTS.md"
        source = Path(__file__).resolve().parents[1]
        shutil.copy(source / "ew", self.cli)
        shutil.copy(source / "ew_github.py", self.root)
        shutil.copy(source / "ew_events.py", self.root)
        shutil.copy(source / "ew_verify.py", self.root)
        for folder in ("profiles", "templates"):
            shutil.copytree(source / folder, self.root / folder)

    def invoke(self, *args, code=0):
        result = subprocess.run([sys.executable, str(self.cli), *args], cwd=self.project,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result.stdout + result.stderr

    def test_enhanced_skills_survive_language_changes(self):
        self.invoke("init", "--profile", "rust", "--skills", "enhanced")
        self.invoke("upgrade", "--profile", "python")
        self.invoke("doctor", "--skills", "enhanced")
        for skill in ("ponytail:ponytail-review", "mattpocock-skills:tdd", "mattpocock-skills:code-review"):
            self.assertIn(skill, self.file.read_text())
        self.invoke("upgrade", "--skills", "standard")
        self.invoke("doctor", "--skills", "enhanced", code=1)
        self.assertIn("### Python", self.file.read_text())
        self.assertNotIn("ponytail:", self.file.read_text())
        self.invoke("upgrade", "--skills", "enhanced")
        self.invoke("doctor")

    def test_preview_and_new_project(self):
        preview = self.invoke("init", "--dry-run", "--profile", "rust")
        self.assertIn("### Rust", preview)
        self.assertFalse(self.file.exists())
        self.invoke("init")
        self.invoke("doctor")
        self.assertEqual(list(self.project.iterdir()), [self.file])

    def test_preserve_both_sides_and_mode(self):
        prefix = "# Local\r\nUse make check. 🛠".encode()
        self.file.write_bytes(prefix)
        self.file.chmod(0o640)
        self.invoke("init", "--profile", "rust")
        suffix = b"\r\n## More local instructions\r\n"
        self.file.write_bytes(self.file.read_bytes() + suffix)
        self.invoke("upgrade", "--profile", "python")
        data = self.file.read_bytes()
        self.assertTrue(data.startswith(prefix) and data.endswith(suffix))
        self.assertNotIn(b"\n", data.replace(b"\r\n", b""))
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o640)
        self.assertNotIn(b"### Rust", data)
        self.invoke("doctor")

    def test_profile_order_and_repeat_install(self):
        self.invoke("init", "--profile", "rust", "--profile", "research", "--profile", "rust")
        before = self.file.read_bytes()
        self.assertEqual(before.count(b"### Rust"), 1)
        self.invoke("init", code=2)
        self.invoke("upgrade", "--profile", "research", "--profile", "rust")
        self.assertEqual(before, self.file.read_bytes())

    def test_upgrade_from_new_checkout(self):
        self.invoke("init", "--profile", "terraform")
        before = self.file.read_bytes()
        core = self.root / "templates/core.md"
        core.write_text(core.read_text() + "\nNew guidance.\n")
        self.invoke("doctor", code=1)
        self.assertIn("+New guidance.", self.invoke("upgrade", "--dry-run"))
        self.assertEqual(self.file.read_bytes(), before)
        self.invoke("upgrade")
        self.invoke("doctor")
        self.assertIn("### Terraform", self.file.read_text())

    def test_issue_lifecycle_on_install_and_upgrade(self):
        self.invoke("init")
        installed = self.file.read_text()
        for term in ("SemVer", "MAJOR", "MINOR", "PATCH", "no bump", "CHANGELOG.md",
                     "<version>-<sha12>", "in-progress", "Closes #", "Awaiting review", "Ready to merge"):
            self.assertIn(term, installed)

        # A valid 0.1.0 core-only snapshot with local guidance.
        body = "## Engineering workflow\n\nOriginal instructions."
        checksum = hashlib.sha256(f"0.1.0\n-\n{body}".encode()).hexdigest()
        self.file.write_text(f"Local rules\n<!-- engineering-workflow: v0.1.0 profiles=- sha256={checksum} -->\n"
                             f"{body}\n<!-- /engineering-workflow -->\n")
        self.invoke("upgrade")
        self.assertEqual(self.file.read_text(), "Local rules\n" + installed)
        self.invoke("doctor")

    def test_refuse_corrupt_or_duplicate_block(self):
        self.invoke("init")
        data = self.file.read_text()
        for bad in [data * 2, data.replace("Engineering", "Custom"),
                    data.replace("profiles=-", "profiles=rust"), data[:-10], "Local only"]:
            with self.subTest(bad=bad[:25]):
                self.file.write_text(bad)
                self.invoke("upgrade", code=2)
                self.invoke("doctor", code=2)
                self.assertEqual(self.file.read_text(), bad)

    def test_refuse_downgrade(self):
        self.invoke("init")
        self.cli.write_text(self.cli.read_text().replace('VERSION = ', 'VERSION = "0.0.0"  # ', 1))
        self.assertIn("newer", self.invoke("upgrade", code=2))

    def test_symlink_and_override(self):
        target = self.root / "outside"
        target.write_text("untouched")
        self.file.symlink_to(target)
        self.invoke("init", code=2)
        self.assertEqual(target.read_text(), "untouched")
        self.file.unlink()
        (self.project / "AGENTS.override.md").touch()
        self.invoke("init", code=2)
        self.assertFalse(self.file.exists())

    def test_invalid_profile(self):
        self.invoke("init", "--profile", "../bad", code=2)
        self.assertFalse(self.file.exists())

    def test_explicit_target(self):
        self.invoke("init", "--path", str(self.root))
        self.assertFalse(self.file.exists())
        self.assertTrue((self.root / "AGENTS.md").exists())
