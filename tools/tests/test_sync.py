"""Tests for tools/sync_framework.py. Offline: they build a small framework repo and client repo in a temporary folder."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sync_framework as sf  # noqa: E402

MANIFEST = {"name": "fw", "version": "9.9.9", "owned": ["bin/snow", "tools/**", "SETUP.md"], "exclude": ["tools/dev/", "__pycache__", ".pyc"],
            "merge_lines": [".gitignore"], "client_owned": ["CLAUDE.md"], "required_tables": ["sp_page", "sys_hub_flow"]}


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")


def run(*args):
    out = io.StringIO()
    with redirect_stdout(out):
        code = sf.main(list(args))
    return code, out.getvalue()


class Sync(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src, self.dst = Path(self.tmp.name) / "fw", Path(self.tmp.name) / "client"
        write(self.src, "framework.manifest.json", json.dumps(MANIFEST))
        write(self.src, "bin/snow", "snow v1\n")
        write(self.src, "tools/a.py", "a v1\n")
        write(self.src, "tools/dev/clone.py", "client specific\n")
        write(self.src, "tools/__pycache__/a.pyc", "junk")
        write(self.src, "SETUP.md", "setup v1\n")
        write(self.src, ".gitignore", ".env\n\n# SnowVibe tools\n.snow/runs/\n*.pyc\n")
        write(self.src, "CLAUDE.md", "framework claude\n")
        write(self.dst, "CLAUDE.md", "client claude\n")
        write(self.dst, ".gitignore", ".env\nmy-own-line\n")
        write(self.dst, ".snow/allowlist.txt", "sp_page\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_dry_run_writes_nothing(self):
        code, out = run("--source", str(self.src), "--target", str(self.dst))
        self.assertEqual(code, 0)
        self.assertIn("NEW       bin/snow", out)
        self.assertIn("Dry run", out)
        self.assertFalse((self.dst / "bin" / "snow").exists())
        self.assertFalse((self.dst / ".snowvibe-version").exists())

    def test_apply_copies_owned_files_only(self):
        run("--source", str(self.src), "--target", str(self.dst), "--apply")
        self.assertEqual((self.dst / "bin/snow").read_text(), "snow v1\n")
        self.assertEqual((self.dst / "tools/a.py").read_text(), "a v1\n")
        self.assertFalse((self.dst / "tools/dev/clone.py").exists(), "excluded paths must not be copied")
        self.assertFalse((self.dst / "tools/__pycache__").exists())
        self.assertEqual((self.dst / "CLAUDE.md").read_text(), "client claude\n", "client-owned files are never touched")
        state = json.loads((self.dst / ".snowvibe-version").read_text())
        self.assertEqual(state["version"], "9.9.9")
        self.assertIn("bin/snow", state["files"])

    def test_merge_keeps_client_lines_and_adds_missing(self):
        run("--source", str(self.src), "--target", str(self.dst), "--apply")
        text = (self.dst / ".gitignore").read_text()
        self.assertIn("my-own-line", text)
        self.assertIn("# SnowVibe tools", text)
        self.assertIn(".snow/runs/", text)
        self.assertEqual(text.count(".env"), 1, "an existing line is not duplicated")

    def test_second_run_changes_nothing(self):
        run("--source", str(self.src), "--target", str(self.dst), "--apply")
        before = (self.dst / ".gitignore").read_text()
        code, out = run("--source", str(self.src), "--target", str(self.dst), "--apply")
        self.assertEqual(code, 0)
        self.assertNotIn("NEW ", out)
        self.assertNotIn("MERGE", out)
        self.assertEqual((self.dst / ".gitignore").read_text(), before)

    def test_framework_update_flows_through(self):
        run("--source", str(self.src), "--target", str(self.dst), "--apply")
        write(self.src, "tools/a.py", "a v2\n")
        code, out = run("--source", str(self.src), "--target", str(self.dst), "--apply")
        self.assertIn("UPDATE    tools/a.py", out)
        self.assertEqual((self.dst / "tools/a.py").read_text(), "a v2\n")

    def test_local_edit_is_a_conflict_and_is_kept(self):
        run("--source", str(self.src), "--target", str(self.dst), "--apply")
        write(self.dst, "tools/a.py", "a edited by a person\n")
        write(self.src, "tools/a.py", "a v2\n")
        code, out = run("--source", str(self.src), "--target", str(self.dst), "--apply")
        self.assertEqual(code, 2)
        self.assertIn("CONFLICT  tools/a.py", out)
        self.assertEqual((self.dst / "tools/a.py").read_text(), "a edited by a person\n")
        code, out = run("--source", str(self.src), "--target", str(self.dst), "--apply", "--force")
        self.assertEqual((self.dst / "tools/a.py").read_text(), "a v2\n")

    def test_first_sync_of_a_different_file_needs_force(self):
        write(self.dst, "SETUP.md", "an older setup\n")
        code, out = run("--source", str(self.src), "--target", str(self.dst), "--apply")
        self.assertIn("DIFFERS   SETUP.md", out)
        self.assertEqual((self.dst / "SETUP.md").read_text(), "an older setup\n")

    def test_allowlist_is_reported_never_edited(self):
        code, out = run("--source", str(self.src), "--target", str(self.dst), "--apply")
        self.assertIn("sys_hub_flow", out)
        self.assertEqual((self.dst / ".snow/allowlist.txt").read_text(), "sp_page\n")

    def test_file_removed_from_framework_is_reported_not_deleted(self):
        run("--source", str(self.src), "--target", str(self.dst), "--apply")
        (self.src / "tools/a.py").unlink()
        code, out = run("--source", str(self.src), "--target", str(self.dst))
        self.assertIn("GONE      tools/a.py", out)
        self.assertTrue((self.dst / "tools/a.py").exists())

    def test_crlf_in_the_client_is_not_a_difference(self):
        run("--source", str(self.src), "--target", str(self.dst), "--apply")
        p = self.dst / "tools/a.py"
        p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
        code, out = run("--source", str(self.src), "--target", str(self.dst))
        self.assertIn("already up to date", out)
        self.assertNotIn("CONFLICT", out)


if __name__ == "__main__":
    unittest.main()
