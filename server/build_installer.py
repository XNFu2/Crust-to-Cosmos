"""Python 3.11+, Go 1.25. Build offline from a pre-checked lightweight ZIP or feed directory.

python -B build_installer.py (--installer FILE.zip | --feed DIR) --write NEW_DIRECTORY [--source HTTPS_DIRECTORY]
python -B build_installer.py (--installer FILE.zip | --feed DIR) --bridge-kit KIT.zip --write-bridge NEW_DIRECTORY [--source HTTPS_DIRECTORY]
Exits nonzero on error. Does not publish. Only feed/ contents go to the branch root.
"""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile

from rehearse_update import check, feed_files, installer as validate_zip, update

HERE = Path(__file__).resolve().parent
WINDOWS = "CTC-Server-Installer-Windows-x64.exe"
LINUX = "CTC-Server-Installer-Linux-x64"
BRIDGE_WINDOWS = "CTC-Server-Installer-Bridge-Windows-x64.exe"
BRIDGE_LINUX = "CTC-Server-Installer-Bridge-Linux-x64"
SUMS = "SHA256SUMS.txt"
FEED = (update.MANIFEST, update.OVERRIDES, update.COMPANION)
FILES = sorted([WINDOWS, LINUX, *("feed/" + name for name in FEED)])
BRIDGE_PINS = {
    update.RECEIVER: "5771e3f56a24265ccc5b6030dfd32cfa6279ee467eb2211012c5dead8c10156b",
    update.ADAPTER: "b21fd31ba0ffd207f2f4941fe486cbe27a0b2cfbd1bfbd680133716a8b4c7bcd",
}


def feed_names(manifest):
    return feed_files(manifest)


def output_files(manifest):
    return sorted([WINDOWS, LINUX, *("feed/" + name for name in feed_names(manifest))])


def _validate_feed_assets(manifest, data):
    body = update.verified(data[update.OVERRIDES], manifest["overrides"])
    files = manifest["files"]
    expected = {n for n, s in files.items() if not n.startswith("mods/") or s.get("archive")}
    with ZipFile(io.BytesIO(body)) as overrides:
        names = overrides.namelist()
        check(len(names) == len({n.casefold() for n in names}), "Duplicate overrides entries")
        check(set(names) == expected, "Overrides do not match manifest paths")
        for name in expected:
            update.verified(overrides.read(name), files[name])
    ctc_mods = []
    for name, spec in files.items():
        if name.startswith("mods/crust_to_cosmos-"):
            ctc_mods.append((name, spec))
        if spec.get("companion"):
            check(spec["companion"] is True and name.startswith("mods/crust_to_cosmos-")
                  and "curseforge" not in spec, "Invalid companion source")
            check(update.COMPANION in data, "Missing bundled companion JAR")
            check(hashlib.sha1(data[update.COMPANION]).hexdigest() == spec["sha1"],
                  "Companion SHA-1 mismatch")
    check(len(ctc_mods) == 1, "Expected one crust_to_cosmos entry")
    _, ctc_spec = ctc_mods[0]
    if not ctc_spec.get("companion"):
        check("curseforge" in ctc_spec and update.COMPANION not in data,
              "Online companion must use CurseForge without bundling ctc-companion.jar")
    return manifest, data


def assets_from_feed(feed_dir):
    root = Path(feed_dir).absolute()
    check(root.is_dir() and not root.is_symlink() and root.resolve() == root,
          f"Missing or redirected feed directory: {root}")
    manifest_path = root / update.MANIFEST
    check(manifest_path.is_file() and not manifest_path.is_symlink(), f"Missing {update.MANIFEST}")
    manifest = update.validate(json.loads(manifest_path.read_bytes()))
    names = feed_names(manifest)
    check({p.name for p in root.iterdir()} == set(names), f"Unexpected feed inventory: {root}")
    data = {}
    for name in names:
        path = root / name
        info = path.lstat()
        check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"Expected regular file: {name}")
        data[name] = path.read_bytes()
    return _validate_feed_assets(manifest, data)


def assets(installer):
    with ZipFile(installer) as bundle:
        manifest = validate_zip(bundle, None)
        names = feed_names(manifest)
        data = {name: bundle.read(name) for name in names}
    return _validate_feed_assets(manifest, data)


