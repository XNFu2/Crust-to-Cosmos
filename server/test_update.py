"""Offline tests. All installs are disposable fixtures and never run Minecraft."""
import contextlib
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

import build
import check_dependencies
import import_quest_writebacks as writebacks
import update


def spec(data, file_id=10144002):
    return dict(build.describe(data), sha1=hashlib.sha1(data).hexdigest(),
                curseforge={"project": 123, "file": file_id})


def release(dest, files, version="1"):
    dest.mkdir()
    content = {k: v for k, v in files.items() if not k.startswith("mods/")}
    if version.endswith("-beta") or "-beta." in version:
        content.update({update.RECEIVER: b"receiver", update.ADAPTER: b"adapter"})
    bundle = build.archive(content)
    (dest / update.OVERRIDES).write_bytes(bundle)
    m = {"format": 1, "pack": "crust_to_cosmos", "version": version,
         "minecraft": "1.21.1", "neoforge": "21.1.268", "overrides": build.describe(bundle),
         "files": {k: spec(v) if k.startswith("mods/") else build.describe(v) for k, v in files.items()}}
    if version.endswith("-beta") or "-beta." in version:
        m["files"][update.RECEIVER] = dict(build.describe(b"receiver"), archive=True,
                                          sha1=hashlib.sha1(b"receiver").hexdigest())
        m["files"][update.ADAPTER] = build.describe(b"adapter")
    (dest / update.MANIFEST).write_text(json.dumps(m), encoding="utf-8")
    return m


class ServerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.base = Path(temp.name).resolve()
        self.root = self.base / "server"
        self.v1, self.v2 = self.base / "v1", self.base / "v2"
        self.old = {"mods/a1.jar": b"A", "mods/b.jar": b"B", "mods/gone.jar": b"G",
                    "config/ctc.toml": b"v1", "kubejs/data/a.json": b"{}"}
        self.new = {"mods/a2.jar": b"AA", "mods/b.jar": b"B", "mods/c.jar": b"C",
                    "config/ctc.toml": b"v2", "kubejs/data/a.json": b"{}"}
        release(self.v1, self.old)
        release(self.v2, self.new, "2")
        self.state = self.root / ".ctc" / update.MANIFEST
        self.http = self.enterContext(patch.object(update, "get", side_effect=AssertionError("unexpected HTTP")))

    def invoke(self, version, **kwargs):
        opts = dict(apply=True, target=self.root, source=str(version), previous=None,
                    adopt=False, install_neoforge=False)
        update.run(SimpleNamespace(**(opts | kwargs)))

    def install(self, version, files, **kwargs):
        with patch.object(update, "download_mod", side_effect=lambda n, *_: files["mods/" + n]) as mod:
            self.invoke(version, **kwargs)
            return sorted(call.args[0] for call in mod.call_args_list)

    def test_incremental_and_preserve_owner_files(self):
        self.invoke(self.v1, apply=False)
        self.assertFalse(self.root.exists())
        self.assertEqual(self.install(self.v1, self.old), ["a1.jar", "b.jar", "gone.jar"])
        owner = ["mods/extra.jar", "world/level.dat", "server.properties", "ops.json", "config/local.toml"]
        for name in owner:
            (self.root / name).parent.mkdir(exist_ok=True)
            (self.root / name).write_bytes(b"custom")
        self.assertEqual(self.install(self.v2, self.new), ["a2.jar", "c.jar"])
        for name in owner:
            self.assertEqual((self.root / name).read_bytes(), b"custom")
        for name in self.old.keys() - self.new.keys():
            self.assertFalse((self.root / name).exists())
        for name, data in self.new.items():
            self.assertEqual((self.root / name).read_bytes(), data)
        self.assertEqual(next(self.state.parent.glob("backup-*/mods/gone.jar")).read_bytes(), b"G")
        (self.v2 / update.OVERRIDES).unlink()
        self.invoke(self.v2)
        (self.root / "mods/b.jar").unlink()
        self.assertEqual(self.install(self.v2, self.new), ["b.jar"])

    def test_config_only_change_never_downloads_mods(self):
        self.install(self.v1, self.old)
        v = self.base / "config"
        release(v, self.old | {"config/ctc.toml": b"v3"}, "3")
        self.invoke(v)
        self.assertEqual((self.root / "config/ctc.toml").read_bytes(), b"v3")

    def test_managed_upgrade_backs_up_local_changes_for_any_version_pair(self):
        a = "config/servercore/optimizations.yml"
        b = "config/pneumaticcraft-common.toml"
        c = update.QUEST_PREFIX + "data.snbt"
        keep_file = "config/local.toml"
        for src_ver, dst_ver in (("0.2.0-beta.1", "0.3.1-beta"), ("0.4.0-beta", "0.5.0-beta")):
            with self.subTest(src=src_ver, dst=dst_ver):
                root = self.base / f"srv-{src_ver}"
                first = self.base / f"rel-{src_ver}"
                second = self.base / f"rel-{dst_ver}"
                release(first, {c: b"old data", keep_file: b"same"}, src_ver)
                release(second, {a: b"new sc", b: b"new pnc", c: b"new data", keep_file: b"same"}, dst_ver)
                self.invoke(first, target=root)
                for path, content in ((a, b"mod sc"), (b, b"mod pnc"), (c, b"ftbq data"), (keep_file, b"owner")):
                    (root / path).parent.mkdir(parents=True, exist_ok=True)
                    (root / path).write_bytes(content)
                with contextlib.redirect_stdout(io.StringIO()) as preview:
                    self.invoke(second, target=root, apply=False)
                for path in (a, b, c):
                    self.assertIn(f"{path} (backup & replace)", preview.getvalue())
                self.assertIn(update.KEEP_LIST, preview.getvalue())
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.invoke(second, target=root)
                self.assertIn("Backed up 3 modified local file(s)", out.getvalue())
                self.assertEqual((root / keep_file).read_bytes(), b"owner")
                for path, want in ((a, b"new sc"), (b, b"new pnc"), (c, b"new data")):
                    self.assertEqual((root / path).read_bytes(), want)
                for path, backed in ((a, b"mod sc"), (b, b"mod pnc"), (c, b"ftbq data")):
                    self.assertEqual(next((root / ".ctc").glob("backup-*/" + path)).read_bytes(), backed)
                with contextlib.redirect_stdout(io.StringIO()) as rerun:
                    self.invoke(second, target=root, apply=False)
                self.assertIn("Already at the target version", rerun.getvalue())

    def test_keep_list_and_unmanaged_conflicts(self):
        a = "config/servercore/optimizations.yml"
        b = "config/pneumaticcraft-common.toml"
        first, second = self.base / "first", self.base / "second"
        release(first, {a: b"old sc", b: b"old pnc"}, "0.2.0-beta.1")
        release(second, {a: b"new sc", b: b"new pnc"}, "0.3.1-beta")
        self.invoke(first)
        (self.root / a).write_bytes(b"custom sc")
        (self.root / b).write_bytes(b"custom pnc")
        (self.root / update.KEEP_LIST).write_text(
            "# keep my servercore\n\n.\\config\\servercore\\optimizations.yml\nmods/foo.jar\n",
            encoding="utf-8",
        )
        # Unmanaged adopt / previous must still reject conflicts.
        with self.assertRaisesRegex(update.Error, "conflicts"):
            self.invoke(second, adopt=True)
        self.state.unlink()
        with self.assertRaisesRegex(update.Error, "conflicts"):
            self.invoke(second, previous=first / update.MANIFEST)
        self.state.write_bytes((first / update.MANIFEST).read_bytes())

        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.invoke(second)
        self.assertIn("Ignoring .ctc/keep.txt entry 'mods/foo.jar'", out.getvalue())
        self.assertEqual((self.root / a).read_bytes(), b"custom sc")
        self.assertEqual((self.root / b).read_bytes(), b"new pnc")
        self.assertEqual(next(self.state.parent.glob("backup-*/" + b)).read_bytes(), b"custom pnc")

        # Tampering with a file during preparation still aborts safely.
        (self.root / b).write_bytes(b"custom pnc")
        release(second := self.base / "third", {a: b"new sc 2", b: b"new pnc 2"}, "0.3.2-beta")
        prepare = update.prepare

        def edit_during_download(*args, **kwargs):
            prepare(*args, **kwargs)
            (self.root / b).write_bytes(b"changed mid-run")

        with patch.object(update, "prepare", side_effect=edit_during_download):
            with self.assertRaisesRegex(update.Error, "Local file changed"):
                self.invoke(second)
        self.assertEqual((self.root / b).read_bytes(), b"changed mid-run")

    def test_keep_local_shortcut_and_flag(self):
        a = "config/servercore/optimizations.yml"
        b = "config/clean.toml"
        first, second, third = self.base / "first", self.base / "second", self.base / "third"
        release(first, {a: b"old sc", b: b"old clean"}, "0.2.0-beta.1")
        release(second, {a: b"new sc", b: b"new clean"}, "0.3.1-beta")
        release(third, {a: b"newer sc", b: b"newer clean"}, "0.3.2-beta")
        self.invoke(first)
        (self.root / a).write_bytes(b"custom sc")

        with patch("builtins.input", return_value="k"):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.invoke(second, apply=False, interactive=True)
        self.assertIn("Keeping 1 local differing config/kubejs file(s)", out.getvalue())
        self.assertEqual((self.root / a).read_bytes(), b"custom sc")
        self.assertEqual((self.root / b).read_bytes(), b"new clean")

        (self.root / b).write_bytes(b"custom clean")
        self.invoke(third, keep_local=True)
        self.assertEqual((self.root / a).read_bytes(), b"custom sc")
        self.assertEqual((self.root / b).read_bytes(), b"custom clean")
        with contextlib.redirect_stdout(io.StringIO()) as rerun:
            self.invoke(third, apply=False)
        self.assertIn("Already at the target version", rerun.getvalue())

    def test_reviewed_quests_unchanged_update_and_remove_with_backups(self):
        a = update.QUEST_PREFIX + "chapters/a.snbt"
        b = update.QUEST_PREFIX + "chapters/b.snbt"
        previous = self.base / "previous"
        target = self.base / "target"
        canonical = b'{ title: "one" }\n'
        saved = b'{title:"one"}\r\n'
        release(previous, {a: canonical, b: canonical})
        release(target, {a: b'{title:"two"}\n'}, "2")
        self.invoke(previous)
        for name in (a, b):
            (self.root / name).write_bytes(saved)
        rows = {(name, update.digest(canonical), update.digest(saved)) for name in (a, b)}
        with patch.object(update, "quest_reviews", return_value=rows):
            self.invoke(previous)
            self.assertEqual((self.root / a).read_bytes(), saved)
            self.invoke(target, apply=False)
            self.assertEqual((self.root / b).read_bytes(), saved)
            self.invoke(target)
            self.assertEqual((self.root / a).read_bytes(), b'{title:"two"}\n')
            self.assertFalse((self.root / b).exists())
            for name in (a, b):
                backup = next(self.state.parent.glob("backup-*/" + name))
                self.assertEqual(backup.read_bytes(), saved)
            self.invoke(target)

    def test_quest_review_never_matches_other_path_old_content_or_owner_edit(self):
        name = update.QUEST_PREFIX + "chapters/a.snbt"
        other = update.QUEST_PREFIX + "chapters/b.snbt"
        reviewed = {(name, update.digest(b"one"), update.digest(b"saved"))}
        for path, old, actual in [(other, b"one", b"saved"), (name, b"different", b"saved"),
                                  (name, b"one", b"saved "), (name, b"one", b"saved\n")]:
            with self.subTest(path=path, actual=actual):
                file = self.root / path
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(actual)
                before = {path: build.describe(old)}
                self.assertEqual(update.plan(self.root, before, before, reviewed=reviewed), ([], []))
                for target in [{path: build.describe(b"two")}, {}]:
                    with self.assertRaisesRegex(update.Error, "conflicts"):
                        update.plan(self.root, before, target, reviewed=reviewed)
                self.assertEqual(file.read_bytes(), actual)

    def test_review_import_requires_exact_approval_and_known_quest_path(self):
        path = update.QUEST_PREFIX + "chapters/a.snbt"
        previous = self.base / "previous"
        release(previous, {path: b"one"})
        snap = self.base / "reviewed"
        file = snap / "chapters/a.snbt"
        file.parent.mkdir(parents=True)
        file.write_bytes(b"saved")
        rows = writebacks.collect(previous / update.MANIFEST, snap)
        approval = update.digest(writebacks.encode(rows))
        table = self.base / "approved.json"
        file.write_bytes(b"new edit")
        changed = writebacks.collect(previous / update.MANIFEST, snap)
        with self.assertRaisesRegex(update.Error, "approve"):
            writebacks.import_batch(changed, table, approval)
        self.assertFalse(table.exists())
        self.assertEqual(writebacks.import_batch(rows, table, approval), 1)
        self.assertEqual(writebacks.import_batch(rows, table, approval), 0)
        self.assertEqual(update.quest_reviews(table), rows)
        (snap / "untracked.snbt").write_bytes(b"untracked")
        with self.assertRaisesRegex(update.Error, "unregistered"):
            writebacks.collect(previous / update.MANIFEST, snap)
        table.write_bytes(writebacks.encode({("config/other.snbt", update.digest(b"one"), update.digest(b"new"))}))
        with self.assertRaisesRegex(update.Error, "Invalid quest writeback review entry"):
            update.quest_reviews(table)

    def test_renamed_managed_jar_is_reused_by_digest(self):
        self.install(self.v1, self.old)
        files = self.old.copy()
        files["mods/renamed.jar"] = files.pop("mods/a1.jar")
        target = self.base / "renamed"
        release(target, files, "3")
        self.invoke(target)
        self.http.assert_not_called()
        self.assertFalse((self.root / "mods/a1.jar").exists())
        self.assertEqual((self.root / "mods/renamed.jar").read_bytes(), b"A")

    def test_conflict_preserves_edits_and_state(self):
        self.install(self.v1, self.old)
        (self.root / "config/ctc.toml").write_bytes(b"mine")
        self.invoke(self.v1)
        # Unmanaged takeover still blocks on local conflicts.
        saved_state = self.state.read_bytes()
        self.state.unlink()
        with self.assertRaisesRegex(update.Error, "conflicts"):
            self.invoke(self.v2, previous=self.v1 / update.MANIFEST)
        self.assertEqual((self.root / "config/ctc.toml").read_bytes(), b"mine")
        (self.root / "mods/gone.jar").write_bytes(b"mine")
        with self.assertRaisesRegex(update.Error, "gone.jar"):
            self.invoke(self.v2, previous=self.v1 / update.MANIFEST)
        # Managed upgrade backs up both modified local files and updates cleanly.
        self.state.write_bytes(saved_state)
        self.install(self.v2, self.new)
        self.assertEqual((self.root / "config/ctc.toml").read_bytes(), b"v2")
        self.assertFalse((self.root / "mods/gone.jar").exists())
        self.assertEqual(next(self.state.parent.glob("backup-*/config/ctc.toml")).read_bytes(), b"mine")
        self.assertEqual(next(self.state.parent.glob("backup-*/mods/gone.jar")).read_bytes(), b"mine")

    def test_takeover(self):
        self.install(self.v1, self.old)
        self.state.unlink()
        with self.assertRaisesRegex(update.Error, "previous"):
            self.invoke(self.v2)
        self.install(self.v2, self.new, previous=self.v1 / update.MANIFEST)
        self.assertFalse((self.root / "mods/a1.jar").exists())
        self.state.unlink()
        (self.root / "mods/extra.jar").write_bytes(b"extra")
        self.invoke(self.v2, adopt=True)
        self.assertTrue((self.root / "mods/extra.jar").exists())

    def test_retry_reuses_verified_file_after_network_failure(self):
        self.install(self.v1, self.old)
        previous = self.state.read_bytes()
        def fetch(name, *_):
            if name == "c.jar":
                raise update.Error("offline")
            return b"AA"

        with patch.object(update, "download_mod", side_effect=fetch):
            with self.assertRaisesRegex(update.Error, "offline"):
                self.invoke(self.v2)
        self.assertEqual(previous, self.state.read_bytes())
        for path, data in self.old.items():
            self.assertEqual((self.root / path).read_bytes(), data)
        imports = self.state.parent / "imports"
        imports.mkdir()
        (imports / "a2.jar").write_bytes(b"stale manual copy")
        self.assertEqual(self.install(self.v2, self.new), ["c.jar"])

    def test_changes_during_download_never_overwrite_install_record(self):
        self.install(self.v1, self.old)
        prepare = update.prepare

        def change(*args):
            prepare(*args)
            self.state.write_bytes(b"owner change")

        with patch.object(update, "prepare", change), self.assertRaisesRegex(update.Error, "installation record"):
            self.install(self.v2, self.new)
        self.assertEqual(self.state.read_bytes(), b"owner change")
        for name, data in self.old.items():
            self.assertEqual((self.root / name).read_bytes(), data)

    def test_missing_or_modified_staged_file_rolls_back(self):
        self.install(self.v1, self.old)
        prepare = update.prepare
        for damage in ("missing", "corrupt"):
            def change(root, stage, *args):
                prepare(root, stage, *args)
                path = stage / "mods/c.jar"
                if damage == "missing":
                    path.unlink()
                else:
                    path.write_bytes(b"?")

            with patch.object(update, "prepare", change), self.assertRaisesRegex(update.Error, "staged file"):
                self.install(self.v2, self.new)
            self.assertEqual(json.loads(self.state.read_bytes())["version"], "1")
            for name, data in self.old.items():
                self.assertEqual((self.root / name).read_bytes(), data)
            self.assertFalse((self.root / "mods/a2.jar").exists())

    def test_late_local_change_rolls_back_without_overwriting_edit(self):
        self.install(self.v1, self.old)
        apply_files = update.apply_files

        def change(*args):
            (self.root / "mods/c.jar").write_bytes(b"added by owner")
            apply_files(*args)

        with patch.object(update, "apply_files", change), self.assertRaisesRegex(update.Error, "changed"):
            self.install(self.v2, self.new)
        self.assertEqual((self.root / "mods/c.jar").read_bytes(), b"added by owner")
        for name, data in self.old.items():
            self.assertEqual((self.root / name).read_bytes(), data)

    def test_write_failure_rolls_back(self):
        self.install(self.v1, self.old)
        original = Path.replace

        def fail_on_manifest(path, dest):
            if dest == self.state and "stage-" in str(path):
                raise OSError("blocked")
            return original(path, dest)

        with patch.object(Path, "replace", fail_on_manifest):
            with self.assertRaisesRegex(OSError, "blocked"):
                self.install(self.v2, self.new)
        self.assertEqual(json.loads(self.state.read_bytes())["version"], "1")
        for name, data in self.old.items():
            self.assertEqual((self.root / name).read_bytes(), data)
        self.assertFalse((self.root / "mods/a2.jar").exists())

    def test_bad_zip_and_lock(self):
        (self.v1 / update.OVERRIDES).write_bytes(b"broken")
        with self.assertRaisesRegex(update.Error, "SHA"):
            self.invoke(self.v1)
        self.assertFalse(self.state.exists())
        (self.root / ".ctc/updating").mkdir()
        with self.assertRaisesRegex(update.Error, "Update lock"):
            self.invoke(self.v2)

    def test_release_switch_during_update_rejects_mixed_attachments(self):
        self.install(self.v1, self.old)
        before = self.state.read_bytes()
        self.http.side_effect = [(self.v2 / update.MANIFEST).read_bytes(),
                                 (self.v1 / update.OVERRIDES).read_bytes()]
        with self.assertRaisesRegex(update.Error, "SHA-256"):
            self.invoke("https://github.com/XNFu2/Crust-to-Cosmos/releases/latest/download")
        self.assertEqual(self.state.read_bytes(), before)
        for name, data in self.old.items():
            self.assertEqual((self.root / name).read_bytes(), data)

    def test_server_loader_config_excludes_drippy_and_preserves_overrides(self):
        common = b'disableConfigWatcher = false\r\ndependencyOverrides = { test = ["+foo"] }\r\n'
        data = b'earlyWindowProvider = "drippy_early_window" # client\r\n' + common
        expected = data.replace(b"drippy_early_window", b"fmlearlywindow")
        self.assertEqual(build.server_config("config/fml.toml", data), expected)
        self.assertEqual(build.server_config("config/fml.toml", expected), expected)
        self.assertEqual(build.server_config("config/other.toml", data), data)
        with self.assertRaisesRegex(ValueError, "early window provider"):
            build.server_config("config/fml.toml", common)

    def test_invalid_paths_and_case_collision(self):
        for name in ["world/a", "mods/../a.jar", "config/../world", "mods/z:1.jar",
                     "config/a\\b", "kubejs/.git/data", "/config/a", "mods/aux.jar"]:
            with self.assertRaises(update.Error):
                update.check_path(name)
        with self.assertRaisesRegex(update.Error, "differ only in case"):
            update.plan(self.root, {"mods/A.jar": {}}, {"mods/a.jar": {}})

    def test_primary_only(self):
        self.http.side_effect = [b"xx"]
        self.assertEqual(update.download_mod("a b+.jar", spec(b"xx"), ""), b"xx")
        self.assertEqual(self.http.call_args.args[0], "https://edge.forgecdn.net/files/10144/2/a%20b%2B.jar")
        self.assertEqual(self.http.call_count, 1)

    def test_fallback_exact_hash_after_error_or_bad_cdn(self):
        item = spec(b"ok")
        url = "https://cdn.modrinth.com/data/project/m.jar"
        api = json.dumps({"files": [{"hashes": {"sha1": "wrong"}, "url": "ignore"},
                                    {"hashes": {"sha1": item["sha1"]}, "url": url}]}).encode()
        for failure in (update.Error("403"), b"xx"):
            self.http.reset_mock()
            self.http.side_effect = [failure, api, b"ok"]
            self.assertEqual(update.download_mod("m.jar", item, ""), b"ok")
            self.assertIn(item["sha1"], self.http.call_args_list[1].args[0])
            self.assertEqual(self.http.call_args.args[0], url)
        self.http.side_effect = [update.Error("401"), api, b"xx"]
        with self.assertRaisesRegex(update.Error, "SHA-256"):
            update.download_mod("m.jar", item, "")
        del item["curseforge"]
        self.http.side_effect = [b'{"files": []}']
        with self.assertRaisesRegex(update.Error, "no file with the same hash"):
            update.download_mod("m.jar", item, "")

    def test_loader_bad_checksum_never_runs(self):
        self.http.side_effect = [b"bad", b"installer"]
        with patch.object(update.subprocess, "run") as execute:
            with self.assertRaisesRegex(update.Error, "NeoForge"):
                update.install_loader(self.root, self.base, "21.1.268", "java", "new")
            execute.assert_not_called()
            self.assertFalse((self.root / update.LOADER_PENDING).exists())

    def test_java_system_proxy_default_and_protocol_precedence(self):
        system = ["-Djava.net.useSystemProxies=true"]
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(update.java_proxy_options(), system)
        with patch.dict(os.environ, {"https_proxy": "http://proxy.example/", "ALL_PROXY": "127.0.0.1:7879"},
                        clear=True):
            self.assertEqual(update.java_proxy_options(), system + [
                "-Dhttp.proxyHost=127.0.0.1", "-Dhttp.proxyPort=7879",
                "-Dhttps.proxyHost=proxy.example", "-Dhttps.proxyPort=80"])

    def test_java_proxy_exclusions(self):
        with patch.dict(os.environ, {"HTTPS_PROXY": "http://[::1]:8080",
                                    "NO_PROXY": "localhost,.example.org,127.0.0.1,::1"}, clear=True):
            options = update.java_proxy_options()
            self.assertIn("-Dhttps.proxyHost=::1", options)
            self.assertIn("-Dhttp.nonProxyHosts=localhost|*.localhost|example.org|*.example.org|"
                          "127.0.0.1|*.127.0.0.1|[::1]", options)
            os.environ["NO_PROXY"] = "*"
            self.assertIn("-Dhttp.nonProxyHosts=*", update.java_proxy_options())
            os.environ["NO_PROXY"] = "example.org:8000"
            with self.assertRaisesRegex(update.Error, "NO_PROXY"):
                update.java_proxy_options()

    def test_java_proxy_never_echoes_invalid_values_or_credentials(self):
        fake_auth = "user:private"
        for url in (f"http://{fake_auth}@proxy.example:8080", "https://private", "socks5://private:9000",
                    "http://private:99999", "http://[private", "http://private/?query"):
            with self.subTest(url=url), patch.dict(os.environ, {"HTTPS_PROXY": url}, clear=True), \
                    contextlib.redirect_stdout(io.StringIO()) as log:
                self.assertEqual(update.java_proxy_options(), ["-Djava.net.useSystemProxies=true"])
                self.assertIn("Warning", log.getvalue())
                self.assertNotIn("private", log.getvalue())

    def test_interrupted_java_releases_lock_and_preserves_resume_marker(self):
        body = b"installer"
        self.http.side_effect = [update.digest(body).encode(), body]
        with patch.object(update, "java21", return_value="java"), \
                patch.object(update.subprocess, "run", side_effect=KeyboardInterrupt), \
                self.assertRaisesRegex(update.Error, "interrupted.*retry"):
            self.install(self.v1, self.old, install_neoforge=True)
        self.assertFalse((self.root / ".ctc/updating").exists())
        self.assertEqual(update.loader_status(self.root, "21.1.268"), "retry")
        self.assertTrue(self.state.exists())

    def test_own_failed_loader_retries_reusing_downloads(self):
        marker = self.root / update.LOADER_PENDING
        libraries = self.root / "libraries"
        body = b"installer"
        self.http.side_effect = [update.digest(body).encode(), body] * 2
        calls = []

        def installer(cmd, cwd, check):
            self.assertEqual(cwd, self.root)
            self.assertTrue(check)
            expected = ["java", "-Djava.net.useSystemProxies=true"]
            if calls:
                expected.extend(["-Dhttp.proxyHost=127.0.0.1", "-Dhttp.proxyPort=7879",
                                 "-Dhttps.proxyHost=127.0.0.1", "-Dhttps.proxyPort=7879"])
            self.assertEqual(cmd[:-2], expected + ["-jar"])
            self.assertEqual(cmd[-1], "--installServer")
            self.assertEqual(Path(cmd[-2]).read_bytes(), body)
            self.assertNotIn(b"127.0.0.1", marker.read_bytes())
            self.assertNotIn(str(self.root).encode(), marker.read_bytes())
            calls.append(cmd)
            if len(calls) == 1:
                libraries.mkdir()
                (libraries / "downloaded").write_bytes(b"keep")
                raise update.subprocess.CalledProcessError(1, cmd)
            self.assertEqual((libraries / "downloaded").read_bytes(), b"keep")
            (libraries / "net/neoforged/neoforge/21.1.268").mkdir(parents=True)
            (self.root / "run.bat").write_bytes(b"script")

        with patch.object(update, "java21", return_value="java"), \
                patch.object(update.subprocess, "run", installer), \
                patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(update.Error, "retry"):
                self.install(self.v1, self.old, install_neoforge=True)
            self.assertTrue(marker.exists())
            self.assertTrue(self.state.exists())
            self.assertEqual((self.root / "mods/a1.jar").read_bytes(), b"A")
            self.assertFalse((self.root / ".ctc/updating").exists())
            with self.assertRaisesRegex(update.Error, "installation is incomplete"):
                self.invoke(self.v1)
            os.environ.update(dict.fromkeys(("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"), "http://127.0.0.1:7879"))
            self.assertEqual(self.install(self.v1, self.old, install_neoforge=True), [])
        self.assertEqual(len(calls), 2)
        self.assertFalse(marker.exists())
        self.assertTrue(self.state.exists())

    def test_loader_retry_rejects_other_directory_version_and_owner_files(self):
        marker = self.root / update.LOADER_PENDING
        marker.parent.mkdir(parents=True)
        (self.root / "libraries").mkdir()
        with patch.object(update, "java21", side_effect=AssertionError("must not start Java")):
            with self.assertRaisesRegex(update.Error, "installation marker"):
                self.invoke(self.v1, install_neoforge=True)
            for data in [b"broken", update.loader_record(self.base, "21.1.268"),
                         update.loader_record(self.root, "21.1.267")]:
                marker.write_bytes(data)
                with self.assertRaisesRegex(update.Error, "marker does not match this directory or version"):
                    self.invoke(self.v1, install_neoforge=True)
            marker.write_bytes(update.loader_record(self.root, "21.1.268"))
            for name in ["server.properties", "run.sh", "user_jvm_args.txt", "eula.txt"]:
                owner = self.root / name
                owner.write_bytes(b"owner")
                with self.assertRaisesRegex(update.Error, "Existing server files"):
                    self.invoke(self.v1, install_neoforge=True)
                self.assertEqual(owner.read_bytes(), b"owner")
                owner.unlink()
            (self.root / "libraries/net/neoforged/neoforge/21.1.267").mkdir(parents=True)
            with self.assertRaisesRegex(update.Error, "Another NeoForge"):
                self.invoke(self.v1, install_neoforge=True)
        self.http.assert_not_called()
        self.assertTrue(marker.exists())
        self.assertFalse(self.state.exists())

    def test_pending_rejects_owner_changes_and_other_releases(self):
        with patch.object(update.shutil, "which", return_value=None), self.assertRaisesRegex(update.Error, "retained"):
            self.install(self.v1, self.old, install_neoforge=True)
        marker = self.root / update.LOADER_PENDING
        marker.write_text(json.dumps(json.loads(marker.read_bytes()), sort_keys=True, separators=(",", ":")))
        with patch.object(update, "java21", side_effect=AssertionError("unexpected Java")):
            with self.assertRaisesRegex(update.Error, "original release"):
                self.invoke(self.v2, install_neoforge=True)
            for name in ("mods/new.jar", "config/new.toml", "run.sh", "world", "custom/level.dat",
                         "config/ctc.toml", "mods/a1.jar", "kubejs/data/a.json"):
                path = self.root / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(b"owner")
                with self.assertRaises(update.Error):
                    self.invoke(self.v1, install_neoforge=True)
                self.assertEqual(path.read_bytes(), b"owner")
                if name in self.old:
                    path.write_bytes(self.old[name])
                else:
                    path.unlink()
        self.assertEqual(update.loader_status(self.root, "21.1.268"), "retry")

    def test_network_errors_keep_state_and_hide_proxy(self):
        self.http.side_effect = [TimeoutError("user:secret@proxy"), b"checksum", OSError("secret")]
        with patch.object(update, "java21", return_value="java"):
            for phase in ("checksum", "installer JAR"):
                with self.assertRaisesRegex(update.Error, f"retained.*{phase}.*maven.neoforged.net.*retry") as err:
                    self.install(self.v1, self.old, install_neoforge=True)
                self.assertNotIn("secret", str(err.exception))
                self.assertTrue(self.state.is_file())
                self.assertEqual((self.root / "mods/a1.jar").read_bytes(), b"A")
        self.assertEqual(len(list(self.state.parent.glob("backup-*"))), 1)

    def test_tunnel_error_reports_only_the_status_code(self):
        failure = update.urllib.error.URLError(OSError("Tunnel connection failed: 403 private details"))
        with patch.object(update.urllib.request, "urlopen", side_effect=failure) as request:
            with self.assertRaisesRegex(update.Error, "Proxy rejected tunnel.*403") as err:
                update.request("https://example.org/", 256, None, False)
            self.assertNotIsInstance(err.exception, update.TransportError)
            self.assertNotIn("private", str(err.exception))
            request.assert_called_once()

    def test_empty_launch_script_blocks_success_and_automatic_retry(self):
        body = b"installer"
        self.http.side_effect = [update.digest(body).encode(), body]

        def incomplete(*args, **kwargs):
            (self.root / "libraries/net/neoforged/neoforge/21.1.268").mkdir(parents=True)
            (self.root / "run.sh").touch()

        with patch.object(update, "java21", return_value="java"), patch.object(
                update.subprocess, "run", side_effect=incomplete):
            with self.assertRaisesRegex(update.Error, "Missing NeoForge") as failure:
                self.install(self.v1, self.old, install_neoforge=True)
            self.assertNotIn("--install-neoforge", str(failure.exception))
            with self.assertRaisesRegex(update.Error, "Existing server files"):
                self.invoke(self.v1, install_neoforge=True)
        self.assertTrue(self.state.is_file())
        self.assertTrue((self.root / update.LOADER_PENDING).is_file())

    def test_loader_zero_exit_without_start_script_is_incomplete(self):
        body = b"installer"
        self.http.side_effect = [update.digest(body).encode(), body]
        with patch.object(update, "java21", return_value="java"), patch.object(update.subprocess, "run"):
            with self.assertRaisesRegex(update.Error, "Missing NeoForge libraries or launch script"):
                self.install(self.v1, self.old, install_neoforge=True)
        self.assertTrue((self.root / update.LOADER_PENDING).exists())
        self.assertTrue(self.state.exists())

    def test_loader_java_check_after_commit(self):
        with patch.object(update.shutil, "which", return_value=None):
            with self.assertRaisesRegex(update.Error, "Java 21"):
                self.install(self.v1, self.old, install_neoforge=True)
        result = SimpleNamespace(returncode=0, stdout="", stderr="")
        with patch.object(update.shutil, "which", return_value="path/to/java"), \
                patch.object(update.subprocess, "run", return_value=result) as execute:
            for version, bits in [(17, 64), (21, 32), (20, 64)]:
                result.stderr = f" java.specification.version = {version}\n sun.arch.data.model = {bits}\n"
                with self.assertRaisesRegex(update.Error, "Java 21"):
                    self.invoke(self.v1, install_neoforge=True)
            result.stderr = " java.specification.version = 21\n sun.arch.data.model = 64\n"
            self.assertEqual(update.java21(), "path/to/java")
            result.stderr = " java.specification.version = 25\n sun.arch.data.model = 64\n"
            self.assertEqual(update.java21(), "path/to/java")
            for call in execute.call_args_list:
                self.assertNotIn("-jar", call.args[0])
        self.http.assert_not_called()
        self.assertTrue(self.state.exists())

    def test_partial_loader_is_not_treated_as_installed(self):
        (self.root / "libraries/net/neoforged/neoforge/21.1.268").mkdir(parents=True)
        with self.assertRaisesRegex(update.Error, "launch script"):
            self.invoke(self.v1, install_neoforge=True)
        self.http.assert_not_called()
        self.assertFalse(self.state.exists())
        (self.root / "run.sh").write_bytes(b"owner script")
        with patch.object(update, "java21") as java:
            self.install(self.v1, self.old, install_neoforge=True)
            java.assert_not_called()
        self.assertEqual((self.root / "run.sh").read_bytes(), b"owner script")

    def test_dependency_check_includes_nested_mod_and_skips_client(self):
        meta = b'''[[mods]]
modId="example"
[[dependencies.example]]
modId="nested"
[[dependencies.example]]
modId="ui"
side="CLIENT"
'''
        path = "META-INF/neoforge.mods.toml"
        nested = build.archive({path: b'[[mods]]\nmodId="nested"', "com/example/Foo.class": b""})
        jar = self.base / "example.jar"
        items = {path: meta, "META-INF/jarjar/lib.jar": nested}
        jar.write_bytes(build.archive(items))
        with self.assertRaisesRegex(ValueError, "nested"):
            check_dependencies.check([jar], set())
        items["META-INF/jarjar/metadata.json"] = b'{"jars":[{"path":"META-INF/jarjar/lib.jar"}]}'
        jar.write_bytes(build.archive(items))
        script = self.base / "script.js"
        script.write_text("Java.loadClass('com.example.Foo')", encoding="utf-8")
        refs = check_dependencies.class_references([script])
        self.assertEqual(refs, {"com/example/Foo.class"})
        check_dependencies.check([jar], refs)
        with self.assertRaisesRegex(ValueError, "Missing"):
            check_dependencies.check([jar], {"Missing.class"})

    def test_local_import(self):
        imports = self.root / ".ctc/imports"
        imports.mkdir(parents=True)
        for name, body in self.old.items():
            if name.startswith("mods/"):
                (imports / Path(name).name).write_bytes(body)
        self.invoke(self.v1)
        self.http.assert_not_called()

    def test_disjoint_lists_and_new_jar_detection(self):
        mods = self.base / "mods"
        mods.mkdir()
        rules = {"server": ["abc"], "client": ["menu"], "local": {"abc": "abc-*.jar", "menu": "menu.jar"}}
        for name in ("abc-3.jar", "menu.jar", "dev.jar"):
            (mods / name).write_bytes(b"jar")
        self.assertEqual(list(build.inventory(mods, rules, ["dev*"])), ["abc"])
        with self.assertRaisesRegex(ValueError, "local"):
            build.inventory(mods, rules, [])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            build.inventory(mods, rules | {"client": ["abc"]}, [])
        (mods / "abc-4.jar").write_bytes(b"jar")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            build.inventory(mods, rules, ["dev*"])

    def test_deterministic_archive(self):
        a = build.archive({"b": b"2", "a": b"1"})
        self.assertEqual(a, build.archive({"a": b"1", "b": b"2"}))
        self.assertIsNone(zipfile.ZipFile(io.BytesIO(a)).testzip())


