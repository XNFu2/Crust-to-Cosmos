"""Offline tests. All installs are disposable fixtures and never run Minecraft."""
import contextlib
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pack/server"))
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
    bundle = build.archive(content)
    (dest / update.OVERRIDES).write_bytes(bundle)
    m = {"format": 1, "pack": "crust_to_cosmos", "version": version,
         "minecraft": "1.21.1", "neoforge": "21.1.268", "overrides": build.describe(bundle),
         "files": {k: spec(v) if k.startswith("mods/") else build.describe(v) for k, v in files.items()}}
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
        with self.assertRaisesRegex(update.Error, "conflicts"):
            self.invoke(self.v2)
        self.assertEqual((self.root / "config/ctc.toml").read_bytes(), b"mine")
        self.assertEqual(json.loads(self.state.read_bytes())["version"], "1")
        (self.root / "mods/gone.jar").write_bytes(b"mine")
        with self.assertRaisesRegex(update.Error, "gone.jar"):
            self.invoke(self.v2)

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
        self.assertEqual(build.server_config("config/fml.toml", common), common)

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
        self.assertFalse(self.state.exists())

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
            self.assertFalse(self.state.exists())
            self.assertFalse((self.root / "mods").exists())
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

    def test_loader_zero_exit_without_start_script_is_incomplete(self):
        body = b"installer"
        self.http.side_effect = [update.digest(body).encode(), body]
        with patch.object(update, "java21", return_value="java"), patch.object(update.subprocess, "run"):
            with self.assertRaisesRegex(update.Error, "Missing NeoForge libraries or launch script"):
                self.install(self.v1, self.old, install_neoforge=True)
        self.assertTrue((self.root / update.LOADER_PENDING).exists())
        self.assertFalse(self.state.exists())

    def test_loader_java_preflight_before_download(self):
        with patch.object(update.shutil, "which", return_value=None):
            with self.assertRaisesRegex(update.Error, "Java 21"):
                self.invoke(self.v1, install_neoforge=True)
        result = SimpleNamespace(returncode=0, stdout="", stderr="")
        with patch.object(update.shutil, "which", return_value="path/to/java"), \
                patch.object(update.subprocess, "run", return_value=result) as execute:
            for version, bits in [(17, 64), (21, 32), (210, 64)]:
                result.stderr = f" java.specification.version = {version}\n sun.arch.data.model = {bits}\n"
                with self.assertRaisesRegex(update.Error, "Java 21"):
                    self.invoke(self.v1, install_neoforge=True)
            result.stderr = " java.specification.version = 21\n sun.arch.data.model = 64\n"
            self.assertEqual(update.java21(), "path/to/java")
            for call in execute.call_args_list:
                self.assertNotIn("-jar", call.args[0])
        self.http.assert_not_called()
        self.assertFalse(self.state.exists())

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
        with self.assertRaisesRegex(update.Error, "nested"):
            check_dependencies.check([jar], set())
        items["META-INF/jarjar/metadata.json"] = b'{"jars":[{"path":"META-INF/jarjar/lib.jar"}]}'
        jar.write_bytes(build.archive(items))
        script = self.base / "script.js"
        script.write_text("Java.loadClass('com.example.Foo')", encoding="utf-8")
        refs = check_dependencies.class_references([script])
        self.assertEqual(refs, {"com/example/Foo.class"})
        check_dependencies.check([jar], refs)
        with self.assertRaisesRegex(update.Error, "Missing"):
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
        with self.assertRaisesRegex(update.Error, "local"):
            build.inventory(mods, rules, [])
        with self.assertRaisesRegex(update.Error, "duplicate"):
            build.inventory(mods, rules | {"client": ["abc"]}, [])
        (mods / "abc-4.jar").write_bytes(b"jar")
        with self.assertRaisesRegex(update.Error, "duplicate"):
            build.inventory(mods, rules, ["dev*"])

    def test_deterministic_archive(self):
        a = build.archive({"b": b"2", "a": b"1"})
        self.assertEqual(a, build.archive({"a": b"1", "b": b"2"}))
        self.assertIsNone(zipfile.ZipFile(io.BytesIO(a)).testzip())

    def test_prism_hash_and_modrinth_only(self):
        mods = self.base / "mods"
        (mods / ".index").mkdir(parents=True)
        (mods / "one.jar").write_bytes(b"jar")
        (mods / ".index/one.pw.toml").write_text(
            'filename="one.jar"\n[download]\nhash-format="sha1"\nhash="' + hashlib.sha1(b"jar").hexdigest()
            + '"\n[update.curseforge]\nproject-id=42\nfile-id=123456\n', encoding="utf-8")
        rules = {"server": ["one"], "client": [], "local": {}}
        files, _ = build.mod_specs(mods, rules, [])
        self.assertEqual(files["mods/one.jar"]["curseforge"]["file"], 123456)
        files, _ = build.mod_specs(mods, rules | {"modrinthOnly": ["one"]}, [])
        self.assertNotIn("curseforge", files["mods/one.jar"])
        (mods / "one.jar").write_bytes(b"changed")
        with self.assertRaisesRegex(update.Error, "Prism"):
            build.mod_specs(mods, rules, [])

    def test_companion_name_must_match_internal_version(self):
        mods = self.base / "mods"
        mods.mkdir()
        rules = {"server": ["crust_to_cosmos"], "client": [],
                 "local": {"crust_to_cosmos": "crust_to_cosmos-*.jar"}}
        path = mods / "crust_to_cosmos-1.2.3.jar"
        descriptor = b'[[mods]]\nmodId="crust_to_cosmos"\nversion="1.2.3"\n'
        path.write_bytes(build.archive({"META-INF/neoforge.mods.toml": descriptor}))
        files, companion = build.mod_specs(mods, rules, [])
        self.assertEqual(files["mods/" + path.name]["version"], "1.2.3")
        self.assertEqual(companion, path.read_bytes())
        path.rename(mods / "crust_to_cosmos-1.2.4.jar")
        with self.assertRaisesRegex(update.Error, "internal version"):
            build.mod_specs(mods, rules, [])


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


