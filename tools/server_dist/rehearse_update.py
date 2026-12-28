"""Rehearse a configuration-only update against a stopped server's managed files.
Example: python -B tools/server_dist/rehearse_update.py --server SERVER --release RELEASE
Writes only to a temporary copy. No server startup, world access or mod downloads.
"""
import argparse
import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pack/server"))
import update

STATE = ".ctc/" + update.MANIFEST


def check(ok, message):
    if not ok:
        raise update.Error(message)


def rehearse(server, release):
    old = update.validate(json.loads(update.safe_path(server, STATE).read_bytes()))
    new = update.validate(json.loads(update.safe_path(release, update.MANIFEST).read_bytes()))
    check(not update.safe_path(server, ".ctc/updating").exists(), "The server has an update lock.")
    check(old["neoforge"] == new["neoforge"], "Loader migration requires a separate test.")
    with zipfile.ZipFile(release / "ctc-server.zip") as bundle:
        for file in (Path(update.__file__), Path(update.__file__).with_name(update.QUEST_REVIEW)):
            check(bundle.read(file.name).decode("utf-8").replace("\r\n", "\n") == file.read_text(encoding="utf-8"),
                  f"Installer differs from the checkout: {file.name}")
    paths = set(old["files"]) | set(new["files"]) | {STATE}
    reviewed = update.quest_reviews(Path(update.__file__).with_name(update.QUEST_REVIEW))
    snapshot = {}
    fetch, remove = update.plan(server, old["files"], new["files"], snapshot, reviewed)
    check(not any(n.startswith("mods/") for n in fetch + remove), "JAR changes require a separate test.")
    snapshot[STATE] = update.local_hash(server / STATE)

    with tempfile.TemporaryDirectory(prefix="ctc-rehearsal-") as tmp:
        root = Path(tmp).resolve()
        check(not root.is_relative_to(server), "Use a temporary directory outside the server.")
        for name in paths:
            if snapshot[name] is not None:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(update.safe_path(server, name), target)
                check(update.local_hash(target) == snapshot[name], f"File changed while copying: {name}")
        fixtures = ("server.properties", "user_jvm_args.txt", "ops.json", "world/marker.txt")
        for name in fixtures:
            (root / name).parent.mkdir(exist_ok=True)
            (root / name).write_bytes(b"owner fixture")
        args = argparse.Namespace(target=root, source=str(release), previous=None, adopt=False,
                                  apply=True, install_neoforge=False, expect_version=new["version"])
        with patch.object(update, "get", side_effect=update.Error("Network access disabled")), \
                contextlib.redirect_stdout(io.StringIO()):
            update.run(args)
            check(json.loads((root / STATE).read_bytes()) == new, "Installed manifest mismatch")
            backups = list((root / ".ctc").glob("backup-*"))
            changed = bool(fetch or remove or old != new)
            check(len(backups) == int(changed), "Unexpected backup count")
            if changed:
                for name in fetch + remove + [STATE]:
                    check(update.local_hash(backups[0] / name) == snapshot[name], f"Backup mismatch: {name}")
            after = {n: update.local_hash(root / n) for n in paths}
            for name in paths - {STATE}:
                expected = new["files"][name]["sha256"] if name in fetch else None if name in remove else snapshot[name]
                check(after[name] == expected, f"Unexpected contents: {name}")
            update.run(args)
            check(list((root / ".ctc").glob("backup-*")) == backups, "Second run created another backup")
            for name in fixtures:
                check((root / name).read_bytes() == b"owner fixture", f"Owner file changed: {name}")
            for name in paths:
                check(update.local_hash(root / name) == after[name], f"Second run changed {name}")
                check(update.local_hash(update.safe_path(server, name)) == snapshot[name], f"Source changed: {name}")
    print(f"{old['version']} -> {new['version']}: {len(fetch)} writes, {len(remove)} removals, "
          f"{len(paths)-1} managed paths checked. Backup and repeat run OK. Source unchanged.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", type=Path, required=True, help="stopped server with an existing manifest")
    parser.add_argument("--release", type=Path, required=True, help="local candidate release directory")
    options = parser.parse_args()
    try:
        rehearse(options.server.resolve(strict=True), options.release.resolve(strict=True))
    except (OSError, ValueError, KeyError, update.Error, zipfile.BadZipFile) as exc:
        sys.exit(f"Rehearsal aborted: {exc}")
