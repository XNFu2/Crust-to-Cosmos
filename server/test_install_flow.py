"""Exercise operator prompts and output with disposable releases, without Java or HTTP."""
import contextlib
import io
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_update import release, update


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
        self.assertEqual(self.loader.call_args.args[-1], "retry")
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

    def test_interrupted_after_java_requires_correct_platform_and_version(self):
        release(self.source, {"config/ctc.toml": b"1"})
        self.java.side_effect = update.Error("no java")
        with self.assertRaisesRegex(update.Error, "retained"):
            self.invoke(install_neoforge=True, apply=True)
        self.java.reset_mock()
        marker = self.root / update.LOADER_PENDING
        script, args = ("run.bat", "win_args.txt") if update.os.name == "nt" else ("run.sh", "unix_args.txt")
        rel = f"libraries/net/neoforged/neoforge/21.1.268/{args}"
        path = self.root / rel
        path.parent.mkdir(parents=True)
        (self.root / script).write_text("java @user_jvm_args.txt @" + rel + " nogui", encoding="utf-8")
        (self.root / "user_jvm_args.txt").write_bytes(b"owner settings")
        params = "--launchTarget forgeserver\n--fml.mcVersion 1.21.1\n--fml.neoForgeVersion "
        path.write_text(params + "21.1.260", encoding="utf-8")
        with self.assertRaisesRegex(update.Error, "Existing server files"):
            self.invoke(install_neoforge=True, apply=True)
        self.assertTrue(marker.exists())
        path.write_text(params + "21.1.268", encoding="utf-8")
        self.assertIn("Only the pending marker", self.invoke())
        self.assertTrue(marker.exists())
        self.assertIn("No files downloaded", self.invoke(install_neoforge=True, apply=True))
        self.assertFalse(marker.exists())
        self.assertEqual((self.root / "user_jvm_args.txt").read_bytes(), b"owner settings")
        self.loader.assert_not_called()
        self.java.assert_not_called()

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
        # Unmanaged directory still blocks on conflicting local file.
        state = self.root / ".ctc" / update.MANIFEST
        saved_state = state.read_bytes()
        state.unlink()
        with self.assertRaisesRegex(update.Error, "config/edit.toml"):
            self.invoke(apply=True, previous=self.base / "next" / update.MANIFEST)
        self.assertEqual(edited.read_bytes(), b"owner")
        # Managed upgrade backs up local differing file and updates cleanly.
        state.write_bytes(saved_state)
        self.invoke(apply=True)
        self.assertEqual(edited.read_bytes(), b"3")
        self.assertEqual(next(self.root.glob(".ctc/backup-*/config/edit.toml")).read_bytes(), b"owner")

    def test_progress_only_counts_finished_mods_and_reuses_cache(self):
        files = {f"mods/m{i:02}.jar": str(i).encode() for i in range(40)}
        release(self.source, files)
        def first(name, *_):
            if name != "m00.jar":
                raise update.Error("offline")
            return b"0"

        with patch.object(update, "download_mod", side_effect=first):
            with self.assertRaisesRegex(update.Error, "offline"):
                self.invoke(apply=True)
        self.assertIn("m01.jar", self.output.getvalue())
        self.assertIn("Mods ready [1/40]  Downloaded 1  Local 0", self.output.getvalue())
        self.assertNotIn("[2/40]", self.output.getvalue())
        with patch.object(update, "download_mod", side_effect=lambda name, *_: files["mods/" + name]):
            done = self.invoke(apply=True, threads=1)
            self.assertIn("Resume installation", done)
            self.assertEqual([line.split("  Active")[0] for line in done.splitlines() if line.startswith("Mods ready")],
                             ["Mods ready [0/40]  Downloaded 0  Local 0"] +
                             [f"Mods ready [{i}/40]  Downloaded {i-1}  Local 1" for i in range(1, 41)])
            self.root = self.base / "verbose"
            done = self.invoke(apply=True, verbose=True)
            self.assertIn("Mods ready [40/40]  Downloaded 40  Local 0", done)
            self.assertIn("m39.jar", done)

    def test_terminal_progress_in_place_and_before_next_request(self):
        release(self.source, {"mods/a.jar": b"A", "mods/b.jar": b"B"})

        def download(name, *_):
            ready = 0 if name == "a.jar" else 1
            self.assertIn(f"[{ready}/2]", self.output.getvalue())
            self.assertFalse(self.output.getvalue().endswith("\r"))
            return name[0].upper().encode()

        with patch.object(self.output, "isatty", return_value=True), patch.object(self.output, "flush") as flush, \
                patch.object(update, "download_mod", side_effect=download):
            done = self.invoke(apply=True, threads=1)
            self.assertGreaterEqual(flush.call_count, 3)
        self.assertIn("[2/2]", done)
        self.assertIn("Active 0  Failed 0", done)
        self.assertGreaterEqual(done.count("\r"), 2)

    def test_single_download_redirected(self):
        release(self.source, {"mods/a.jar": b"A", "config/a.toml": b"a"})
        with patch.object(update, "download_mod", return_value=b"A"):
            done = self.invoke(apply=True)
        self.assertIn("To write      1 mod and 1 config and script file (", done)
        self.assertIn("Preparing 1 mod with one download at a time.", done)
        self.assertNotIn("\r", done)
        self.assertNotIn("\x1b", done)

    @unittest.skipUnless(update.os.name == "nt", "Win32 console API")
    def test_windows_cursor_restored_on_exit(self):
        import ctypes
        import msvcrt

        for visible in (True, False):
            for error in (None, update.Error, KeyboardInterrupt, RuntimeError):
                changes = []

                def read_cursor(handle, info):
                    info._obj.size = 25
                    info._obj.visible = visible
                    return True

                def write_cursor(handle, info):
                    changes.append((info._obj.size, bool(info._obj.visible)))
                    return True

                console = ctypes.windll.kernel32
                check = self.assertRaises(error) if error else contextlib.nullcontext()
                with self.subTest(visible=visible, error=error), patch.object(self.output, "fileno", return_value=1), \
                        patch.object(msvcrt, "get_osfhandle", return_value=5), \
                        patch.object(console, "GetConsoleCursorInfo", side_effect=read_cursor), \
                        patch.object(console, "SetConsoleCursorInfo", side_effect=write_cursor), check:
                    with update.progress_cursor(True):
                        self.assertEqual(changes, [(25, False)] if visible else [])
                        if error:
                            raise error("test")
                self.assertEqual(changes, [(25, False), (25, True)] if visible else [])

    def test_bad_import_does_not_advance_progress(self):
        release(self.source, {"mods/a.jar": b"A"})
        manual = self.root / ".ctc/imports/a.jar"
        manual.parent.mkdir(parents=True)
        manual.write_bytes(b"wrong")
        with self.assertRaisesRegex(update.Error, "Hash mismatch"):
            self.invoke(apply=True)
        self.assertNotIn("[1/1]", self.output.getvalue())

    def test_companion_counts_as_download_only_for_remote_source(self):
        name = "mods/ctc.jar"
        spec = {"size": 3, "sha256": update.digest(b"jar"), "companion": True}
        for source, counts in ((str(self.source), "Downloaded 0  Local 1"),
                               ("https://example.org/release", "Downloaded 1  Local 0")):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as temp, \
                    patch.object(update, "download_mod", return_value=b"jar"):
                root = Path(temp).resolve()
                stage = root / ".ctc/stage"
                stage.mkdir(parents=True)
                update.prepare(root, stage, source, {"files": {name: spec}}, [name], {})
                self.assertIn(f"Mods ready [1/1]  {counts}", self.output.getvalue())
