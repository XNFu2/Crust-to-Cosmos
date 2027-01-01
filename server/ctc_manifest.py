"""Shared release-manifest schema helpers for build tools.

There is no runtime installer code here. Server operators use the Go installer
(``server/installer``); the old Python lightweight installer lives under
``history/legacy-python-installer-20270101`` for reference only.
"""
import hashlib
import json
import re

MANIFEST = "server-manifest.json"
OVERRIDES = "server-overrides.zip"
COMPANION = "ctc-companion.jar"
RECEIVER = "mods/mc_dev_bridge_data-0.3.1.jar"
ADAPTER = "kubejs/server_scripts/mcdb_recipes.js"
RELEASE_PIN = "release.json"
RELEASE_NUMBER = r"(?:0|[1-9][0-9]{0,8})"
PACK_RELEASE = re.compile(
    rf"{RELEASE_NUMBER}\.{RELEASE_NUMBER}\.{RELEASE_NUMBER}(?:-(?P<beta>beta)(?:\.{RELEASE_NUMBER})?)?"
)
LABEL_RE = r"[A-Za-z0-9][A-Za-z0-9._+-]*"
MAX_JSON = 8 * 1024 * 1024
MAX_FILE = 512 * 1024 * 1024


class Error(Exception):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verified(data, spec):
    if len(data) != spec["size"] or digest(data) != spec["sha256"]:
        raise Error("File size or SHA-256 mismatch.")
    return data


def check_path(name):
    if name == "configureddefaults/server.properties":
        return
    if not isinstance(name, str) or not name.startswith(("mods/", "config/", "kubejs/")):
        raise Error(f"Path outside the managed directories: {name!r}")
    parts = name.split("/")
    for part in parts:
        if (not part or part.startswith(".") or part.endswith((" ", "."))
                or re.search(r'[<>:"\\|?*\x00-\x1f]', part)
                or re.fullmatch(r"(?i)(con|nul|aux|prn|com[0-9]|lpt[0-9])(\..*)?", part)):
            raise Error(f"Invalid path: {name!r}")
    if parts[0] == "mods" and (len(parts) != 2 or not name.endswith(".jar")):
        raise Error(f"Invalid mod path: {name!r}")


def check_spec(spec):
    if not (isinstance(spec, dict) and isinstance(spec.get("size"), int)
            and 0 <= spec["size"] <= MAX_FILE
            and isinstance(spec.get("sha256"), str) and re.fullmatch("[a-f0-9]{64}", spec["sha256"])):
        raise Error("Invalid file hash or size.")


def is_beta(version):
    """Only the unnumbered and legacy numbered Beta channels include the data kit."""
    match = PACK_RELEASE.fullmatch(version)
    return match is not None and match["beta"] is not None


def validate(data):
    if (not isinstance(data, dict) or data.get("format") != 1 or data.get("pack") != "crust_to_cosmos"
            or not isinstance(data.get("files"), dict) or not data["files"]
            or not isinstance(data.get("version"), str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]*", data["version"])
            or not isinstance(data.get("neoforge"), str) or not re.fullmatch(r"21\.1\.\d+", data["neoforge"])
            or data.get("minecraft") != "1.21.1"):
        raise Error("Unsupported modpack manifest.")
    check_spec(data.get("overrides"))
    seen = set()
    for name, spec in data["files"].items():
        check_path(name)
        check_spec(spec)
        if name.casefold() in seen:
            raise Error(f"Duplicate path: {name}")
        seen.add(name.casefold())
        if "archive" in spec and (name != RECEIVER or spec["archive"] is not True
                                  or "companion" in spec or "curseforge" in spec):
            raise Error(f"Invalid bundled mod source for {name}")
        if "companion" in spec and (not name.startswith("mods/crust_to_cosmos-")
                                    or spec["companion"] is not True or "curseforge" in spec):
            raise Error(f"Invalid companion mod source for {name}")
        if name.startswith("mods/"):
            if not isinstance(spec.get("sha1"), str) or not re.fullmatch("[a-f0-9]{40}", spec["sha1"]):
                raise Error(f"Missing SHA-1 for mod: {name}")
            if "curseforge" in spec and (not isinstance(spec["curseforge"], dict) or not all(
                    type(spec["curseforge"].get(k)) is int and spec["curseforge"][k] > 0
                    for k in ("project", "file"))):
                raise Error(f"Invalid CurseForge ID for {name}")
    files = data["files"]
    if RECEIVER in files or ADAPTER in files:
        if (not files.get(RECEIVER, {}).get("archive") or ADAPTER not in files
                or not is_beta(data["version"])):
            raise Error("The beta data receiver and adapter must be installed together.")
    return data


def safe_path(root, name):
    current = root
    for part in name.split("/"):
        current = current / part
        if current.is_symlink() or (current.exists() and current.resolve() != current):
            raise Error(f"Refusing a link or redirected directory: {current}")
    return current


def local_hash(path):
    if not path.exists():
        return None
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def release_order(version):
    # CTC versions use MAJOR.MINOR.PATCH[-prerelease][+build]. Ignore build metadata.
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-([\w.-]+))?(?:\+[\w.-]+)?", version)
    if not match:
        return None
    pre = match[4]
    parts = tuple((0, int(v)) if v.isdigit() else (1, v) for v in pre.split(".")) if pre else ()
    return tuple(map(int, match.groups()[:3])), pre is None, parts


def feed_files(manifest):
    """Return the exact feed files for a manifest: companion only when it is bundled."""
    if any(spec.get("companion") for spec in manifest["files"].values()):
        return (MANIFEST, OVERRIDES, COMPANION)
    return (MANIFEST, OVERRIDES)
