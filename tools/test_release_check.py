"""Offline ZIP fixtures. Run python -B tools/test_release_check.py -v."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import pack_version
import release_check


CONFIG = "config/servercore/optimizations.yml"
CORE = "mods/crust_to_cosmos-1.jar"
UI = "mods/ui.jar"
TITLE = "config/fancymenu/customization/ctc_title.txt"
BRIDGE = {"mods/mc_dev_bridge_data-0.3.1.jar": b"data",
          "kubejs/server_scripts/mcdb_recipes.js": b"adapter"}


def archive(path, entries, comment=None):
    with ZipFile(path, "w") as z:
        for name, data in entries.items():
            z.writestr(name, data)
        if comment is not None:
            z.comment = json.dumps(comment).encode()
    return path


class ReleaseCheck(unittest.TestCase):
    def put(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode())
        return path

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(release_check, "_motion"))
        self.sync = dict(exportFilePrefix="CTC", instanceMinecraftDir="../minecraft",
                         configInclude=["fancymenu/**", "servercore/optimizations.yml"],
                         excludeMods=[], configExclude=[], syncDirectories=[
                             dict(name="kubejs", exclude=[]),
                             dict(name="configureddefaults", exclude=["server.properties"])])
        self.put("pack/sync-manifest.json", json.dumps(self.sync))
        self.rules = self.put("server/mods.json", json.dumps(dict(
            server=["crust_to_cosmos"], client=["ui"], local={"crust_to_cosmos": "crust_to_cosmos-*.jar"})))
        self.put("minecraft/" + UI, b"ui")
        self.put("minecraft/mods/.index/ui.pw.toml",
                 'filename="ui.jar"\n[download]\nhash-format="sha256"\n'
                 f'hash="{hashlib.sha256(b"ui").hexdigest()}"\n'
                 '[update.curseforge]\nproject-id=1\nfile-id=2\n')
        self.put("branding/ctc-icon-1024.png", b"icon")
        self.put("minecraft/config/servercore/private.yml", b"excluded")
        self.default_server = (b"motd=Crust-to-Cosmos-1.0.0-Server\n"
                               b"online-mode=true\nallow-flight=true\n")
        self.put("minecraft/configureddefaults/server.properties", self.default_server)
        self.prepare("1.0.0")

    def prepare(self, version):
        self.version = version
        self.put("pack/pack.toml", f'version="{version}"\n[versions]\n'
                 'minecraft="1.21.1"\nneoforge="21.1.268"\n')
        self.meta = dict(pack="crust_to_cosmos", version=version,
                         minecraft="1.21.1", neoforge="21.1.268")
        self.manifest = dict(version=version, overrides="overrides",
                             minecraft=dict(version="1.21.1", modLoaders=[dict(id="neoforge-21.1.268")]),
                             files=[dict(projectID=1, fileID=2, required=True)])
        self.server = {CORE: b"core", CONFIG: b"enabled: true",
                       "configureddefaults/server.properties": self.default_server}
        self.client = {"icon.png": b"icon", "manifest.json": json.dumps(self.manifest)}
        title = ("element {\ninstance_identifier = ctc-pack-version\n"
                 f"source = ^^^%n%CTC v{version}%n%^^^\n}}\n")
        for name, data in {**{k: v for k, v in self.server.items() if k != "configureddefaults/server.properties"},
                           TITLE: title}.items():
            self.put("minecraft/" + name, data)
            self.client["overrides/" + name] = data
        self.kit = None
        if version.endswith("-beta") or "-beta." in version:
            self.kit = archive(self.root / "kit.zip", {"server/" + k: v for k, v in BRIDGE.items()})
            self.server.update(BRIDGE)

    def archives(self):
        return (archive(self.root / f"CTC-{self.version}.zip", self.client),
                archive(self.root / f"CTC-{self.version}-Server.zip", self.server, self.meta))

    def verify(self):
        release_check.verify(self.root, *self.archives(), self.kit, self.rules)

    def test_stable_and_beta(self):
        for version in ("1.0.0", "1.0.1-beta.1", "0.3.0-beta"):
            with self.subTest(version=version):
                self.prepare(version)
                self.assertEqual(pack_version.sync(self.root), version)
                for path in self.archives():
                    pack_version.verify(path, self.root, version)
                self.verify()

    def test_pack_version_policy(self):
        self.prepare("0.2.0-beta.2")
        self.assertEqual(pack_version.sync(self.root, bump="minor", write=True), "0.3.0-beta")
        self.assertEqual(pack_version.sync(self.root), "0.3.0-beta")
        self.assertEqual(pack_version.sync(self.root, bump="patch"), "0.3.1-beta")
        self.assertEqual(pack_version.sync(self.root, bump="major"), "1.0.0-beta")
        self.assertEqual(pack_version.sync(self.root, requested="0.3.0"), "0.3.0")
        self.assertEqual(pack_version.next_version("0.3.0", "patch"), "0.3.1")
        for invalid in ("0.3.0-beta.", "0.3.0-beta.1", "0.3.00-beta", "0.2.0-beta.2"):
            with self.subTest(version=invalid), self.assertRaises(ValueError):
                pack_version.sync(self.root, requested=invalid)
        self.assertEqual(release_check.data_kit(self.root, "0.3.0-beta", self.kit), self.kit.resolve())
        with self.assertRaises(ValueError):
            release_check.data_kit(self.root, "0.3.0", self.kit)

    def test_whitelist(self):
        self.sync["configInclude"].remove("servercore/optimizations.yml")
        self.put("pack/sync-manifest.json", json.dumps(self.sync))
        with self.assertRaisesRegex(ValueError, "ServerCore"):
            self.verify()

    def test_payload_integrity(self):
        for name in (CONFIG, CORE):
            for entries, key in ((self.client, "overrides/" + name), (self.server, name)):
                with self.subTest(key=key), patch.dict(entries, {key: b"changed"}):
                    with self.assertRaisesRegex(ValueError, name):
                        self.verify()

    def test_client_inventory(self):
        del self.client["overrides/" + CORE]
        with self.assertRaisesRegex(ValueError, "CurseForge ZIP.*missing.*crust_to_cosmos"):
            self.verify()
        self.client["overrides/" + CORE] = b"core"
        self.client["manifest.json"] = json.dumps(dict(self.manifest, files=[]))
        with self.assertRaisesRegex(ValueError, "CurseForge project/file pairs.*missing"):
            self.verify()

    def test_server_inventory(self):
        with patch.dict(self.server):
            del self.server[CORE]
            with self.assertRaisesRegex(ValueError, "Server ZIP.*missing.*crust_to_cosmos"):
                self.verify()
        for name in (UI, "install.bat", "install.sh", *BRIDGE):
            with self.subTest(name=name), patch.dict(self.server, {name: b"extra"}):
                with self.assertRaisesRegex(ValueError, "Server ZIP.*unexpected"):
                    self.verify()
        with patch.dict(self.server, BRIDGE), self.assertRaisesRegex(ValueError, "Server ZIP.*unexpected"):
            self.verify()

    def test_beta_payload(self):
        self.prepare("0.3.0-beta")
        for name, data in BRIDGE.items():
            with self.subTest(name=name):
                with patch.dict(self.server), self.assertRaisesRegex(ValueError, "Server ZIP.*missing"):
                    del self.server[name]
                    self.verify()
                with patch.dict(self.server, {name: b"changed"}):
                    with self.assertRaisesRegex(ValueError, "server-only payload"):
                        self.verify()
                with patch.dict(self.client, {"overrides/" + name: data}):
                    with self.assertRaisesRegex(ValueError, "CurseForge ZIP.*unexpected"):
                        self.verify()
        self.kit = None
        with self.assertRaisesRegex(ValueError, "kit selection"):
            self.verify()

    def test_versions(self):
        self.meta["version"] = "0.9.0"
        client, server = self.archives()
        with self.assertRaisesRegex(ValueError, "注释"):
            pack_version.verify(server, self.root, self.version)
        for path in (client, server):
            with self.subTest(path=path.name), self.assertRaisesRegex(ValueError, "归档名"):
                pack_version.verify(path, self.root, "0.9.0")
        for name, reason in [("manifest.json", "清单版本"), ("overrides/" + TITLE, "菜单版本")]:
            with self.subTest(name=name), patch.dict(self.client):
                self.client[name] = self.client[name].replace(self.version, "0.9.0")
                with self.assertRaisesRegex(ValueError, reason):
                    pack_version.verify(self.archives()[0], self.root, self.version)

    def installer(self):
        def describe(data):
            return dict(size=len(data), sha256=hashlib.sha256(data).hexdigest())

        content = {k: v for k, v in self.server.items() if k != CORE}
        bundle = archive(self.root / "overrides.zip", content).read_bytes()
        records = {k: describe(v) for k, v in self.server.items()}
        records[CORE].update(companion=True, version="1", slug="crust_to_cosmos",
                             sha1=hashlib.sha1(self.server[CORE]).hexdigest())
        for name in content:
            if name.startswith("mods/"):
                records[name].update(archive=True, version="0.3.1", slug="mc_dev_bridge_data",
                                     sha1=hashlib.sha1(content[name]).hexdigest())
        manifest = dict(self.meta, format=1, files=records, overrides=describe(bundle))
        scripts = {"install.bat": b"echo test\r\n", "install.sh": b"echo test\n", "README.md": b"usage",
                   "update.py": b"# fixture", "quest-writebacks.json": b'{"format":1,"entries":[]}'}
        for name, data in scripts.items():
            self.put("server/" + ("INSTALL.md" if name == "README.md" else name), data)
        return scripts | {"server-manifest.json": json.dumps(manifest), "server-overrides.zip": bundle,
                          "ctc-companion.jar": self.server[CORE]}

    def check_installer(self, files):
        path = archive(self.root / f"CTC-{self.version}-Server-Installer.zip", files)
        release_check.verify(self.root, *self.archives(), self.kit, self.rules, installer=path)

    def test_installer_and_full_agree(self):
        for version in ("1.0.0", "1.0.1-beta.1", "0.3.0-beta"):
            self.prepare(version)
            files = self.installer()
            self.check_installer(files)
            for name in ("update.py", "install.bat", "install.sh", "source.txt",
                         "ctc-companion.jar", "server-overrides.zip"):
                with self.subTest(version=version, name=name), self.assertRaises(ValueError):
                    self.check_installer(files | {name: b"unexpected"})

    def test_installer_rejects_manifest_drift(self):
        self.prepare("1.0.0-beta.2")
        files = self.installer()
        for name in (CONFIG, CORE, *BRIDGE):
            manifest = json.loads(files["server-manifest.json"])
            manifest["files"][name]["sha256"] = "a" * 64
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "file metadata"):
                self.check_installer(files | {"server-manifest.json": json.dumps(manifest)})
        manifest["version"] = "1.0.0-beta.1"
        with self.assertRaisesRegex(ValueError, "清单版本"):
            self.check_installer(files | {"server-manifest.json": json.dumps(manifest)})

    def test_feed_and_full_agree(self):
        for index, version in enumerate(("1.0.0", "1.0.1-beta.1", "0.3.0-beta")):
            with self.subTest(version=version):
                self.prepare(version)
                files = self.installer()
                feed = self.root / f"feed-{index}"
                feed.mkdir()
                for name in ("server-manifest.json", "server-overrides.zip", "ctc-companion.jar"):
                    data = files[name]
                    (feed / name).write_bytes(data.encode() if isinstance(data, str) else data)
                release_check.verify(self.root, *self.archives(), self.kit, self.rules, feed=feed)
                (feed / "extra").write_bytes(b"unexpected")
                with self.assertRaisesRegex(ValueError, "Server feed"):
                    release_check.verify(self.root, *self.archives(), self.kit, self.rules, feed=feed)
                (feed / "extra").unlink()
                manifest = json.loads(files["server-manifest.json"])
                manifest["files"][CORE]["sha256"] = "a" * 64
                (feed / "server-manifest.json").write_bytes(json.dumps(manifest).encode())
                with self.assertRaisesRegex(ValueError, "file metadata"):
                    release_check.verify(self.root, *self.archives(), self.kit, self.rules, feed=feed)


if __name__ == "__main__":
    unittest.main(buffer=True)
