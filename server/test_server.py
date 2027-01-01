import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import build


class PlainServer(unittest.TestCase):
    def test_default_server_properties_version_sync(self):
        data = (b"motd=Crust-to-Cosmos-0.3.1-beta-Server\r\n"
                b"online-mode=true\r\nallow-flight=true\r\n")
        self.assertEqual(
            build.server_default_properties(data, "0.3.2-beta"),
            b"motd=Crust-to-Cosmos-0.3.2-beta-Server\r\nonline-mode=true\r\nallow-flight=true\r\n")
        custom = b"motd=My Server\nonline-mode=true\n"
        self.assertEqual(build.server_default_properties(custom, "0.3.2-beta"), custom)

    def test_beta(self):
        self.assertEqual(build.beta_files("1.0.0", None), {})
        with self.assertRaises(ValueError):
            build.beta_files("1.0.0", Path("kit.zip"))
        for version in ("1.0.0-beta.1", "0.3.0-beta"):
            with self.subTest(version=version):
                self.assertEqual(build.beta_files(version, None), {})
        with tempfile.TemporaryDirectory(dir=build.HERE) as root:
            kit = Path(root) / "kit.zip"
            with zipfile.ZipFile(kit, "w") as z:
                z.writestr("server/" + build.RECEIVER, b"wrong")
            with self.assertRaises(ValueError):
                build.beta_files("1.0.0-beta.1", kit)

    def test_fml(self):
        original = b'earlyWindowProvider = "drippy_early_window"\nother = true\n'
        expected = original.replace(b"drippy_early_window", b"fmlearlywindow")
        self.assertEqual(build.server_config("config/fml.toml", original), expected)
        self.assertEqual(build.server_config("config/fml.toml", expected), expected)
        self.assertEqual(build.server_config("config/other.toml", original), original)

    def test_shared(self):
        with tempfile.TemporaryDirectory(dir=build.HERE) as root:
            mc = Path(root)
            common = {"config/servercore/optimizations.yml", "kubejs/server_scripts/a.js",
                      "kubejs/startup_scripts/b.js", "kubejs/config/common.json", "kubejs/data/a.json"}
            for name in common | {"config/servercore/other.yml", "config/fancymenu/test.json",
                                  "kubejs/data/backup.zip", "kubejs/client_scripts/test.js"}:
                path = mc / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            sync = {"configInclude": ["servercore/**", "fancymenu/**"], "configExclude": []}
            found = {p.relative_to(mc).as_posix() for p in build.override_paths(mc, sync)}
            self.assertEqual(found, common)

    def test_zip(self):
        with tempfile.TemporaryDirectory(dir=build.HERE) as root:
            output = Path(root) / "Server.zip"
            files = {"mods/a.jar": b"jar", "config/b.toml": b"b=true"}
            build.write_zip(output, files)
            with self.assertRaises(FileExistsError):
                build.write_zip(output, {})
            with zipfile.ZipFile(output) as z:
                self.assertEqual({n: z.read(n) for n in z.namelist()}, files)

    def test_distribution_and_modrinth_rules(self):
        data = b"example"
        cf = {"project-id": 101, "file-id": 4567}
        meta = {"download": {"hash-format": "sha256", "hash": hashlib.sha256(data).hexdigest()},
                "update": {"curseforge": cf}}
        spec = build.mod_spec("example", "example.jar", data, meta, {})
        self.assertEqual(spec["curseforge"], {"project": 101, "file": 4567})
        for rules in ({"modrinthOnly": ["example"]}, {}):
            if not rules:
                cf["allowModDistribution"] = False
            spec = build.mod_spec("example", "example.jar", data, meta, rules)
            self.assertNotIn("curseforge", spec)
            self.assertEqual(spec["sha1"], hashlib.sha1(data).hexdigest())
        with self.assertRaisesRegex(ValueError, "metadata"):
            build.mod_spec("example", "example.jar", b"wrong", meta, {})

    def test_companion_and_stable_assets(self):
        descriptor = b'[[mods]]\nmodId="crust_to_cosmos"\nversion="1.2.3"\n'
        data = build.archive({"META-INF/neoforge.mods.toml": descriptor})
        filename = "crust_to_cosmos-1.2.3.jar"
        with self.assertRaisesRegex(ValueError, "internal version"):
            build.mod_spec("crust_to_cosmos", "crust_to_cosmos-1.0.jar", data, {}, {})
        spec = build.mod_spec("crust_to_cosmos", filename, data, {}, {})
        name = "mods/" + filename
        files = {name: data, "config/servercore/optimizations.yml": b"yaml"}
        meta = dict(pack="crust_to_cosmos", minecraft="1.21.1", neoforge="21.1.268", version="1.2.3")
        assets = build.release_assets(meta, files, {name: spec})
        self.assertEqual(assets["ctc-companion.jar"], data)
        self.assertEqual(set(json.loads(assets["server-manifest.json"])["files"]), files.keys())
        with self.assertRaisesRegex(ValueError, "metadata"):
            build.release_assets(meta, files, {})

    def test_online_companion_clean_and_bridge_assets(self):
        descriptor = b'[[mods]]\nmodId="crust_to_cosmos"\nversion="0.6.6"\n'
        data = build.archive({"META-INF/neoforge.mods.toml": descriptor})
        filename = "crust_to_cosmos-0.6.6.jar"
        digest = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory(dir=build.HERE) as root:
            pw = Path(root) / "crust-to-cosmos-companion.pw.toml"
            pw.write_text(
                f'name = "Crust to Cosmos Companion"\nfilename = "{filename}"\nside = "both"\n'
                f'[download]\nhash-format = "sha256"\nhash = "{digest}"\nmode = "metadata:curseforge"\n'
                f'[update.curseforge]\nproject-id = {build.COMPANION_PROJECT}\nfile-id = 10741410\n',
                encoding="utf-8",
            )
            meta_info = build.load_companion_meta(pw)
            bad_pw = Path(root) / "bad.pw.toml"
            bad_pw.write_text(pw.read_text("utf-8").replace(str(build.COMPANION_PROJECT), "999"), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Invalid companion"):
                build.load_companion_meta(bad_pw)
        spec = build.mod_spec("crust_to_cosmos", filename, data, meta_info, {})
        self.assertNotIn("companion", spec)
        self.assertEqual(spec["curseforge"], {"project": build.COMPANION_PROJECT, "file": 10741410})
        self.assertEqual(spec["version"], "0.6.6")
        name = "mods/" + filename
        meta = dict(pack="crust_to_cosmos", minecraft="1.21.1", neoforge="21.1.268", version="0.3.0-beta")
        # Clean beta: zero embedded JARs, no ctc-companion.jar.
        clean_files = {name: data, "config/servercore/optimizations.yml": b"yaml"}
        clean_assets = build.release_assets(meta, clean_files, {name: spec})
        self.assertEqual(set(clean_assets), {"server-manifest.json", "server-overrides.zip"})
        with zipfile.ZipFile(build.io.BytesIO(clean_assets["server-overrides.zip"])) as ov:
            self.assertEqual([n for n in ov.namelist() if n.endswith(".jar")], [])
        # Bridge beta: no ctc-companion.jar, only receiver JAR inside server-overrides.zip.
        bridge_files = clean_files | {build.RECEIVER: b"receiver", build.ADAPTER: b"adapter"}
        bridge_assets = build.release_assets(meta, bridge_files, {name: spec})
        self.assertEqual(set(bridge_assets), {"server-manifest.json", "server-overrides.zip"})
        with zipfile.ZipFile(build.io.BytesIO(bridge_assets["server-overrides.zip"])) as ov:
            self.assertEqual([n for n in ov.namelist() if n.endswith(".jar")], [build.RECEIVER])
            self.assertIn(build.ADAPTER, ov.namelist())


if __name__ == "__main__":
    unittest.main()
