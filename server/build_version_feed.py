"""Build an offline version feed from 1 to 512 validated feed directories (Python 3.11+).

python -B build_version_feed.py --feed versions/<old> --feed versions/<new> --write NEW_DIRECTORY
The parent directory must exist. Exits nonzero on failure. Does not publish.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

import build_installer
import ctc_manifest as ctc

INDEX = "server-versions.json"


def version_key(version):
    if not isinstance(version, str) or not ctc.PACK_RELEASE.fullmatch(version):
        raise ValueError(f"Invalid version: {version!r}")
    return ctc.release_order(version)


def build(output, feeds):
    output = Path(output).absolute()
    if os.path.lexists(output):
        raise FileExistsError(f"Output already exists: {output}")
    if not 1 <= len(feeds) <= 512:
        raise ValueError("Expected 1 to 512 feed directories")
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".ctc-feed-") as temp:
        stage = Path(temp) / "feed"
        versions = stage / "versions"
        versions.mkdir(parents=True)
        entries = {}
        family = None
        for path in feeds:
            manifest, data = build_installer.assets_from_feed(path)
            version = manifest["version"]
            key = version_key(version)
            current = (manifest["pack"], manifest["minecraft"], ctc.is_beta(version))
            if family is not None and family != current:
                raise ValueError("Cannot mix packs, Minecraft versions or beta and stable releases")
            family = current
            if key in entries:
                raise ValueError(f"Duplicate version: {version}")
            folder = versions / version
            folder.mkdir()
            for name, body in data.items():
                (folder / name).write_bytes(body)
            digest = hashlib.sha256(data[ctc.MANIFEST]).hexdigest()
            entries[key] = {"version": version, "sha256": digest, "files": tuple(data)}
            del data

        ordered_keys = sorted(entries, reverse=True)
        latest_entry = entries[ordered_keys[0]]
        latest = versions / latest_entry["version"]
        for name in latest_entry["files"]:
            shutil.copyfile(latest / name, stage / name)
        ordered = [{"version": entries[key]["version"], "sha256": entries[key]["sha256"]}
                   for key in ordered_keys]
        index = {"format": 1, "versions": ordered}
        (stage / INDEX).write_bytes(json.dumps(index, separators=(",", ":")).encode("ascii"))
        if os.path.lexists(output):
            raise FileExistsError(f"Output already exists: {output}")
        stage.rename(output)
    return index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", type=Path, action="append", default=[])
    parser.add_argument("--write", type=Path, required=True, metavar="NEW_DIRECTORY")
    args = parser.parse_args()
    if not args.feed:
        parser.error("Specify at least one --feed directory")
    try:
        index = build(args.write, args.feed)
    except (ValueError, OSError, ctc.Error) as exc:
        parser.exit(1, f"Build failed: {exc}\n")
    versions = index["versions"]
    print(f"Built {len(versions)} version(s) in {args.write}, latest {versions[0]['version']}")


if __name__ == "__main__":
    main()