class TransportTests(unittest.TestCase):
    @patch.object(update.time, "sleep")
    def test_limited_http_retry(self, sleep):
        url = "https://example.org/"
        for code, seconds, attempts in [(429, 3, 2), (503, 1, 2), (429, 60, 1), (403, 1, 1)]:
            sleep.reset_mock()
            error = update.urllib.error.HTTPError(url, code, "HTTP", {"Retry-After": str(seconds)}, None)
            with patch.object(update.urllib.request, "urlopen", side_effect=error) as request:
                with self.assertRaisesRegex(update.Error, str(code)):
                    update.get(url, 10)
            self.assertEqual(request.call_count, attempts)
            if attempts == 2:
                sleep.assert_called_once_with(seconds)
            else:
                sleep.assert_not_called()

    @patch.object(update.time, "sleep")
    def test_transient_retry(self, sleep):
        with patch.object(update, "request", side_effect=[update.TransportError("timeout"), b"ok"]):
            self.assertEqual(update.get("https://example.org/", 2), b"ok")
        sleep.assert_called_once()

    def test_incomplete_http(self):
        with patch.object(update.urllib.request, "urlopen", side_effect=http.client.IncompleteRead(b"a", 2)):
            with self.assertRaises(update.Error):
                update.get("https://example.org/", 100)


if __name__ == "__main__":
    unittest.main(buffer=True)
