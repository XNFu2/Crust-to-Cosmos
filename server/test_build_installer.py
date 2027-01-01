"""python -B -m unittest -v test_build_installer (offline, no Go execution)."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import build_installer as b
import ctc_manifest as ctc


def spec(body):
    return {"size": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def fixture(path, bad=None, *, online=False):
    path = Path(path)
    path.mkdir(parents=True)
    archive = io.BytesIO()
    with ZipFile(archive, "w") as z:
        z.writestr("config/test.toml", b"ok")
    jar = b"fixture"
    ctc_spec = dict(spec(jar), sha1=hashlib.sha1(jar).hexdigest())
    if online:
        ctc_spec["curseforge"] = {"project": 1918850, "file": 10741410}
    else:
        ctc_spec["companion"] = True
    manifest = dict(format=1, pack="crust_to_cosmos", version="0.2.0-beta.2",
                    minecraft="1.21.1", neoforge="21.1.268", overrides=spec(archive.getvalue()),
                    files={"config/test.toml": spec(b"ok" if bad != "nested" else b"no"),
                           "mods/crust_to_cosmos-1.jar": ctc_spec})
    (path / ctc.MANIFEST).write_bytes(json.dumps(manifest).encode())
    (path / ctc.OVERRIDES).write_bytes(archive.getvalue())
    if not online:
        (path / ctc.COMPANION).write_bytes(jar)
    if bad in b.FEED:
        target = path / bad
        if bad == ctc.MANIFEST:
            target.write_bytes(b"invalid")
        elif bad == ctc.OVERRIDES:
            target.write_bytes(b"invalid")
        elif bad == ctc.COMPANION:
            target.write_bytes(b"invalid")
    elif bad == "unexpected":
        (path / "unexpected").write_bytes(b"extra")
    return path


def mock_go(command, cwd, env, check):
    assert cwd == b.HERE / "installer" and check
    assert env["GOARCH"] == "amd64" and env["CGO_ENABLED"] == "0"
    assert "-s -w" in command[command.index("-ldflags") + 1]
    out = Path(command[command.index("-o") + 1])
    if env["GOOS"] == "windows":
        out.write_bytes(b"MZ" + bytes(58) + b"\x40\0\0\0PE\0\0\x64\x86" + bytes(16) + b"\2\0\x0b\2")
    else:
        out.write_bytes(b"\x7fELF\2\1\1" + bytes(9) + b"\2\0\x3e\0" + bytes(44))


class NativePackage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.feed = fixture(self.base / "feed")
        self.out = self.base / "result"

    @patch("build_installer.subprocess.run", mock_go)
    def test_build_and_refuse_overwrite(self):
        b.build(self.out, self.feed)
        with self.assertRaises(ValueError):
            b.build(self.out, self.feed)
        self.assertEqual(b.verify_output(self.out, self.feed)["version"], "0.2.0-beta.2")
        sums = (self.out / b.SUMS).read_bytes()
        self.assertEqual(len(sums.splitlines()), 5)
        self.assertIn(b"  feed/server-manifest.json\n", sums)
        for folder in (self.out, self.out / "feed"):
            extra = folder / "extra"
            extra.mkdir()
            with self.assertRaises(ValueError):
                b.verify_output(self.out, self.feed)
            extra.rmdir()

    @patch("build_installer.subprocess.run", mock_go)
    def test_tampering_even_after_rehash(self):
        b.build(self.out, self.feed)
        for name in b.FILES:
            with self.subTest(name=name):
                path = self.out / name
                original = path.read_bytes()
                damaged = bytearray(original)
                damaged[{b.LINUX: 18, b.WINDOWS: 68}.get(name, 0)] ^= 1
                path.write_bytes(damaged)
                with self.assertRaisesRegex(ValueError, "SHA256SUMS"):
                    b.verify_output(self.out, self.feed)
                (self.out / b.SUMS).write_bytes(b.checksums(self.out))
                with self.assertRaisesRegex(ValueError, "Expected|Feed mismatch|SHA256SUMS"):
                    b.verify_output(self.out, self.feed)
                path.write_bytes(original)
                (self.out / b.SUMS).write_bytes(b.checksums(self.out))

    @patch("build_installer.subprocess.run")
    def test_bad_input(self, run):
        for index, bad in enumerate((*b.FEED, "unexpected", "nested")):
            feed = fixture(self.base / f"bad-{index}", bad)
            with self.assertRaises((ValueError, ctc.Error)):
                b.build(self.out, feed)
        run.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_failed_compile(self):
        with patch("build_installer.subprocess.run", side_effect=subprocess.CalledProcessError(1, "go")):
            with self.assertRaises(subprocess.CalledProcessError):
                b.build(self.out, self.feed)
        self.assertFalse(self.out.exists())

    def test_source(self):
        self.assertTrue(b.linker_flags("https://example.org/a/").endswith("ctc/installer/internal/syncer.DefaultSource=https://example.org/a"))
        for value in ["http://bad", "https://user@example.org", "https://host/?", "https://host/#",
                      "https://host/ -X other=value", "https:///bad", "https://host/%ff%"]:
            with self.assertRaises(ValueError):
                b.linker_flags(value)

    @patch("build_installer.subprocess.run", mock_go)
    def test_online_only_two_file_feed(self):
        online_feed = fixture(self.base / "online-feed", online=True)
        out = self.base / "online-out"
        b.build(out, online_feed)
        self.assertEqual(b.verify_output(out, online_feed)["version"], "0.2.0-beta.2")
        self.assertEqual({p.name for p in (out / "feed").iterdir()},
                         {ctc.MANIFEST, ctc.OVERRIDES})
        sums = (out / b.SUMS).read_bytes()
        self.assertEqual(len(sums.splitlines()), 4)
        self.assertNotIn(b"ctc-companion.jar", sums)
        # Also verify the feed emitted by the first build can directly build another output.
        out_feed = self.base / "online-from-feed"
        b.build(out_feed, out / "feed")
        self.assertEqual(b.verify_output(out_feed, out / "feed")["version"], "0.2.0-beta.2")


if __name__ == "__main__":
    unittest.main()
