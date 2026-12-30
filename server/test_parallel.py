"""Offline regression tests for concurrent mod downloads and resumable installs."""
import contextlib
import io
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_update import release, update


class StreamTest(unittest.TestCase):
    class Response(io.BytesIO):
        url = "https://example.org/mod.jar"

        def read1(self, size):
            if size > 128 * 1024:
                raise AssertionError("unbounded read")
            return super().read1(size)

    def setUp(self):
        self.stage = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.data = b"sample" * 60000
        self.spec = {"size": len(self.data), "sha256": update.digest(self.data),
                     "curseforge": {"file": 1234567}}
        self.transfer = update.Transfer(self.stage / "mod.part", self.spec, threading.Event())
        self.request = self.enterContext(patch.object(update.urllib.request, "urlopen"))

    def test_short_stream_retries_and_restarts_from_zero(self):
        self.request.side_effect = [self.Response(b"partial"), self.Response(self.data)]
        with patch.object(self.transfer.stop, "wait", return_value=False) as backoff:
            update.download_mod("mod.jar", self.spec, "", self.transfer)
            backoff.assert_called_once()
        self.assertEqual(self.transfer.received, len(self.data) + len(b"partial"))
        self.assertEqual(self.transfer.path.read_bytes(), self.data)
        self.assertEqual(self.request.call_count, 2)

    def test_local_write_failure_does_not_retry_network(self):
        self.transfer.path = self.stage
        self.request.return_value = self.Response(self.data)
        with self.assertRaises(OSError):
            update.download_mod("mod.jar", self.spec, "", self.transfer)
        self.assertEqual(self.request.call_count, 1)

    def test_invalid_body_never_reaches_cache(self):
        self.spec["companion"] = True
        for body in (self.data + b"x", b"x" * len(self.data)):
            self.request.return_value = self.Response(body)
            with self.assertRaises(update.Error):
                update.stage_mod(self.stage, self.stage, "https://example.org", "mods/a.jar", None, self.transfer)
            self.assertFalse((self.stage / ".ctc/downloads").exists())

    def test_cancelled_transfer_skips_the_request(self):
        self.transfer.stop.set()
        with self.assertRaises(InterruptedError):
            update.download_mod("mod.jar", self.spec, "", self.transfer)
        self.request.assert_not_called()


class ParallelDownloadTest(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = base / "server"
        self.source = base / "release"
        self.output = self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(patch.object(update, "get", side_effect=AssertionError("unexpected HTTP")))
        self.enterContext(patch.object(update.subprocess, "run", side_effect=AssertionError("unexpected process")))

    def invoke(self, download, **options):
        start = self.output.tell()
        with patch.object(update, "download_mod", new=download):
            update.run(SimpleNamespace(target=self.root, source=str(self.source), apply=True,
                                       previous=None, adopt=False, install_neoforge=False, **options))
        return self.output.getvalue()[start:]

    def test_waiting_notice_is_rate_limited(self):
        release(self.source, {"mods/last.jar": b"x"})
        started = threading.Event()
        finish = threading.Event()
        real_wait = update.wait

        def download(name, spec, source, transfer):
            transfer.attempt = 2
            transfer.last_byte -= 8
            started.set()
            self.assertTrue(finish.wait(5))
            return b"x"

        def poll(pending, **kwargs):
            self.assertTrue(started.wait(5))
            if waiting.call_count <= 4:
                return set(), pending
            finish.set()
            return real_wait(pending, **kwargs)

        with patch.object(update, "wait", side_effect=poll) as waiting:
            result = self.invoke(download)
        self.assertEqual(result.count("Waiting "), 1)
        self.assertIn("s without data (attempt 2/2) last.jar", result)

    def check_concurrency(self, limit, **options):
        files = {f"mods/m{i}.jar": bytes([i]) for i in range(16)}
        release(self.source, files)
        lock = threading.Lock()
        full = threading.Event()
        overflow = threading.Event()
        active = peak = 0

        def download(name, spec, source, transfer):
            nonlocal active, peak
            with lock:
                active += 1
                peak = max(peak, active)
                if active >= limit:
                    full.set()
                if active > limit:
                    overflow.set()
            try:
                # Hold the first wave until all slots overlap. Give excess workers
                # a chance to enter before any slot becomes available again.
                if not full.wait(5):
                    full.set()
                    raise AssertionError("download workers did not overlap")
                overflow.wait(0.1)
                return files["mods/" + name]
            finally:
                with lock:
                    active -= 1

        output = self.invoke(download, **options)
        self.assertEqual(peak, limit)
        self.assertIn("Mods ready [16/16]  Downloaded 16  Local 0", output)

    def test_default_eight_workers(self):
        self.check_concurrency(8)

    def test_two_workers(self):
        self.check_concurrency(2, threads=2)

    def test_failures_are_collected_and_only_failed_downloads_retry(self):
        files = {f"mods/{name}.jar": name.encode() for name in "abcdef"}
        files["config/ctc.toml"] = b"settings"
        release(self.source, files)
        failed = {"a.jar", "c.jar"}
        calls = []
        lock = threading.Lock()

        def download(name, spec, source, transfer):
            with lock:
                calls.append(name)
            if name in failed:
                raise update.Error("offline fixture failure")
            return files["mods/" + name]

        with self.assertRaises(update.Error) as captured:
            self.invoke(download, threads=2)
        for name in failed:
            self.assertIn(name, str(captured.exception))
        self.assertCountEqual(calls, [f"{name}.jar" for name in "abcdef"])
        for path in ("mods", "config", ".ctc/" + update.MANIFEST, ".ctc/updating"):
            self.assertFalse((self.root / path).exists(), path)
        for name in calls:
            data = files["mods/" + name]
            cache = self.root / ".ctc/downloads" / update.digest(data)
            if name in failed:
                self.assertFalse(cache.exists())
            else:
                self.assertEqual(cache.read_bytes(), data)

        expected = failed.copy()
        failed.clear()
        calls.clear()
        output = self.invoke(download, threads=2)
        self.assertCountEqual(calls, expected)
        self.assertIn("Mods ready [6/6]  Downloaded 2  Local 4", output)
        for path, data in files.items():
            self.assertEqual((self.root / path).read_bytes(), data)

    def test_same_sha_downloads_once_for_both_paths(self):
        files = {"mods/a.jar": b"same", "mods/b.jar": b"same"}
        release(self.source, files)
        duplicate = threading.Event()
        lock = threading.Lock()
        calls = []

        def download(name, spec, source, transfer):
            with lock:
                calls.append(name)
                if len(calls) > 1:
                    duplicate.set()
            duplicate.wait(0.1)
            return files["mods/" + name]

        output = self.invoke(download, threads=2)
        self.assertEqual(len(calls), 1)
        self.assertIn("Mods ready [2/2]  Downloaded 1  Local 1", output)
        for path, data in files.items():
            self.assertEqual((self.root / path).read_bytes(), data)