def load_assets(source_path, *, is_feed=False):
    return assets_from_feed(source_path) if is_feed else assets(source_path)


def read_bridge_kit(kit):
    result = {}
    with ZipFile(kit) as z:
        for name, expected in BRIDGE_PINS.items():
            entry = "server/" + name
            check(z.namelist().count(entry) == 1, f"Missing or duplicate Bridge file: {entry}")
            data = z.read(entry)
            check(hashlib.sha256(data).hexdigest() == expected, f"Bridge SHA-256 mismatch: {entry}")
            result[Path(name).name] = data
    return result


def checksums(root, files=FILES):
    return "".join(f"{update.local_hash(root / name)}  {name}\n" for name in files).encode("ascii")


def directory(path, expected):
    check(path.is_dir() and not path.is_symlink() and path.resolve() == path.absolute(),
          f"Missing or redirected directory: {path}")
    check({p.name for p in path.iterdir()} == expected, f"Unexpected inventory: {path}")


def _check_pe(path):
    with path.open("rb") as stream:
        dos = stream.read(64)
        check(len(dos) == 64 and dos[:2] == b"MZ", "Invalid DOS header")
        stream.seek(int.from_bytes(dos[60:], "little"))
        pe = stream.read(26)
        check(pe[:6] == b"PE\0\0\x64\x86" and pe[24:] == b"\x0b\x02"
              and pe[22] & 2 and not pe[23] & 32, "Expected PE32+ AMD64 executable")


def _check_elf(path):
    with path.open("rb") as stream:
        elf = stream.read(64)
        check(len(elf) == 64 and elf[:7] == b"\x7fELF\x02\x01\x01"
              and elf[16:20] == b"\x02\0\x3e\0", "Expected ELF64 x86-64 executable")


def verify_output(output, installer, *, is_feed=False):
    """Return the matching manifest after offline structural and byte checks.

    Checksums detect changes, not the provenance or behavior of either executable.
    """
    manifest, data = load_assets(installer, is_feed=is_feed)
    names = feed_names(manifest)
    files = output_files(manifest)
    root = Path(output).absolute()
    directory(root, {WINDOWS, LINUX, SUMS, "feed"})
    directory(root / "feed", set(names))
    for name in [*files, SUMS]:
        info = (root / name).lstat()
        check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"Expected regular file: {name}")
    check((root / SUMS).read_bytes() == checksums(root, files), "SHA256SUMS.txt mismatch")
    _check_pe(root / WINDOWS)
    _check_elf(root / LINUX)
    for name, body in data.items():
        check((root / "feed" / name).read_bytes() == body, f"Feed mismatch: {name}")
    return manifest


def verify_bridge_output(output):
    root = Path(output).absolute()
    files = sorted([BRIDGE_WINDOWS, BRIDGE_LINUX])
    directory(root, {BRIDGE_WINDOWS, BRIDGE_LINUX, SUMS})
    for name in [*files, SUMS]:
        info = (root / name).lstat()
        check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"Expected regular file: {name}")
    check((root / SUMS).read_bytes() == checksums(root, files), "SHA256SUMS.txt mismatch")
    _check_pe(root / BRIDGE_WINDOWS)
    _check_elf(root / BRIDGE_LINUX)


def linker_flags(source):
    reviews = HERE / update.QUEST_REVIEW
    update.quest_reviews(reviews)
    flags = "-s -w -X main.reviewData=" + base64.b64encode(reviews.read_bytes()).decode("ascii")
    if source is not None:
        url = urlsplit(source)
        check(re.fullmatch(r"https://[A-Za-z0-9._~:/%+\[\]-]{1,4087}", source)
              and url.hostname and url.port != 0 and not url.netloc.endswith(":")
              and not re.search(r"%(?![0-9a-fA-F]{2})", source),
              "Expected public HTTPS directory without credentials, query or fragment")
        flags += " -X main.defaultSource=" + source.rstrip("/")
    return flags


