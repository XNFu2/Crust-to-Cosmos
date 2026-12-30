"""Offline native Beta.1 -> Beta.2 files-only rehearsal (Python 3.11+).
Use python -B rehearse_native.py --exe PATH --previous OLD.zip --installer NEW.zip
--full SERVER.zip --temp EXISTING_DIR [--client-zip CLIENT-FULL.zip].
Prints checks and exits nonzero on failure.
Use only a trusted local Go installer. The rejecting proxy guards the default Go
HTTP transport, not arbitrary subprocesses or custom network transports.
"""
import argparse
import json
import os
from pathlib import Path
from socketserver import BaseRequestHandler, TCPServer
import subprocess
import sys
import tempfile
import threading
from zipfile import BadZipFile, ZipFile

from rehearse_update import OWNER, STATE, check, entries, installer, inventory, update, write


def prepare(args, tmp):
    root, source, fresh = tmp / "旧 服务端", tmp / "本地 资产", tmp / "新 服务端"
    with ZipFile(args.previous) as previous, ZipFile(args.installer) as candidate:
        old = installer(previous, root)
        new = installer(candidate, None)
        for name in (update.MANIFEST, update.OVERRIDES, "ctc-companion.jar"):
            write(source, name, candidate.read(name))
    versions = old["version"], new["version"]
    check(versions == ("0.2.0-beta.1", "0.2.0-beta.2"), f"Unexpected versions: {versions}")
    before = {n: s["sha256"] for n, s in old["files"].items()}
    after = {n: s["sha256"] for n, s in new["files"].items()}
    writes = {n for n in after if before.get(n) != after[n]}
    removals = before.keys() - after.keys()
    delta = len(after.keys() - before.keys()), len(writes & before.keys()), len(removals)
    check(delta == (21, 3, 0), f"Unexpected added/changed/removed counts: {delta}")

    def external(name, spec):
        return name.startswith("mods/") and not (spec.get("archive") or spec.get("companion"))

    imports = {}
    with ZipFile(args.full) as full:
        check(entries(full) == after.keys(), "Full ZIP paths differ from manifest")
        for name, spec in new["files"].items():
            data = update.verified(full.read(name), spec)
            if external(name, spec):
                rel = ".ctc/imports/" + Path(name).name
                write(fresh, rel, data)
                imports[rel] = spec["sha256"]
        for name, spec in old["files"].items():
            if external(name, spec):
                check(after.get(name) == before[name], f"Missing unchanged JAR: {name}")
                write(root, name, update.verified(full.read(name), spec))
    check(imports and inventory(fresh) == imports, "Local import mismatch")
    for name in OWNER:
        write(root, name, b"owner fixture")
    initial = inventory(root)
    check(all(initial.get(n) == h for n, h in before.items()), "Old installation mismatch")
    print(f"Verified {len(after)} full files, {len(imports)} imports, 21 added, 3 changed, 0 removed.", flush=True)
    return root, source, fresh, initial, writes, removals, new


def snapshot(root, repeat=False):
    # A repeat may acquire a transient transaction lock inside .ctc.
    return {p.relative_to(root).as_posix(): (None if repeat and p == root / ".ctc" else p.stat().st_mtime_ns,
                                            p.stat().st_ino,
                                            None if p.is_dir() else update.local_hash(p))
            for p in root.rglob("*")}


def installed(root, new, extra):
    live = {n: h for n, h in inventory(root).items() if not n.startswith(".ctc/")}
    expected = {n: s["sha256"] for n, s in new["files"].items()} | extra
    mismatch = sorted(n for n in live.keys() | expected.keys() if live.get(n) != expected.get(n))
    check(not mismatch, f"Unexpected files or hashes in {root.name}: {mismatch[:10]}")
    check(json.loads((root / STATE).read_bytes()) == new, "Installed manifest mismatch")
    check(not (root / ".ctc/updating").exists(), "Pending transaction left behind")


