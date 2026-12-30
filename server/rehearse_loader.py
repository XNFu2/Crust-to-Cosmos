"""Exercise a failed NeoForge install and retry with a real pack and a local deny proxy.

python -B rehearse_loader.py --installer light.zip --full server.zip --temp DIR (--exe PROGRAM | --script)
Use a trusted build and a 64-bit Java 21+ on PATH. Only disposable directories are written.
Exit 0 requires two expected failures, no mod traffic, and unchanged verified files.
"""
import argparse
import json
import os
from pathlib import Path
from socketserver import TCPServer, StreamRequestHandler
import subprocess
import sys
import tempfile
import threading
from zipfile import BadZipFile, ZipFile

from rehearse_update import STATE, check, entries, installer, update, write


class Deny(StreamRequestHandler):
    def handle(self):
        self.request.settimeout(4)
        line = self.rfile.readline(4096).split()
        self.server.attempts.append(line[:2] == [b"CONNECT", b"maven.neoforged.net:443"])
        self.wfile.write(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\nContent-Length: 0\r\n\r\n")


def prepare(args, root):
    with ZipFile(args.installer) as light, ZipFile(args.full) as full:
        manifest = installer(light, None)
        check(entries(full) == set(manifest["files"]), "Wrong full ZIP")
        count = 0
        for name, spec in manifest["files"].items():
            if not name.startswith("mods/") or spec.get("companion") or spec.get("archive"):
                continue
            data = update.verified(full.read(name), spec)
            write(root, ".ctc/downloads/" + spec["sha256"], data)
            count += 1
        if args.script:
            # Only run the trusted sibling script. Do not execute code from the archives.
            for name in (update.MANIFEST, update.OVERRIDES, update.COMPANION, update.QUEST_REVIEW):
                write(root, name, light.read(name))
            for name in ("update.py", "install.sh", "install.bat"):
                write(root, name, Path(__file__).with_name(name).read_bytes())
        print(f"Prepared {manifest['version']} with {count} verified legacy cache entries.", flush=True)
        return manifest


def snapshot(root, manifest):
    record, marker = root / STATE, root / update.LOADER_PENDING
    check(json.loads(record.read_bytes()) == manifest, "Installation record mismatch")
    check(update.marker_matches(marker, root, manifest["neoforge"]), "Invalid retry marker")
    check(not (root / ".ctc/updating").exists(), "Update lock or journal left behind")
    check(not any((root / ".ctc/downloads").iterdir()), "Unconsumed mod cache")
    results = {}
    for name, spec in manifest["files"].items():
        path = update.safe_path(root, name)
        check(update.local_hash(path) == spec["sha256"], f"Mismatch: {name}")
        results[name] = (path.stat().st_ino, path.stat().st_mtime_ns)
    print(f"Verified {len(results)} files, installation record and pending marker.", flush=True)
    return results, record.stat().st_mtime_ns, set(record.parent.glob("backup-*"))


def rehearse(args, root, proxy):
    manifest = prepare(args, root)
    env = {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")}
    url = f"http://127.0.0.1:{proxy.server_address[1]}"
    env.update(HTTP_PROXY=url, HTTPS_PROXY=url, PYTHONIOENCODING="utf-8")
    if args.script:
        entry = ["sh", "install.sh"] if os.name != "nt" else [sys.executable, "-X", "utf8", "-B", "update.py"]
        first = retry = [*entry, "--install-neoforge", "--apply"]
        message = "installation record retained"
    else:
        entry = [args.exe, "--target", root, "--apply"]
        first, retry = [*entry, "--source", args.installer], [*entry, "--retry-neoforge"]
        message = "NeoForge setup is incomplete"
    before = None
    for label, command in (("First attempt", first), ("Retry", retry)):
        proxy.attempts.clear()
        result = subprocess.run(command, cwd=root, env=env, timeout=240, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
        print(f"[{label}] exit {result.returncode}\n{result.stdout}", flush=True)
        check(result.returncode == 1 and message in result.stdout and "checksum" in result.stdout
              and "maven.neoforged.net" in result.stdout, "Expected a specific NeoForge checksum failure")
        check("proxy rejected tunnel (http 403)" in result.stdout.lower(), "Proxy rejection was not diagnosed")
        check(proxy.attempts == [True], "Expected exactly one blocked Maven request and no retries on 403")
        print(f"Only Maven requested ({len(proxy.attempts)} blocked).", flush=True)
        after = snapshot(root, manifest)
        if before is not None:
            check(after == before, "Retry changed the pack files, record or backup set")
        before = after
    print("PASS: both failures preserved the pack. Retry requested only NeoForge.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("temp", "installer", "full"):
        parser.add_argument("--" + name, type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--script", action="store_true")
    mode.add_argument("--exe", type=Path)
    args = parser.parse_args()
    for name, value in vars(args).items():
        if isinstance(value, Path):
            setattr(args, name, value.resolve(strict=True))
    print("Java:", update.java21(), flush=True)
    with tempfile.TemporaryDirectory(dir=args.temp, prefix="ctc-loader-") as tmp, \
            TCPServer(("127.0.0.1", 0), Deny) as proxy:
        proxy.attempts = []
        worker = threading.Thread(target=proxy.serve_forever, daemon=True)
        worker.start()
        try:
            rehearse(args, Path(tmp), proxy)
        finally:
            proxy.shutdown()
            worker.join()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, BadZipFile, update.Error, subprocess.SubprocessError) as exc:
        sys.exit(f"Rehearsal failed: {exc}")
