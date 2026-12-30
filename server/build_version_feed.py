"""Build an offline version feed from 1 to 512 validated installers (Python 3.11+).

python -B build_version_feed.py --installer A.zip --installer B.zip --write NEW_DIRECTORY
The parent directory must exist. Exits nonzero on failure. Does not publish.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
from zipfile import BadZipFile

import build_installer
import update

INDEX = "server-versions.json"


def version_key(version):
    if not isinstance(version, str) or not update.PACK_RELEASE.fullmatch(version):
        raise ValueError(f"Invalid version: {version!r}")
    return update.release_order(version)


def build(output, installers):
    output = Path(output).absolute()
    if os.path.lexists(output):
        raise FileExistsError(f"Output already exists: {output}")
    if not 1 <= len(installers) <= 512:
        raise ValueError("Expected 1 to 512 installers")
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".ctc-feed-") as temp:
        stage = Path(temp) / "feed"
        versions = stage / "versions"
        versions.mkdir(parents=True)
        entries = {}
        family = None
        for installer in installers:
            manifest, data = build_installer.assets(installer)
            version = manifest["version"]
            key = version_key(version)
            current = (manifest["pack"], manifest["minecraft"], update.is_beta(version))
            if family is not None and family != current:
                raise ValueError("Cannot mix packs, Minecraft versions or beta and stable releases")
            family = current
            if key in entries:
                raise ValueError(f"Duplicate version: {version}")
            folder = versions / version
            folder.mkdir()
            for name in build_installer.FEED:
                (folder / name).write_bytes(data[name])
            digest = hashlib.sha256(data[build_installer.update.MANIFEST]).hexdigest()
            entries[key] = {"version": version, "sha256": digest}
            del data

        ordered = [entries[key] for key in sorted(entries, reverse=True)]
        latest = versions / ordered[0]["version"]
        for name in build_installer.FEED:
            shutil.copyfile(latest / name, stage / name)
        index = {"format": 1, "versions": ordered}
        (stage / INDEX).write_bytes(json.dumps(index, separators=(",", ":")).encode("ascii"))
        if os.path.lexists(output):
            raise FileExistsError(f"Output already exists: {output}")
        stage.rename(output)
    return index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installer", type=Path, required=True, action="append")
    parser.add_argument("--write", type=Path, required=True, metavar="NEW_DIRECTORY")
    args = parser.parse_args()
    try:
        index = build(args.write, args.installer)
    except (ValueError, OSError, BadZipFile, build_installer.update.Error) as exc:
        parser.exit(1, f"Build failed: {exc}\n")
    versions = index["versions"]
    print(f"Built {len(versions)} version(s) in {args.write}, latest {versions[0]['version']}")


if __name__ == "__main__":
    main()
