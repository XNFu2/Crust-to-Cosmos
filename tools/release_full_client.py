"""Embed local JARs in a checked CTC client ZIP. Preview by default.

python -B tools/release_full_client.py CLIENT.zip [--format prism|curseforge|both] [--write NEW_DIR]
Use Prism-Full for fresh Prism imports and the ordinary ZIP for future updates.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED

import pack_version
import prism_full
from release_check import _entries, _inventory, _require, _same

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(source, target, manifest, additions):
    original = _entries(source)
    _require(not original.intersection(additions), "JAR already embedded")
    with ZipFile(target, "x", ZIP_DEFLATED, compresslevel=1) as out:
        for name in source.namelist():
            if name == "manifest.json":
                out.writestr(name, json.dumps(manifest, ensure_ascii=False, indent=2).encode())
            else:
                out.writestr(name, source.read(name))
        for name, path in sorted(additions.items()):
            out.write(path, name)

    # Read every member back, including the original local JAR and icon.
    with ZipFile(target) as result:
        _same(_entries(result), original | additions.keys(), "Full client ZIP")
        _same(set(result.namelist()), set(source.namelist()) | additions.keys(), "ZIP paths")
        _require(json.loads(result.read("manifest.json")) == manifest, "Manifest differs")
        for name in original - {"manifest.json"}:
            _require(result.read(name) == source.read(name), f"Changed original file: {name}")
        for name, path in additions.items():
            with result.open(name) as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            _require(digest == sha256(path), f"Wrong JAR: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", type=Path, help="original ZIP beside SHA256SUMS.txt")
    parser.add_argument("--format", choices=("prism", "curseforge", "both"), default="prism",
                        help="Prism instance (default), legacy CurseForge Full or both")
    parser.add_argument("--write", type=Path, help="create a new output directory")
    args = parser.parse_args()
    client = args.client.resolve(strict=True)
    sums = client.with_name("SHA256SUMS.txt").read_text("utf-8-sig").splitlines()
    _require(f"{sha256(client)}  {client.name}" in sums, "Source checksum missing or incorrect")
    pack_version.verify(client, ROOT, pack_version.read_version(ROOT))
    sync = json.loads((ROOT / "pack/sync-manifest.json").read_text("utf-8-sig"))
    indexed, jars, raw = _inventory(ROOT / "minecraft", sync)
    with ZipFile(client) as source:
        manifest = json.loads(source.read("manifest.json"))
        _require(manifest["overrides"] == "overrides", "Unexpected overrides path")
        files = manifest["files"]
        pairs = {(f["projectID"], f["fileID"]) for f in files if f["required"] is True}
        _require(len(pairs) == len(files), "Duplicate or optional mod")
        _same(pairs, set(indexed.values()), "CurseForge project/file pairs")
        embedded = {n for n in _entries(source) if n.startswith("overrides/mods/")}
        _same(embedded, {"overrides/" + n for n in raw}, "Original local JARs")
        for name, path in raw.items():
            _require(source.read("overrides/" + name) == path.read_bytes(), f"Wrong local JAR: {name}")
        additions = {"overrides/mods/" + name: jars[name] for name in indexed}
        index_dir = ROOT / "minecraft/mods/.index"
        print(f"{len(indexed)} verified imports + {len(raw)} embedded = {len(jars)} JARs")
        if args.format in ("prism", "both"):
            print(f"Prism-Full: preserve {len(files)} CurseForge references and include their indexes")
        if args.format in ("curseforge", "both"):
            print("Client-Full: legacy CurseForge format without download references")
        if not args.write:
            if args.format in ("prism", "both"):
                prism_full.layout(source, manifest, additions, index_dir)
            return
        output = args.write.resolve()
        if output.exists() or args.write.is_symlink() or output.is_relative_to(ROOT / "minecraft"):
            parser.error("Use a new directory outside the live instance's minecraft folder")
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent, prefix=".ctc-full-") as temp:
            stage = Path(temp) / "result"
            stage.mkdir()
            if args.format in ("prism", "both"):
                prism_full.build(source, stage / f"{client.stem}-Prism-Full.zip", manifest, additions, index_dir)
            if args.format in ("curseforge", "both"):
                build(source, stage / f"{client.stem}-Client-Full.zip", dict(manifest, files=[]), additions)
            checksums = "".join(f"{sha256(p)}  {p.name}\n" for p in sorted(stage.glob("*.zip")))
            (stage / "SHA256SUMS.txt").write_text(checksums, "utf-8", newline="\n")
            stage.rename(output)
            print(f"Verified {output}\n{checksums}", end="")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, BadZipFile) as error:
        sys.exit(f"Full client failed: {error}")
