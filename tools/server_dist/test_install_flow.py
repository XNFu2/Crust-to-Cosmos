"""Exercise operator prompts and output with disposable releases, without Java or HTTP."""
import contextlib
import io
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_server import release, update


class InstallFlowTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = self.base / "server"
        self.source = self.base / "release"
        self.output = self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(patch.object(update, "get", side_effect=AssertionError("unexpected HTTP")))
        self.enterContext(patch.object(update.subprocess, "run", side_effect=AssertionError("unexpected process")))
        self.java = self.enterContext(patch.object(update, "java21", return_value="java"))
        self.loader = self.enterContext(patch.object(update, "install_loader", side_effect=self.fake_loader))

    def fake_loader(self, root, stage, version, java, status):
        (root / "libraries/net/neoforged/neoforge" / version).mkdir(parents=True)
        for name in ("run.bat", "run.sh"):
            (root / name).write_bytes(b"script")
        (root / update.LOADER_PENDING).unlink(missing_ok=True)

    def invoke(self, **kwargs):
        opts = dict(target=self.root, source=str(self.source), apply=False, previous=None,
                    adopt=False, install_neoforge=False)
        start = self.output.tell()
        update.run(SimpleNamespace(**(opts | kwargs)))
        return self.output.getvalue()[start:]

    def test_preview_compact_and_verbose(self):
        release(self.source, {f"mods/m{i}.jar": str(i).encode() for i in range(333)})
        brief = self.invoke()
        self.assertIn("Add 333", brief)
        self.assertIn("--install-neoforge --apply", brief)
        self.assertNotIn("Download size", brief)
        self.assertLess(len(brief.splitlines()), 20)
        self.assertEqual(self.invoke(verbose=True).count("  Add  mods/"), 333)
        self.assertFalse(self.root.exists())
        self.java.assert_not_called()

    def test_first_decline_cancels_all_then_accept_installs_both(self):
        release(self.source, {"config/ctc.toml": b"1"})
        with patch("builtins.input", return_value="") as prompt:
            first = self.invoke(interactive=True)
            prompt.assert_called_once()
            self.assertIn("Install NeoForge", prompt.call_args.args[0])
        self.assertIn("First installation", first)
        self.assertIn("No files written", first)
        self.assertFalse(self.root.exists())
        self.java.assert_not_called()
        with patch("builtins.input", return_value="Y"):
            done = self.invoke(interactive=True)
        self.assertEqual(self.loader.call_args.args[-1], "new")
        self.assertEqual((self.root / "config/ctc.toml").read_bytes(), b"1")
        for word in ("run.bat", "sh run.sh", "user_jvm_args.txt", "The first launch creates eula.txt", "eula=true"):
            self.assertIn(word, done)
        for name in ("user_jvm_args.txt", "eula.txt", "world"):
            self.assertFalse((self.root / name).exists())

    def test_interactive_resume_only_with_valid_marker(self):
        release(self.source, {"config/ctc.toml": b"1"})
        marker = self.root / update.LOADER_PENDING
        marker.parent.mkdir(parents=True)
        marker.write_bytes(update.loader_record(self.root, "21.1.268"))
        with patch("builtins.input", return_value="y"):
            done = self.invoke(interactive=True)
        self.assertIn("Resume installation", done)
        self.assertEqual(self.loader.call_args.args[-1], "retry")

    def test_existing_server_confirmation_keeps_owner_files(self):
        release(self.source, {"config/ctc.toml": b"1"})
        self.fake_loader(self.root, None, "21.1.268", None, None)
        (self.root / "run.bat").unlink()
        (self.root / "server.properties").write_bytes(b"owner")
        (self.root / "eula.txt").write_bytes(b"eula=true")
        with patch("builtins.input", return_value="n") as prompt:
            preview = self.invoke(interactive=True)
            self.assertIn("Server stopped and world fully backed up", prompt.call_args.args[0])
        self.assertIn("Adopt existing server directory", preview)
        self.assertFalse((self.root / ".ctc").exists())
        with patch("builtins.input", return_value="y"):
            done = self.invoke(interactive=True)
        self.assertIn("sh run.sh", done)
        self.assertNotIn("run.bat", done)
        self.assertNotIn("first launch", done)
        self.assertNotIn("eula=true", done)
        self.assertEqual((self.root / "eula.txt").read_bytes(), b"eula=true")
        self.assertEqual((self.root / "server.properties").read_bytes(), b"owner")
        self.java.assert_not_called()

    def test_files_only_and_noop_do_not_claim_server_ready(self):
        release(self.source, {"config/ctc.toml": b"1"})
        done = self.invoke(apply=True)
        self.assertIn("files-only install", done)
        self.assertIn("install that version manually", done)
        with patch("builtins.input", side_effect=AssertionError("unexpected prompt")):
            noop = self.invoke(interactive=True)
        self.assertIn("Already at the target version", noop)
        self.assertIn("Could not verify NeoForge", noop)
        self.assertNotIn("run.bat", done + noop)
        self.assertNotIn("eula=true", done + noop)
        self.java.assert_not_called()

    def test_update_counts_keeps_edits_and_stops_at_conflicts(self):
        files = {f"config/{name}.toml": b"1" for name in ("edit", "missing", "old", "update")}
        release(self.source, files)
        self.invoke(apply=True)
        edited = self.root / "config/edit.toml"
        edited.write_bytes(b"owner")
        (self.root / "config/missing.toml").unlink()
        del files["config/old.toml"]
        self.source = self.base / "next"
        release(self.source, files | {"config/new.toml": b"2", "config/update.toml": b"2"}, "2")
        with patch("builtins.input", return_value="n"):
            preview = self.invoke(interactive=True)
        for word in ("Update modpack", "1 -> 2", "Add 1", "Update 1", "Restore 1", "Remove 1", "Keep local edits 1"):
            self.assertIn(word, preview)
        self.assertTrue((self.root / "config/old.toml").exists())
        done = self.invoke(apply=True, verbose=True)
        self.assertIn("Keeping local edits to config/edit.toml", done)
        self.assertEqual(edited.read_bytes(), b"owner")
        self.assertEqual(next(self.root.glob(".ctc/backup-*/config/old.toml")).read_bytes(), b"1")
        self.source = self.base / "conflict"
        release(self.source, {"config/edit.toml": b"3"}, "3")
        with self.assertRaisesRegex(update.Error, "config/edit.toml"):
            self.invoke(apply=True)
        self.assertEqual(edited.read_bytes(), b"owner")

    def test_progress_is_bounded_and_failure_names_unsampled_mod(self):
        files = {f"mods/m{i:02}.jar": str(i).encode() for i in range(40)}
        release(self.source, files)
        with patch.object(update, "download_mod", side_effect=[b"0", update.Error("offline")]):
            with self.assertRaisesRegex(update.Error, "offline"):
                self.invoke(apply=True)
        self.assertIn("Could not retrieve m01.jar", self.output.getvalue())
        with patch.object(update, "download_mod", side_effect=lambda name, *_: files["mods/" + name]):
            done = self.invoke(apply=True)
            self.assertIn("Resume installation", done)
            self.assertIn("[40/40]", done)
            self.assertLessEqual(done.count("Preparing mod"), 12)
            self.root = self.base / "verbose"
            self.assertEqual(self.invoke(apply=True, verbose=True).count("Preparing mod"), 40)
