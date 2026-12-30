"""Offline rehearsal: python -B server/rehearse_update.py --previous old.zip
--installer new-installer.zip --full new-server.zip [--temp-dir DIR] [--fresh].
Requires unchanged third-party JAR contents. Only the trusted sibling update.py
runs. No loader, server or downloads. Prints counts on success, exits nonzero
on any mismatch. All server files live in a disposable directory.
"""
import argparse
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
from zipfile import BadZipFile, ZipFile

import update

STATE = ".ctc/server-manifest.json"
BASE_ASSETS = {"README.md", "install.bat", "install.sh", "quest-writebacks.json", "update.py",
               "server-manifest.json", "server-overrides.zip"}
ASSETS = BASE_ASSETS | {update.COMPANION}


def has_companion(manifest):
    return any(spec.get("companion") for spec in manifest["files"].values())


def feed_files(manifest):
    if has_companion(manifest):
        return (update.MANIFEST, update.OVERRIDES, update.COMPANION)
    return (update.MANIFEST, update.OVERRIDES)
OWNER = ("server.properties", "ops.json", "user_jvm_args.txt", "world/marker.txt",
         "config/owner-only.txt", "mods/owner-only.jar")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def entries(bundle):
    names = bundle.namelist()
    check(len(names) == len(set(n.casefold() for n in names)), "Duplicate ZIP entries")
    return set(names)


def write(root, name, data):
    target = update.safe_path(root, name)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(data)


def installer(bundle, root):
    names = entries(bundle)
    check(update.MANIFEST in names, f"Unexpected installer entries: {names ^ BASE_ASSETS}")
    manifest = update.validate(json.loads(bundle.read(update.MANIFEST)))
    bundled_companion = has_companion(manifest)
    expected_assets = ASSETS if bundled_companion else BASE_ASSETS
    check(names == expected_assets, f"Unexpected installer entries: {names ^ expected_assets}")
    body = update.verified(bundle.read(update.OVERRIDES), manifest["overrides"])
    files = manifest["files"]
    expected = {n for n, s in files.items() if not n.startswith("mods/") or s.get("archive")}
    with ZipFile(io.BytesIO(body)) as overrides:
        check(entries(overrides) == expected, "Overrides do not match manifest paths")
        for name in expected:
            data = update.verified(overrides.read(name), files[name])
            if root:
                write(root, name, data)
    if bundled_companion:
        companion, = (n for n, s in files.items() if s.get("companion"))
        data = update.verified(bundle.read("ctc-companion.jar"), files[companion])
        if root:
            write(root, companion, data)
    if root:
        write(root, STATE, bundle.read(update.MANIFEST))
    return manifest


def inventory(root):
    return {p.relative_to(root).as_posix(): update.local_hash(p)
            for p in root.rglob("*") if p.is_file()}


def fresh_install(args, root, manifest):
    """Import exact third-party JARs locally and let the installer handle its two bundled JARs."""
    files = manifest["files"]
    count = 0
    with ZipFile(args.full) as full:
        for name, spec in files.items():
            if name.startswith("mods/") and not (spec.get("archive") or spec.get("companion")):
                write(root, ".ctc/imports/" + Path(name).name, update.verified(full.read(name), spec))
                count += 1
    options = argparse.Namespace(source=str(args.installer.resolve()), target=root, previous=None,
                                 adopt=False, install_neoforge=False, apply=True, interactive=False,
                                 expect_version=manifest["version"])
    update.run(options)
    actual = {n: h for n, h in inventory(root).items() if not n.startswith(".ctc/")}
    check(actual == {n: s["sha256"] for n, s in files.items()}, "Fresh install differs from full ZIP")
    check(json.loads((root / STATE).read_bytes()) == manifest, "Fresh installation record mismatch")
    print(f"Fresh files-only install OK: {count} local imports, {len(files)} managed files.")


