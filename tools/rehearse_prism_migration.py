"""Offline regression with the two original CTC releases. No live instance input.

python -X utf8 -B tools/rehearse_prism_migration.py PROGRAM NORMAL1 FULL1 NORMAL2 FULL2
    --scratch BENCHMARK_DIR [--index pack/mods]

Executes the local migration binary inside disposable instances in BENCHMARK_DIR.
Requires adjacent checksums. Returns 1 on a mismatch, 2 for usage errors.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from build_prism_migration import ROOT, RELEASES
from check_prism_clients import checked_pair, inspect_records
from release_check import _require

TAG = "kubejs/data/blueprint/tags/trim_material/generates_overrides.json"
BACKUP = "ctc-prism-backup.json"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def snapshot(root):
    return {p.relative_to(root).as_posix(): digest(p) for p in root.rglob("*") if p.is_file()}


def populate(root, program, archive, pair, indexed):
    game = root / ("minecraft" if not indexed else ".minecraft")
    (root / "flame").mkdir()
    (root / "instance.cfg").write_bytes(b"[General]\nConfigVersion=1.3\nInstanceType=OneSix\n"
                                        b"ManagedPack=true\nManagedPackType=flame\n")
    with ZipFile(archive) as z:
        (root / "flame/manifest.json").write_bytes(z.read("manifest.json"))
        for rel in pair.content:
            target = game / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open("overrides/" + rel) as source, target.open("xb") as out:
                shutil.copyfileobj(source, out)
    names = sorted(pair.content)
    if not indexed:
        names[names.index(TAG)] = "json"  # Observed on the fresh Prism 12 import.
    else:
        index = game / "mods/.index"
        index.mkdir()
        (index / "extra.pw.toml").write_bytes(b"# personal index\n")
        (game / "mods/extra.jar").write_bytes(b"personal mod")
        (game / "options.txt").write_bytes(b"personal options")
    (root / "flame/overrides.txt").write_bytes(("\n".join(names) + "\n").encode())
    shutil.copy(program, root / program.name)
    return game


def simulate(root, game, first, second, ordinary):
    # Model only the all-unchanged-CurseForge-fileIDs case, without launching Prism.
    _require(first.ids == second.ids and first.downloads == second.downloads, "Expected identical downloads")
    before = snapshot(game)
    for name in (root / "flame/overrides.txt").read_text("utf-8").splitlines():
        del before[name]
    _require(before.keys() == first.downloads, "Incorrect retained mods")
    with ZipFile(ordinary) as z:
        for name in z.namelist():
            if name.startswith("overrides/") and not name.endswith("/"):
                before[name.removeprefix("overrides/")] = hashlib.sha256(z.read(name)).hexdigest()
        (root / "flame/manifest.json").write_bytes(z.read("manifest.json"))
    new_records = sorted(second.content.keys() - second.downloads)
    (root / "flame/overrides.txt").write_bytes(("\n".join(new_records) + "\n").encode())
    _require(before == second.content, "Simulated update differs from target")
    print(f"Beta.1 -> Beta.2  离线推演复用 {len(first.downloads)} 项，目标 {len(before)} 项 SHA-256 全部一致")


def rehearse(root, program, archive, pair, *, upgrade=None):
    game = populate(root, program, archive, pair, indexed=not upgrade)
    binary = root / program.name
    original = snapshot(root)

    def run(*args, answer=None, error=False):
        cmd = [binary] if answer else [binary, "-instance", game, *args]
        proc = subprocess.run(cmd, cwd=root, capture_output=True, input=answer or b"", timeout=180)
        _require(proc.returncode == int(error), f"{args!r}: {(proc.stdout + proc.stderr).decode('utf-8', 'replace')}")

    run()
    run(answer=b"NO\n\n")
    _require(snapshot(root) == original, "Preview or cancellation changed files")
    if upgrade:
        run(answer=b"YES\n\n")
    else:
        run("-apply")
    _require(inspect_records(root, pair), "Incorrect converted records")
    converted = snapshot(root)
    _require(converted.keys() - original.keys() == {BACKUP}
             and {n for n, h in original.items() if converted.get(n) != h} ==
             {"flame/manifest.json", "flame/overrides.txt"}, "Unexpected change")
    run("-apply")
    _require(snapshot(root) == converted, "Migration is not idempotent")
    run("-rollback")
    _require(snapshot(root) == {**original, BACKUP: converted[BACKUP]}, "Rollback mismatch")
    run("-apply")
    _require(snapshot(root) == converted, "Repeat conversion mismatch")
    print(pair.manifest["version"], "预览、取消、迁移、重复、恢复、再次转换通过，游戏目录未改变", flush=True)
    if upgrade:
        simulate(root, game, pair, *upgrade)
        after = snapshot(root / "flame")
        run("-rollback", error=True)
        _require(snapshot(root / "flame") == after and inspect_records(root, upgrade[0]),
                 "Unexpected rollback after upgrade")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("program", type=Path)
    parser.add_argument("archives", nargs=4, type=Path)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--index", type=Path, default=ROOT / "pack/mods")
    args = parser.parse_args()
    program = args.program.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    _require(scratch.is_dir() and not scratch.is_relative_to(ROOT), "Use an external benchmark directory")
    sums = program.with_name("SHA256SUMS.txt").read_text("utf-8-sig").splitlines()
    _require(f"{digest(program)}  {program.name}" in sums, "Unverified migration executable")
    a, b, c, d = args.archives
    old = checked_pair(a, b, args.index, trusted=RELEASES["0.2.0-beta.1"])
    new = checked_pair(c, d, args.index, trusted=RELEASES["0.2.0-beta.2"])
    with TemporaryDirectory(dir=scratch, prefix="ctc-prism-1-") as tmp:
        rehearse(Path(tmp), program, b, old, upgrade=(new, c))
    with TemporaryDirectory(dir=scratch, prefix="ctc-prism-2-") as tmp:
        rehearse(Path(tmp), program, d, new)
    print("PASS", program.name)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, BadZipFile, subprocess.SubprocessError) as exc:
        sys.exit(f"Prism migration rehearsal failed: {exc}")