def build(output, installer, source=None, *, is_feed=False):
    output = Path(output).absolute()
    check(not os.path.lexists(output), f"Output already exists: {output}")
    flags = linker_flags(source)
    manifest, data = load_assets(installer, is_feed=is_feed)
    files = output_files(manifest)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".ctc-build-") as temp:
        stage = Path(temp) / "output"
        (stage / "feed").mkdir(parents=True)
        for name, body in data.items():
            (stage / "feed" / name).write_bytes(body)
        for system, name in (("windows", WINDOWS), ("linux", LINUX)):
            env = dict(os.environ, CGO_ENABLED="0", GOOS=system, GOARCH="amd64", GOAMD64="v1",
                       GOTOOLCHAIN="local", GOPROXY="off", GOWORK="off", GOFLAGS="")
            subprocess.run(["go", "build", "-trimpath", "-buildvcs=false", "-ldflags", flags,
                            "-o", str(stage / name), "."], cwd=HERE / "installer", env=env, check=True)
        (stage / SUMS).write_bytes(checksums(stage, files))
        manifest = verify_output(stage, installer, is_feed=is_feed)
        check(not os.path.lexists(output), f"Output already exists: {output}")
        stage.rename(output)
    return manifest


def build_bridge(output, bridge_kit, source=None):
    output = Path(output).absolute()
    check(not os.path.lexists(output), f"Output already exists: {output}")
    flags = linker_flags(source)
    embedded = read_bridge_kit(bridge_kit)
    files = sorted([BRIDGE_WINDOWS, BRIDGE_LINUX])
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".ctc-bridge-build-") as temp:
        src = Path(temp) / "installer"
        shutil.copytree(HERE / "installer", src, ignore=shutil.ignore_patterns("bridge_assets"))
        assets_dir = src / "bridge_assets"
        assets_dir.mkdir()
        for name, body in embedded.items():
            (assets_dir / name).write_bytes(body)
        stage = Path(temp) / "output"
        stage.mkdir()
        for system, name in (("windows", BRIDGE_WINDOWS), ("linux", BRIDGE_LINUX)):
            env = dict(os.environ, CGO_ENABLED="0", GOOS=system, GOARCH="amd64", GOAMD64="v1",
                       GOTOOLCHAIN="local", GOPROXY="off", GOWORK="off", GOFLAGS="")
            subprocess.run(["go", "build", "-tags", "bridge", "-trimpath", "-buildvcs=false",
                            "-ldflags", flags, "-o", str(stage / name), "."], cwd=src, env=env, check=True)
        (stage / SUMS).write_bytes(checksums(stage, files))
        verify_bridge_output(stage)
        check(not os.path.lexists(output), f"Output already exists: {output}")
        stage.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    src_group = parser.add_mutually_exclusive_group(required=True)
    src_group.add_argument("--installer", type=Path)
    src_group.add_argument("--feed", type=Path)
    parser.add_argument("--write", type=Path, metavar="NEW_DIRECTORY")
    parser.add_argument("--bridge-kit", type=Path)
    parser.add_argument("--write-bridge", type=Path, metavar="NEW_DIRECTORY")
    parser.add_argument("--source", metavar="HTTPS_DIRECTORY")
    args = parser.parse_args()
    if not args.write and not args.write_bridge:
        parser.error("Specify --write and/or --write-bridge")
    if bool(args.bridge_kit) != bool(args.write_bridge):
        parser.error("--bridge-kit and --write-bridge must be used together")
    try:
        src = args.feed if args.feed else args.installer
        is_feed = args.feed is not None
        if args.write:
            manifest = build(args.write, src, args.source, is_feed=is_feed)
            count = len(output_files(manifest))
            print(f"Verified {manifest['version']} in {args.write} ({count} SHA-256 checks). Nothing published.")
            print(f"Linux: chmod +x {LINUX}")
        if args.write_bridge:
            build_bridge(args.write_bridge, args.bridge_kit, args.source)
            print(f"Verified Bridge edition in {args.write_bridge} (2 SHA-256 checks). Nothing published.")
            print(f"Linux: chmod +x {BRIDGE_LINUX}")
    except (ValueError, OSError, BadZipFile, update.Error, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Build failed: {exc}\n")


if __name__ == "__main__":
    main()