def rehearse(args, tmp):
    root, source = tmp / "target", tmp / "release"
    root.mkdir()
    source.mkdir()
    with ZipFile(args.previous) as previous, ZipFile(args.installer) as candidate:
        old = installer(previous, root)
        new = installer(candidate, None)
        for name in ("update.py", "quest-writebacks.json"):
            local = Path(__file__).with_name(name).read_text(encoding="utf-8")
            check(candidate.read(name).decode("utf-8").replace("\r\n", "\n") == local,
                  f"Installer differs from checkout: {name}")
        for name in feed_files(new):
            write(source, name, candidate.read(name))

    before = {n: s["sha256"] for n, s in old["files"].items()}
    after = {n: s["sha256"] for n, s in new["files"].items()}
    writes = {n for n in after if before.get(n) != after[n]}
    removals = before.keys() - after.keys()
    check(writes or removals, "No managed file changes to rehearse")
    with ZipFile(args.full) as full:
        managed = entries(full)
        check(managed == after.keys(), f"Full ZIP path mismatch: {managed ^ after.keys()}")
        jars = {h: n for n, h in after.items() if n.startswith("mods/")}
        for name, spec in old["files"].items():
            if name.startswith("mods/") and not (spec.get("archive") or spec.get("companion")):
                check(before[name] in jars, f"Old JAR unavailable offline: {name}")
                write(root, name, update.verified(full.read(jars[before[name]]), spec))
        for name in managed:
            update.verified(full.read(name), new["files"][name])

    for name in OWNER:
        write(root, name, b"owner fixture")
    initial = inventory(root)
    check(all(initial.get(n) == h for n, h in before.items()), "Old installation mismatch")
    options = argparse.Namespace(source=str(source), target=root, previous=None, adopt=False,
                                 install_neoforge=False, apply=False, interactive=False,
                                 expect_version=new["version"])
    with patch.object(update, "get", side_effect=RuntimeError("Network disabled")), \
            patch.object(update, "install_loader", side_effect=RuntimeError("Loader disabled")):
        if args.fresh:
            fresh_install(args, tmp / "fresh", new)
        update.run(options)
        check(inventory(root) == initial, "Preview changed target")
        options.interactive = True
        with patch("builtins.input", return_value="y") as confirm:
            update.run(options)
            confirm.assert_called_once()
        check(json.loads((root / STATE).read_bytes()) == new, "Installed manifest mismatch")
        backup, = (root / ".ctc").glob("backup-*")
        expected_backup = {n: initial[n] for n in (writes | removals | {STATE}) if n in initial}
        check(inventory(backup) == expected_backup, "Backup mismatch")
        result = inventory(root)
        live = {n: h for n, h in result.items() if not n.startswith(".ctc/")}
        check(live == after | {n: initial[n] for n in OWNER}, "Managed or owner file mismatch")
        options.interactive = False
        options.apply = True
        update.run(options)
        check(inventory(root) == result and list((root / ".ctc").glob("backup-*")) == [backup],
              "Repeat run changed files or backups")
        check(not (root / ".ctc/updating").exists(), "Lock left behind")
    print(f"{old['version']} -> {new['version']}: {len(writes)} writes, {len(removals)} removals, "
          f"{len(after)} managed files. Preview, confirmation, backup, owner files and repeat OK.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("--previous", "--installer", "--full"):
        parser.add_argument(flag, type=Path, required=True)
    parser.add_argument("--fresh", action="store_true", help="also test a files-only install with local JAR imports")
    parser.add_argument("--temp-dir", type=Path,
                        default=Path(__file__).resolve().parents[1] / "outputs/rehearsal-tests")
    args = parser.parse_args()
    try:
        args.temp_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.temp_dir.resolve(), prefix="ctc-") as tmp:
            rehearse(args, Path(tmp))
    except (OSError, ValueError, KeyError, BadZipFile, update.Error, RuntimeError, AssertionError) as exc:
        sys.exit(f"Rehearsal failed: {exc}")
