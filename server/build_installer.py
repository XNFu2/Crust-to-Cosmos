"""Python 3.11+, Go 1.25. Build offline from a pre-checked lightweight ZIP.

python -B build_installer.py --installer FILE.zip --write NEW_DIRECTORY [--source HTTPS_DIRECTORY]
Exits nonzero on error. Does not publish. Only feed/ contents go to the branch root.
"""
import argparse
import base64
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile

from rehearse_update import check, installer as validate_zip, update

HERE = Path(__file__).resolve().parent
WINDOWS = "CTC-Server-Installer-Windows-x64.exe"
LINUX = "CTC-Server-Installer-Linux-x64"
SUMS = "SHA256SUMS.txt"
FEED = (update.MANIFEST, update.OVERRIDES, update.COMPANION)
FILES = sorted([WINDOWS, LINUX, *("feed/" + name for name in FEED)])


def assets(installer):
    with ZipFile(installer) as bundle:
        manifest = validate_zip(bundle, None)
        data = {name: bundle.read(name) for name in FEED}
    for name, spec in manifest["files"].items():
        if spec.get("companion"):
            check(spec["companion"] is True and name.startswith("mods/crust_to_cosmos-")
                  and "curseforge" not in spec, "Invalid companion source")
            check(hashlib.sha1(data[update.COMPANION]).hexdigest() == spec["sha1"],
                  "Companion SHA-1 mismatch")
    return manifest, data


def checksums(root):
    return "".join(f"{update.local_hash(root / name)}  {name}\n" for name in FILES).encode("ascii")


def directory(path, expected):
    check(path.is_dir() and not path.is_symlink() and path.resolve() == path.absolute(),
          f"Missing or redirected directory: {path}")
    check({p.name for p in path.iterdir()} == expected, f"Unexpected inventory: {path}")


def verify_output(output, installer):
    """Return the matching manifest after offline structural and byte checks.

    Checksums detect changes, not the provenance or behavior of either executable.
    """
    root = Path(output).absolute()
    directory(root, {WINDOWS, LINUX, SUMS, "feed"})
    directory(root / "feed", set(FEED))
    for name in [*FILES, SUMS]:
        info = (root / name).lstat()
        check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"Expected regular file: {name}")
    check((root / SUMS).read_bytes() == checksums(root), "SHA256SUMS.txt mismatch")
    with (root / WINDOWS).open("rb") as stream:
        dos = stream.read(64)
        check(len(dos) == 64 and dos[:2] == b"MZ", "Invalid DOS header")
        stream.seek(int.from_bytes(dos[60:], "little"))
        pe = stream.read(26)
        check(pe[:6] == b"PE\0\0\x64\x86" and pe[24:] == b"\x0b\x02"
              and pe[22] & 2 and not pe[23] & 32, "Expected PE32+ AMD64 executable")
    with (root / LINUX).open("rb") as stream:
        elf = stream.read(64)
        check(len(elf) == 64 and elf[:7] == b"\x7fELF\x02\x01\x01"
              and elf[16:20] == b"\x02\0\x3e\0", "Expected ELF64 x86-64 executable")
    manifest, data = assets(installer)
    for name, body in data.items():
        check((root / "feed" / name).read_bytes() == body, f"Feed mismatch: {name}")
    return manifest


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


def build(output, installer, source=None):
    output = Path(output).absolute()
    check(not os.path.lexists(output), f"Output already exists: {output}")
    flags = linker_flags(source)
    _, data = assets(installer)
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
        (stage / SUMS).write_bytes(checksums(stage))
        manifest = verify_output(stage, installer)
        check(not os.path.lexists(output), f"Output already exists: {output}")
        stage.rename(output)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installer", type=Path, required=True)
    parser.add_argument("--write", type=Path, required=True, metavar="NEW_DIRECTORY")
    parser.add_argument("--source", metavar="HTTPS_DIRECTORY")
    args = parser.parse_args()
    try:
        manifest = build(args.write, args.installer, args.source)
    except (ValueError, OSError, BadZipFile, update.Error, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Build failed: {exc}\n")
    print(f"Verified {manifest['version']} in {args.write} (5 SHA-256 checks). Nothing published.")
    print(f"Linux: chmod +x {LINUX}")


if __name__ == "__main__":
    main()
