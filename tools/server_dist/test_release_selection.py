"""Exercise author-generated bootstrap metadata and operator choices offline."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from test_server import build, release, update


class ReleaseSelectionTest(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = base / "server with spaces"
        self.here = base / "bootstrap"
        self.here.mkdir()
        self.local = base / "offline"
        self.repo = "https://github.com/example/CTC/releases/"
        self.latest = self.repo + "latest/download"
        self.pin = self.here / "release.json"
        self.pin.write_text('{"tag":"v1.2.3","version":"1.2.3"}', encoding="utf-8")
        (self.here / "source.txt").write_text(self.latest + "\n", encoding="utf-8")
        self.output = self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(contextlib.redirect_stderr(io.StringIO()))
        self.enterContext(patch.object(update, "__file__", str(self.here / "update.py")))
        self.enterContext(patch.object(update, "get", side_effect=AssertionError("unexpected network")))
        self.enterContext(patch.object(update.subprocess, "run", side_effect=AssertionError("unexpected Java")))

    def invoke(self, *options):
        with patch.object(sys, "argv", ["update.py", "--target", str(self.root), *options]):
            update.main()

    def parse(self, *options):
        with patch.object(update, "run") as run:
            self.invoke(*options)
            run.assert_called_once()
            return run.call_args.args[0]

    def test_first_install_update_and_adoption(self):
        args = self.parse()
        self.assertEqual(args.source, self.repo + "download/v1.2.3")
        self.assertEqual(args.expect_version, "1.2.3")
        self.assertFalse(args.interactive or args.apply)
        for mode in [("--previous", "old.json"), ("--adopt",)]:
            args = self.parse(*mode)
            self.assertEqual(args.source, self.latest)
            self.assertIsNone(args.expect_version)
        (self.root / ".ctc").mkdir(parents=True)
        (self.root / ".ctc" / update.MANIFEST).touch()
        args = self.parse()
        self.assertEqual(args.source, self.latest)
        self.assertIsNone(args.expect_version)

    def test_explicit_sources_and_labels(self):
        self.assertEqual(self.parse("--tag", "v2+build").source, self.repo + "download/v2%2Bbuild")
        self.assertIsNone(self.parse("--tag", "v2").expect_version)
        self.assertEqual(self.parse("--latest").source, self.latest)
        self.assertIsNone(self.parse("--latest").expect_version)
        args = self.parse("--source", str(self.local), "--expect-version", "2", "--interactive")
        self.assertEqual((args.source, args.expect_version), (str(self.local), "2"))
        self.assertTrue(args.interactive)
        self.assertIsNone(self.parse("--source", str(self.local)).expect_version)
        for flags in [("--source", "x", "--tag", "v1"), ("--latest", "--tag", "v1"),
                      ("--source", "x", "--latest"), ("--interactive", "--apply")]:
            with self.assertRaises(SystemExit):
                self.parse(*flags)

    def test_invalid_pin_and_tag(self):
        for tag in ("../v2", "x/y", "v2?x", "v2#x", "", "."):
            with self.assertRaises(SystemExit):
                self.parse("--tag", tag)
        with self.assertRaises(SystemExit):
            self.parse("--expect-version", "2")
        for content in ("{}", "not json", '["v1"]', '{"tag":"..","version":"1"}'):
            self.pin.write_text(content, encoding="utf-8")
            with self.assertRaises(SystemExit):
                self.parse()
        self.assertEqual(self.parse("--source", "explicit").source, "explicit")
        self.assertFalse(self.root.exists())

    def test_no_changes_with_wrong_version(self):
        release(self.local, {"config/a.json": b"{}"}, "1.0.0")
        flags = ("--source", str(self.local), "--apply", "--expect-version")
        with self.assertRaisesRegex(SystemExit, "1.0.0"):
            self.invoke(*flags, "2.0.0")
        self.assertFalse(self.root.exists())
        self.invoke(*flags, "1.0.0")
        state = self.root / ".ctc" / update.MANIFEST
        before = state.read_bytes()
        (self.root / "config/a.json").unlink()
        with self.assertRaisesRegex(SystemExit, "1.0.0"):
            self.invoke(*flags, "2.0.0")
        self.assertEqual(state.read_bytes(), before)
        self.assertFalse((self.root / "config/a.json").exists())

    def test_banner_precedes_selection_even_on_failure(self):
        with self.assertRaises(SystemExit):
            self.invoke("--source", str(self.local))
        text = self.output.getvalue()
        for hint in ("Java 21", "Java 25", "ZGC", "-XX:+UseZGC", "user_jvm_args.txt", "8 GiB client", "6 GiB server was tested on Java 21 only"):
            self.assertIn(hint, text)

    def test_latest_cannot_silently_downgrade_preview(self):
        release(self.local, {"config/ctc.toml": b"preview"}, "1.3.0-beta.2")
        self.invoke("--source", str(self.local), "--apply")
        installed = self.root / ".ctc" / update.MANIFEST
        before = installed.read_bytes()
        old = json.loads(before)
        old["version"] = "1.2.0"
        with patch.object(update, "asset", return_value=json.dumps(old).encode()):
            with self.assertRaisesRegex(SystemExit, "Automatic downgrade blocked"):
                self.invoke("--apply")
            self.assertEqual(installed.read_bytes(), before)
            self.invoke("--tag", "v1.2.0", "--expect-version", "1.2.0", "--apply")
        self.assertEqual(json.loads(installed.read_bytes())["version"], "1.2.0")
        self.assertLess(update.release_order("1.3.0-beta.2"), update.release_order("1.3.0-beta.10"))
        self.assertLess(update.release_order("1.3.0-beta.10"), update.release_order("1.3.0"))
        self.assertEqual(update.release_order("1.3.0"), update.release_order("1.3.0+build.5"))

    def test_no_op_lists_available_launch_script(self):
        release(self.local, {"config/ctc.toml": b"test"})
        (self.root / "libraries/net/neoforged/neoforge/21.1.268").mkdir(parents=True)
        (self.root / "run.bat").write_text("stub")
        (self.root / "eula.txt").write_text("eula=false")
        self.invoke("--source", str(self.local), "--apply")
        offset = self.output.tell()
        self.invoke("--source", str(self.local))
        output = self.output.getvalue()[offset:]
        for word in ("No changes needed", "run.bat", "eula=true"):
            self.assertIn(word, output)
        self.assertNotIn("first launch", output)
        self.assertNotIn("run.sh", output)
        self.assertEqual((self.root / "eula.txt").read_text(), "eula=false")

    def test_loader_recovery_respects_files_left_behind(self):
        version = "21.1.268"
        marker = self.root / update.LOADER_PENDING
        marker.parent.mkdir(parents=True)
        marker.write_bytes(update.loader_record(self.root, version))
        self.assertIn("--install-neoforge", update.loader_recovery(self.root, version))
        (self.root / "user_jvm_args.txt").touch()
        self.assertNotIn("--install-neoforge", update.loader_recovery(self.root, version))

    def test_redirected_logs_use_utf8(self):
        release(self.local, {"config/test.toml": b"test"})
        self.root /= "\u6d4b\u8bd5 \U0001f680"
        for encoding in ("cp1252", "gbk"):
            with self.subTest(encoding=encoding), io.TextIOWrapper(io.BytesIO(), encoding=encoding) as output, \
                    io.TextIOWrapper(io.BytesIO(), encoding=encoding) as errors, \
                    contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                self.invoke("--source", str(self.local))
                with self.assertRaises(SystemExit):
                    self.invoke("--unknown-option", str(self.root))
                output.flush()
                errors.flush()
                stdout = output.buffer.getvalue().decode("utf-8")
                stderr = errors.buffer.getvalue().decode("utf-8")
                self.assertIn("Preview complete. No files written.", stdout)
                self.assertIn(str(self.root), stdout)
                self.assertIn("--unknown-option", stderr)
                self.assertIn(str(self.root), stderr)
                self.assertFalse(self.root.exists())

    def test_bootstrap_metadata(self):
        pack = self.here / "pack"
        pack.mkdir()
        (pack / "sync-manifest.json").write_text('{"excludeMods":[]}', encoding="utf-8")
        (pack / "pack.toml").write_text('version = "1.2.3"\n[versions]\nminecraft = "1.21.1"\nneoforge = "21.1.268"\n',
                                        encoding="utf-8")
        self.enterContext(patch.object(build, "mod_specs", return_value=({"config/a.json": build.describe(b"{}")}, None)))
        self.enterContext(patch.object(build, "override_paths", return_value=[]))
        for tag in (None, "v1.2.3"):
            _, output = build.build(self.here, None, {}, "example/CTC", tag)
            with zipfile.ZipFile(io.BytesIO(output["ctc-server.zip"])) as z:
                self.assertEqual(z.read("source.txt").decode().strip(), self.latest)
                if tag:
                    self.assertEqual(json.loads(z.read("release.json")), {"tag": tag, "version": "1.2.3"})
                else:
                    self.assertNotIn("release.json", z.namelist())
        for repo, tag in [(None, "v2"), ("example/CTC", "v1?x")]:
            with self.assertRaises(build.Error):
                build.build(self.here, None, {}, repo, tag)
