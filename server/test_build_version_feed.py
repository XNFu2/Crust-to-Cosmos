"""python -B -m unittest -v test_build_version_feed (offline)."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import build_version_feed as feed
from build_installer import FEED, update
from test_build_installer import fixture


class VersionFeed(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "result"
        self.source = self.root / "input.zip"
        fixture(self.source)

    def make(self, version, **changes):
        with ZipFile(self.source) as archive:
            items = {name: archive.read(name) for name in archive.namelist()}
        manifest = json.loads(items[update.MANIFEST])
        manifest.update(version=version, **changes)
        items[update.MANIFEST] = json.dumps(manifest, indent=3).encode() + b"\n"
        path = self.root / f"{len(list(self.root.iterdir()))}.zip"
        with ZipFile(path, "w") as archive:
            for name, body in items.items():
                archive.writestr(name, body)
        return path

    def test_feed(self):
        for suffixes in (["1.0.0-beta.1", "0.3.0-beta.0", "0.3.0-beta",
                          "0.2.0-beta.10", "0.2.0-beta.2", "0.2.0-beta.1"],
                         ["0.10.0", "0.9.999999999"]):
            with self.subTest(suffixes=suffixes):
                out = self.root / suffixes[0]
                paths = [self.make(v) for v in suffixes]
                feed.build(out, paths[::-1])
                rows = []
                self.assertEqual({p.name for p in out.iterdir()}, {*FEED, "versions", feed.INDEX})
                for version, path in zip(suffixes, paths):
                    folder = out / "versions" / version
                    with ZipFile(path) as z:
                        rows.append({"version": version, "sha256":
                                     hashlib.sha256(z.read(update.MANIFEST)).hexdigest()})
                        for name in FEED:
                            self.assertEqual((folder / name).read_bytes(), z.read(name))
                            if version == suffixes[0]:
                                self.assertEqual((out / name).read_bytes(), z.read(name))
                self.assertEqual(json.loads((out / feed.INDEX).read_bytes()),
                                 {"format": 1, "versions": rows})

    def test_reject(self):
        bad = self.root / "bad.zip"
        fixture(bad, "nested")
        for paths in ([], [self.source] * 513, [self.source] * 2, [self.source, bad],
                      [self.source, self.make("1.2.3")],
                      [self.make("0.3.0-beta"), self.make("0.3.0")],
                      [self.source, self.make("0.2.0-beta.1", minecraft="1.21")],
                      [self.source, self.make("0.2.0-beta.1", pack="other")]):
            with self.assertRaises((ValueError, update.Error)):
                feed.build(self.out, paths)
            self.assertFalse(self.out.exists())
            self.assertFalse(list(self.root.glob(".ctc-feed-*")))

    def test_versions(self):
        for v in ("00.0.0", "1.02.3", "0.3.0-beta.", "1.2.3-beta.00", "1.2.3-beta.1234567890",
                  "1.2.3-rc.1", "1.2.3\n", "../1.2.3", "1.2.\u0661", None):
            with self.subTest(version=v), self.assertRaises(ValueError):
                feed.version_key(v)

    def test_write_failure_and_existing_directory(self):
        with patch("build_version_feed.shutil.copyfile", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                feed.build(self.out, [self.source])
        self.assertFalse(self.out.exists())
        self.out.mkdir()
        with self.assertRaises(FileExistsError):
            feed.build(self.out, [self.source])
        self.assertEqual(list(self.out.iterdir()), [])

    def test_mixed_legacy_and_online_feed(self):
        online_path = self.root / "online-030.zip"
        fixture(online_path, online=True)
        with ZipFile(online_path) as archive:
            items = {name: archive.read(name) for name in archive.namelist()}
        manifest = json.loads(items[update.MANIFEST])
        manifest["version"] = "0.3.0-beta"
        items[update.MANIFEST] = json.dumps(manifest).encode() + b"\n"
        with ZipFile(online_path, "w") as archive:
            for name, body in items.items():
                archive.writestr(name, body)
        out = self.root / "mixed"
        feed.build(out, [self.source, online_path])
        # Root holds the latest (2-file online) feed; legacy archive keeps 3 files.
        self.assertEqual({p.name for p in out.iterdir()},
                         {update.MANIFEST, update.OVERRIDES, "versions", feed.INDEX})
        self.assertEqual({p.name for p in (out / "versions/0.2.0-beta.2").iterdir()}, set(FEED))
        self.assertEqual({p.name for p in (out / "versions/0.3.0-beta").iterdir()},
                         {update.MANIFEST, update.OVERRIDES})
        # Also accept pure feed directories via feeds=.
        out2 = self.root / "mixed-from-dir"
        feed.build(out2, [self.source], feeds=[out / "versions/0.3.0-beta"])
        self.assertEqual({p.name for p in out2.iterdir()},
                         {update.MANIFEST, update.OVERRIDES, "versions", feed.INDEX})
