"""python -B -m unittest -v test_build_version_feed (offline)."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import build_version_feed as feed
from build_installer import FEED
import ctc_manifest as ctc
from test_build_installer import fixture


class VersionFeed(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "result"
        self.source = fixture(self.root / "source")

    def make(self, version, **changes):
        path = self.root / f"feed-{len(list(self.root.iterdir()))}"
        shutil.copytree(self.source, path)
        manifest = json.loads((path / ctc.MANIFEST).read_bytes())
        manifest.update(version=version, **changes)
        (path / ctc.MANIFEST).write_bytes(json.dumps(manifest, indent=3).encode() + b"\n")
        return path

    def test_feed(self):
        for suffixes in (["1.0.0-beta.1", "0.3.0-beta.0", "0.3.0-beta",
                          "0.2.0-beta.10", "0.2.0-beta.2", "0.2.0-beta.1"],
                         ["0.10.0", "0.9.999999999"]):
            with self.subTest(suffixes=suffixes):
                out = self.root / f"out-{suffixes[0]}"
                paths = [self.make(v) for v in suffixes]
                feed.build(out, paths[::-1])
                rows = []
                self.assertEqual({p.name for p in out.iterdir()}, {*FEED, "versions", feed.INDEX})
                for version, path in zip(suffixes, paths):
                    folder = out / "versions" / version
                    rows.append({"version": version, "sha256":
                                 hashlib.sha256((path / ctc.MANIFEST).read_bytes()).hexdigest()})
                    for name in FEED:
                        self.assertEqual((folder / name).read_bytes(), (path / name).read_bytes())
                        if version == suffixes[0]:
                            self.assertEqual((out / name).read_bytes(), (path / name).read_bytes())
                self.assertEqual(json.loads((out / feed.INDEX).read_bytes()),
                                 {"format": 1, "versions": rows})

    def test_reject(self):
        bad = fixture(self.root / "bad", "nested")
        for feeds in ([], [self.source] * 513, [self.source] * 2, [self.source, bad],
                      [self.source, self.make("1.2.3")],
                      [self.make("0.3.0-beta"), self.make("0.3.0")],
                      [self.source, self.make("0.2.0-beta.1", minecraft="1.21")],
                      [self.source, self.make("0.2.0-beta.1", pack="other")]):
            with self.assertRaises((ValueError, ctc.Error)):
                feed.build(self.out, feeds)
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

    def test_mixed_bundled_and_online_feed(self):
        online_feed = fixture(self.root / "online-feed", online=True)
        online_030 = self.root / "online-030"
        shutil.copytree(online_feed, online_030)
        manifest = json.loads((online_030 / ctc.MANIFEST).read_bytes())
        manifest["version"] = "0.3.0-beta"
        (online_030 / ctc.MANIFEST).write_bytes(json.dumps(manifest).encode() + b"\n")
        out = self.root / "mixed"
        feed.build(out, [self.source, online_030])
        # Root holds the latest (2-file online) feed; legacy archive keeps 3 files.
        self.assertEqual({p.name for p in out.iterdir()},
                         {ctc.MANIFEST, ctc.OVERRIDES, "versions", feed.INDEX})
        self.assertEqual({p.name for p in (out / "versions/0.2.0-beta.2").iterdir()}, set(FEED))
        self.assertEqual({p.name for p in (out / "versions/0.3.0-beta").iterdir()},
                         {ctc.MANIFEST, ctc.OVERRIDES})
        out2 = self.root / "mixed-from-dir"
        feed.build(out2, [self.source, out / "versions/0.3.0-beta"])
        self.assertEqual({p.name for p in out2.iterdir()},
                         {ctc.MANIFEST, ctc.OVERRIDES, "versions", feed.INDEX})