def rehearse(args, tmp, proxy):
    root, source, fresh, initial, writes, removals, new = prepare(args, tmp)
    endpoint = f"http://127.0.0.1:{proxy.server_address[1]}"
    env = os.environ.copy()
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY"):
        env[key] = env[key.lower()] = "" if key == "NO_PROXY" else endpoint
    env.update(TEMP=str(tmp), TMP=str(tmp), TMPDIR=str(tmp))

    def run(label, target, local, apply=False, reject=False, extra=()):
        cmd = [args.exe, "--source", local, "--target", target, "--files-only"]
        cmd.extend(extra)
        if apply:
            cmd.append("--apply")
        result = subprocess.run(cmd, cwd=tmp, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                timeout=300, encoding="utf-8", errors="replace")
        check(not proxy.attempted.is_set(), f"{label}: blocked HTTP request")
        check((0 < result.returncode < 256) if reject else result.returncode == 0,
              f"{label}: exit {result.returncode}\n{result.stdout[-1600:]}")
        print(f"{label}: exit {result.returncode}\n{result.stdout[-600:]}", flush=True)
        return result.stdout

    missing = tmp / "尚未 创建"
    run("Missing preview", missing, args.installer)
    check(not os.path.lexists(missing), "Preview created target")
    original = snapshot(root)
    run("Upgrade preview", root, source)
    check(snapshot(root) == original, "Preview changed old installation")

    changed = next(n for n in sorted(writes & initial.keys()) if not n.startswith("mods/"))
    path = root / changed
    saved = path.read_bytes()
    path.write_bytes(saved + b"\nOWNER CONFLICT\n")
    conflict = inventory(root)
    run(f"Local conflict {changed}", root, source, apply=True, reject=True)
    current = inventory(root)
    current.pop(".ctc/installer.lock", None)
    check(current == conflict and not (root / ".ctc/updating").exists(), "Conflict altered target")
    path.write_bytes(saved)

    run("Upgrade", root, source, apply=True)
    installed(root, new, {n: initial[n] for n in OWNER})
    backup, = (root / ".ctc").glob("backup-*")
    expected = {n: initial[n] for n in writes | removals | {STATE} if n in initial}
    actual = inventory(backup)
    check(all(actual.get(n) == h for n, h in expected.items()), "Incomplete backup")
    result = snapshot(root, repeat=True)
    run("Repeat", root, args.installer, apply=True)
    check(snapshot(root, repeat=True) == result, "Repeat changed files or backups")
    run("Fresh import", fresh, args.installer, apply=True)
    installed(fresh, new, {})
    if args.client_zip:
        reuse = tmp / "Client ZIP import"
        stdout = run("Full client reuse", reuse, source, apply=True, extra=("--client-zip", args.client_zip))
        check("333 of 333 mods verified" in stdout, "Incomplete client reuse")
        installed(reuse, new, {})
        # Only remove a generated fixture in the new, isolated rehearsal directory.
        item = reuse / update.ADAPTER
        check(item.resolve().is_relative_to(tmp.resolve()) and item.is_file(), "Unexpected repair fixture")
        item.unlink()
        log = run("Same-version repair", reuse, source, apply=True)
        check("REPAIR" in log and "1 add" in log, "Unexpected repair plan")
        installed(reuse, new, {})
        print("PASS: 333 local mods, no extra client files, missing adapter restored.")
    print("PASS: preview, conflict, upgrade 21/3/0, owner files, backup, repeat and fresh import.")


class Deny(BaseRequestHandler):
    def handle(self):
        self.server.attempted.set()
        try:
            self.request.sendall(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\nContent-Length: 0\r\n\r\n")
        except OSError:
            pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("exe", "previous", "installer", "full", "temp"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--client-zip", type=Path)
    args = parser.parse_args()
    for name, path in vars(args).items():
        if path is None:
            continue
        if not (path.is_dir() if name == "temp" else path.is_file()):
            parser.error(f"Invalid --{name}: {path}")
        setattr(args, name, path.resolve(strict=True))
    with tempfile.TemporaryDirectory(dir=args.temp, prefix="ctc-native-") as tmp, \
            TCPServer(("127.0.0.1", 0), Deny) as proxy:
        proxy.attempted = threading.Event()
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
