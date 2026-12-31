"""Exercise author-generated bootstrap metadata and operator choices offline."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_update import build, release, update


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

    def test_pending_prefers_installed_record_over_bootstrap_pin(self):
        marker = self.root / update.LOADER_PENDING
        marker.parent.mkdir(parents=True)
        marker.write_bytes(update.loader_record(self.root, "21.1.268"))
        (marker.parent / update.MANIFEST).touch()
        self.assertEqual(self.parse().source, str(marker.parent))
        self.assertEqual(self.parse("--latest").source, self.latest)
        self.assertEqual(self.parse("--source", str(self.local)).source, str(self.local))

    def test_bootstrap_metadata(self):
        local = build.scripts("1.2.3")
        self.assertEqual(set(local), {"install.bat", "install.sh", "update.py", "README.md", "quest-writebacks.json"})
        for tag in (None, "v1.2.3"):
            scripts = build.scripts("1.2.3", "example/CTC", tag)
            self.assertEqual(scripts["source.txt"].decode().strip(), self.latest)
            if tag:
                self.assertEqual(json.loads(scripts["release.json"]), {"tag": tag, "version": "1.2.3"})
            else:
                self.assertNotIn("release.json", scripts)
        for repo, tag in [(None, "v2"), ("example/CTC", "v1?x"), ("example/../repo", None)]:
            with self.assertRaises(ValueError):
                build.scripts("1.2.3", repo, tag)

    def test_qq_local_and_configured_zip_source(self):
        self.pin.unlink()
        source = self.here / "source.txt"
        source.unlink()
        release(self.local, {"config/a.json": b"one"}, "0.2.0-beta.1")
        for p in self.local.iterdir():
            (self.here / p.name).write_bytes(p.read_bytes())
        self.invoke("--apply")
        self.assertIn("Bundled manifest", self.output.getvalue())
        other = self.local.parent / "new"
        release(other, {"config/a.json": b"two"}, "0.2.0-beta.2")
        package = self.local.parent / "Beta 2.zip"
        package.write_bytes(build.archive({p.name: p.read_bytes() for p in other.iterdir()}
                                          | {"update.py": b"raise AssertionError()"}))
        self.invoke("--source", str(package))
        self.assertEqual((self.root / "config/a.json").read_bytes(), b"one")
        source.write_text(str(package), "utf-8")
        self.invoke("--apply")
        self.assertEqual((self.root / "config/a.json").read_bytes(), b"two")
        source.unlink()
        with self.assertRaisesRegex(SystemExit, "Automatic downgrade blocked"):
            self.invoke("--apply")
        self.assertEqual((self.root / "config/a.json").read_bytes(), b"two")

    def test_upgrade_to_unnumbered_beta(self):
        release(self.local, {"config/a.json": b"one"}, "0.2.0-beta.2")
        self.invoke("--source", str(self.local), "--apply")
        new = self.local.parent / "new"
        release(new, {"config/a.json": b"two"}, "0.3.0-beta")
        self.invoke("--source", str(new), "--apply")
        saved = json.loads((self.root / ".ctc" / update.MANIFEST).read_bytes())
        self.assertEqual(saved["version"], "0.3.0-beta")
        self.assertEqual((self.root / update.RECEIVER).read_bytes(), b"receiver")
        self.assertEqual((self.root / update.ADAPTER).read_bytes(), b"adapter")

    def test_incomplete_beta_source_cannot_remove_pair(self):
        manifest = release(self.local, {"config/a.json": b"one"}, "0.2.0-beta.1")
        self.invoke("--source", str(self.local), "--apply")
        for missing in ((update.RECEIVER,), (update.ADAPTER,)):
            files = {k: v for k, v in manifest["files"].items() if k not in missing}
            changed = manifest | {"files": files, "version": "0.3.0-beta"}
            (self.local / update.MANIFEST).write_text(json.dumps(changed), "utf-8")
            with self.subTest(missing=missing), self.assertRaisesRegex(SystemExit, "receiver"):
                self.invoke("--source", str(self.local), "--apply")
            self.assertEqual((self.root / update.RECEIVER).read_bytes(), b"receiver")
            self.assertEqual((self.root / update.ADAPTER).read_bytes(), b"adapter")
            self.assertEqual(json.loads((self.root / ".ctc" / update.MANIFEST).read_bytes()), manifest)

    def test_clean_beta_removes_bridge_pair_with_backup(self):
        release(self.local, {"config/a.json": b"one"}, "0.2.0-beta.2")
        self.invoke("--source", str(self.local), "--apply")
        before_backups = set((self.root / ".ctc").glob("backup-*"))
        clean = self.local.parent / "clean"
        clean.mkdir()
        bundle = build.archive({"config/a.json": b"two"})
        (clean / update.OVERRIDES).write_bytes(bundle)
        clean_manifest = {
            "format": 1, "pack": "crust_to_cosmos", "version": "0.3.0-beta",
            "minecraft": "1.21.1", "neoforge": "21.1.268", "overrides": build.describe(bundle),
            "files": {"config/a.json": build.describe(b"two")},
        }
        (clean / update.MANIFEST).write_text(json.dumps(clean_manifest), "utf-8")
        self.invoke("--source", str(clean), "--apply")
        self.assertFalse((self.root / update.RECEIVER).exists())
        self.assertFalse((self.root / update.ADAPTER).exists())
        new_backups = set((self.root / ".ctc").glob("backup-*")) - before_backups
        self.assertEqual(len(new_backups), 1)
        backup = next(iter(new_backups))
        self.assertEqual((backup / update.RECEIVER).read_bytes(), b"receiver")
        self.assertEqual((backup / update.ADAPTER).read_bytes(), b"adapter")
        self.assertEqual(json.loads((self.root / ".ctc" / update.MANIFEST).read_bytes())["version"], "0.3.0-beta")

    def test_conflicting_generated_yaml(self):
        name = "config/servercore/optimizations.yml"
        release(self.local, {"config/a.json": b"old"}, "0.2.0-beta.1")
        self.invoke("--source", str(self.local), "--apply")
        existing = self.root / name
        existing.parent.mkdir()
        existing.write_bytes(b"owner")
        old = (self.root / ".ctc" / update.MANIFEST).read_bytes()
        other = self.local.parent / "new"
        release(other, {"config/a.json": b"new", name: b"new"}, "0.2.0-beta.2")
        # Unmanaged takeover still blocks on conflicting generated YAML.
        state = self.root / ".ctc" / update.MANIFEST
        state.unlink()
        with self.assertRaisesRegex(SystemExit, "optimizations.yml"):
            self.invoke("--source", str(other), "--previous", str(self.local / update.MANIFEST), "--apply")
        self.assertEqual(existing.read_bytes(), b"owner")
        self.assertEqual((self.root / "config/a.json").read_bytes(), b"old")
        # Managed upgrade with --keep-local keeps generated YAML while updating other files.
        state.write_bytes(old)
        self.invoke("--source", str(other), "--keep-local", "--apply")
        self.assertEqual(json.loads(state.read_bytes())["version"], "0.2.0-beta.2")
        self.assertEqual(existing.read_bytes(), b"owner")
        self.assertEqual((self.root / "config/a.json").read_bytes(), b"new")
        # Managed upgrade without --keep-local backs up and replaces local file.
        state.write_bytes(old)
        (self.root / "config/a.json").write_bytes(b"old")
        self.invoke("--source", str(other), "--apply")
        self.assertEqual(json.loads(state.read_bytes())["version"], "0.2.0-beta.2")
        self.assertEqual(existing.read_bytes(), b"new")
        self.assertEqual(next((self.root / ".ctc").glob("backup-*/" + name)).read_bytes(), b"owner")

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
        for hint in ("Java 21", "user_jvm_args.txt", "Server installer and updater"):
            self.assertIn(hint, text)

    def test_latest_cannot_silently_downgrade_preview(self):
        release(self.local, {"config/ctc.toml": b"preview"}, "1.3.0-beta.2")
        self.invoke("--source", str(self.local), "--apply")
        installed = self.root / ".ctc" / update.MANIFEST
        before = installed.read_bytes()
        old = json.loads(before)
        old["version"] = "1.2.0"
        del old["files"][update.RECEIVER], old["files"][update.ADAPTER]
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


if __name__ == "__main__":
    unittest.main(buffer=True)
