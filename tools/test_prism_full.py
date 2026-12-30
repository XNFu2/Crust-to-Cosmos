"""Offline fixtures. Run python -B tools/test_prism_full.py -v."""
import configparser
import hashlib
import json
from pathlib import Path
import tempfile
import tomllib
import unittest
from zipfile import ZipFile

from check_prism_clients import checked_pair, inspect_records
from prism_full import build

TAG = "kubejs/data/blueprint/tags/trim_material/generates_overrides.json"


class PrismFull(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.target = root / "fresh.zip"
        self.jar = root / "example.jar"
        self.jar.write_bytes(b"example")
        self.index = root / ".index"
        self.index.mkdir()
        self.meta = self.index / "example.pw.toml"
        self.meta.write_text(f"""# private comment
filename = "example.jar"
name = "Example"
side = "both"
x-prismlauncher-lock-update = false
[download]
hash = "{hashlib.sha1(b'example').hexdigest()}"
hash-format = "sha1"
mode = "metadata:curseforge"
[update.curseforge]
project-id = 123
file-id = 456
""", "utf-8")
        self.manifest = {"name": "Crust to Cosmos", "version": "0.2.0-beta.2",
                         "manifestType": "minecraftModpack", "manifestVersion": 1,
                         "minecraft": {"version": "1.21.1",
                                       "modLoaders": [{"primary": True, "id": "neoforge-21.1.268"}]},
                         "overrides": "overrides",
                         "files": [{"projectID": 123, "fileID": 456, "required": True}]}
        self.entries = {"icon.png": b"icon", "modlist.html": b"ignored",
                        "overrides/" + TAG: b"{}", "overrides/mods/local.jar": b"local"}

    def generate(self):
        self.ordinary = self.target.with_name("ordinary.zip")
        with ZipFile(self.ordinary, "w") as source:
            source.writestr("manifest.json", json.dumps(self.manifest))
            for name, data in self.entries.items():
                source.writestr(name, data)
        with ZipFile(self.ordinary) as source:
            build(source, self.target, self.manifest, {"overrides/mods/example.jar": self.jar}, self.index)

    def check(self, target):
        checksums = "".join(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
                            for path in (self.ordinary, target))
        self.target.with_name("SHA256SUMS.txt").write_text(checksums, encoding="utf-8")
        return checked_pair(self.ordinary, target, self.index)

    def test_check_native(self):
        self.generate()
        pair = self.check(self.target)
        self.assertTrue(pair.native)
        self.assertEqual(pair.downloads, {"mods/example.jar"})
        self.assertEqual(pair.content.keys(), {TAG, "mods/local.jar", "mods/example.jar"})

    def installed(self, *, alias=False):
        self.generate()
        pair = self.check(self.target)
        root = self.target.parent / "instance"
        with ZipFile(self.target) as z:
            z.extractall(root)
        if alias:
            (root / "flame/overrides.txt").write_text("json\nmods/local.jar\n", "utf-8")
        return root, pair

    def test_check_installed(self):
        root, pair = self.installed()
        game = root / "minecraft"
        game.rename(root / ".minecraft")
        game = root / ".minecraft"
        (game / "mods/personal.jar").write_bytes(b"extra")
        self.assertTrue(inspect_records(root, pair, verify_installed=True))
        jar = game / "mods/example.jar"
        jar.write_bytes(b"wrong")
        self.assertFalse(inspect_records(root, pair, verify_installed=True))
        jar.unlink()
        self.assertFalse(inspect_records(root, pair, verify_installed=True))

    def test_alias_requires_content_and_unambiguous_records(self):
        root, pair = self.installed(alias=True)
        records = root / "flame/overrides.txt"
        original = records.read_bytes()
        self.assertFalse(inspect_records(root, pair))
        self.assertTrue(inspect_records(root, pair, verify_installed=True))
        self.assertEqual(records.read_bytes(), original)
        for changed in (original + b"json\n", b"json\n", original.replace(b"json", b"other")):
            records.write_bytes(changed)
            self.assertFalse(inspect_records(root, pair, verify_installed=True))
        records.write_bytes(original)
        (root / "minecraft" / TAG).write_bytes(b"mismatch")
        self.assertFalse(inspect_records(root, pair, verify_installed=True))

    def test_reject_ambiguous_game_and_collisions(self):
        root, pair = self.installed(alias=True)
        for extra in ("json", "json.disabled", "mods/example.jar.disabled"):
            f = root / "minecraft" / extra
            f.write_bytes(b"conflict")
            self.assertFalse(inspect_records(root, pair, verify_installed=True))
            f.unlink()
        (root / ".minecraft").mkdir()
        self.assertFalse(inspect_records(root, pair, verify_installed=True))

    def test_reject_altered_native(self):
        self.generate()
        with ZipFile(self.target) as original:
            entries = {name: original.read(name) for name in original.namelist()}
        index = "minecraft/mods/.index/example.pw.toml"
        overrides = "flame/overrides.txt"
        for path, changed in [
            (overrides, entries[overrides] + b"mods/example.jar\n"),
            (overrides, entries[overrides].replace(TAG.encode(), b"json")),
            ("instance.cfg", entries["instance.cfg"].replace(b"true", b"false")),
            ("flame/manifest.json", json.dumps(dict(self.manifest, files=[])).encode()),
            ("mmc-pack.json", entries["mmc-pack.json"].replace(b"21.1.268", b"21.1.200")),
            ("minecraft/options.txt", b"personal"),
            ("minecraft/mods/example.jar", b"changed"),
            ("minecraft/" + TAG, b"changed"),
            (index, entries[index].replace(b"456", b"457")),
            (index, None),
        ]:
            with self.subTest(path=path):
                target = self.target.with_name("altered.zip")
                with ZipFile(target, "w") as z:
                    for name, raw in {**entries, path: changed}.items():
                        if raw is not None:
                            z.writestr(name, raw)
                with self.assertRaises(ValueError):
                    self.check(target)

    def test_instance(self):
        self.generate()
        with ZipFile(self.target) as z:
            self.assertEqual(z.namelist()[0], "instance.cfg")
            cfg = configparser.ConfigParser()
            cfg.read_string(z.read("instance.cfg").decode())
            general = cfg["General"]
            name = "Crust-to-Cosmos-0.2.0-beta.2-Prism-Full"
            self.assertEqual(general["name"], name)
            self.assertEqual(general["ManagedPackName"], name)
            self.assertEqual(general["ConfigVersion"], "1.3")
            self.assertEqual(general["ManagedPackType"], "flame")
            self.assertEqual(general["ManagedPackID"], "")
            self.assertEqual(z.read(general["iconKey"] + ".png"), b"icon")
            components = json.loads(z.read("mmc-pack.json"))["components"]
            self.assertEqual({c["uid"]: c["version"] for c in components},
                             {"net.minecraft": "1.21.1", "net.neoforged": "21.1.268"})
            self.assertEqual(json.loads(z.read("flame/manifest.json")), self.manifest)
            self.assertEqual(z.read("flame/overrides.txt").decode().splitlines(), [TAG, "mods/local.jar"])
            self.assertEqual(z.read("minecraft/" + TAG), b"{}")
            self.assertEqual(z.read("minecraft/mods/example.jar"), b"example")
            self.assertEqual(z.read("minecraft/mods/local.jar"), b"local")
            index = z.read("minecraft/mods/.index/example.pw.toml").decode()
            self.assertNotIn("private", index)
            self.assertEqual(tomllib.loads(index), tomllib.loads(self.meta.read_text("utf-8")))
            self.assertEqual(len(z.namelist()), 9)
        with self.assertRaises(FileExistsError):
            self.generate()

    def test_missing_index(self):
        self.meta.unlink()
        with self.assertRaisesRegex(ValueError, "Indexed mods"):
            self.generate()

    def test_wrong_reference(self):
        self.manifest["files"][0]["fileID"] += 1
        with self.assertRaisesRegex(ValueError, "Wrong CurseForge"):
            self.generate()

    def test_private_field(self):
        self.meta.write_text('private = "local"\n' + self.meta.read_text("utf-8"), "utf-8")
        with self.assertRaisesRegex(ValueError, "Unexpected Prism metadata"):
            self.generate()

    def test_stale_hash(self):
        self.jar.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Wrong indexed JAR"):
            self.generate()

    def test_conflict(self):
        self.entries["overrides/mods/EXAMPLE.jar"] = b"other"
        with self.assertRaisesRegex(ValueError, "Duplicate output path"):
            self.generate()

    def test_unsafe_path(self):
        self.entries["overrides/config/../../save"] = b"other"
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            self.generate()

    def test_wrong_loader(self):
        self.manifest["minecraft"]["modLoaders"][0]["id"] = "fabric-1"
        with self.assertRaisesRegex(ValueError, "NeoForge"):
            self.generate()


if __name__ == "__main__":
    unittest.main()
