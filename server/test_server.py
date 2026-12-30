import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import build


class PlainServer(unittest.TestCase):
    def test_beta(self):
        self.assertEqual(build.beta_files("1.0.0", None), {})
        with self.assertRaises(ValueError):
            build.beta_files("1.0.0", Path("kit.zip"))
        for version in ("1.0.0-beta.1", "0.3.0-beta"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                build.beta_files(version, None)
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


if __name__ == "__main__":
    unittest.main()