@unittest.skipUnless(os.getenv("CTC_TEST_INSTANCE"), "set CTC_TEST_INSTANCE for a real read-only source")
class InstanceTests(unittest.TestCase):
    def test_real_inventory_packaging_and_install(self):
        """Run the actual packaged script with local files only. No server startup."""
        import subprocess
        import shutil
        instance = Path(os.environ["CTC_TEST_INSTANCE"]).resolve()
        rules = build.load_json(build.HERE / "mods.json")
        manifest, assets = build.build(instance, "0.1.0-preview", rules, None)
        with zipfile.ZipFile(io.BytesIO(assets[update.OVERRIDES])) as overrides:
            self.assertNotIn(b"drippy_early_window", overrides.read("config/fml.toml"))
        files = manifest["files"]
        self.assertTrue(any(k.startswith("config/ftbquests/quests/chapters/") for k in files))
        self.assertTrue(any(k.startswith("kubejs/data/") for k in files))
        self.assertFalse(any(k.startswith(("config/fancymenu/", "config/drippyloadingscreen/", "kubejs/assets/",
                                           "kubejs/client_scripts/", "kubejs/logs/", "kubejs/config/web_server"))
                             for k in files))
        self.assertEqual(set(rules["server"]), {s["slug"] for n, s in files.items() if n.startswith("mods/")})
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp).resolve() / "isolated-server"
            source = Path(tmp).resolve() / "release"
            source.mkdir()
            for name, data in assets.items():
                (source / name).write_bytes(data)
            with zipfile.ZipFile(source / "ctc-server.zip") as z:
                for name in ("update.py", "install.sh", "install.bat", "README.md", update.QUEST_REVIEW):
                    z.extract(name, dst)
                self.assertNotIn(b"\r", z.read("install.sh"))
                self.assertEqual(update.quest_reviews(dst / update.QUEST_REVIEW), update.quest_reviews(writebacks.TABLE))
            imports = dst / ".ctc/imports"
            imports.mkdir(parents=True)
            for name, item in files.items():
                if name.startswith("mods/") and not item.get("companion"):
                    shutil.copyfile(instance / "minecraft" / name, imports / Path(name).name)
            cmd = [sys.executable, "-B", str(dst / "update.py"), "--source", str(source), "--apply"]
            result = subprocess.run(cmd, capture_output=True, check=True)
            count = sum(name.startswith("mods/") for name in files)
            self.assertIn(f"Mods ready [{count}/{count}]  Downloaded 0  Local {count}", result.stdout.decode("utf-8"))
            for name, item in files.items():
                self.assertEqual(update.local_hash(dst / name), item["sha256"], name)
            # A second run must not fetch either the config archive or companion.
            (source / update.OVERRIDES).unlink()
            (source / update.COMPANION).unlink()
            result = subprocess.run(cmd, capture_output=True, check=True, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            self.assertIn("Already at the target version", result.stdout.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
