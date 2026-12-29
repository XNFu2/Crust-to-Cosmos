"""Prepare local data for Crust to Cosmos using Python 3.11+ (standard library).

python -B tools/prepare_sources.py --write         Create the missing loot override.
python -B tools/prepare_sources.py --mods --write  Refresh outputs/source-v4/MODS.md.
Omit --write to verify the corresponding file. Exit 0 means it matches, 1 means
missing or inconsistent input/output, 2 means invalid command-line arguments.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from ctc_paths import outputs
import re
import sys
import tomllib
from zipfile import BadZipFile, ZipFile


SOURCE = "matteroverdrive-1.21.1-0.9.3.jar"
SOURCE_SHA256 = "a8a7afa7e993b8f1104188f128cc2c2ade951582fc132f63870f9ce2f2d0dec6"
TABLE = "data/matteroverdrive/loot_table/chests/crashed_ship.json"
RENAMES = {
    "isolinear_circuit_tier1": "tritanium_nugget",
    "isolinear_circuit_tier2": "tritanium_dust",
    "isolinear_circuit_tier3": "industrial_glass",
    "isolinear_circuit_tier4": "tritanium_plate",
    "h_compensator": "dilithium_crystal",
    "me_conversion_matrix": "vent_closed",
}


def loot_override(mods):
    with (mods / SOURCE).open("rb") as jar:
        if hashlib.file_digest(jar, "sha256").hexdigest() != SOURCE_SHA256:
            raise ValueError(f"Wrong JAR. Expected {SOURCE} with SHA-256 {SOURCE_SHA256}")
        jar.seek(0)
        with ZipFile(jar) as archive:
            table = json.loads(archive.read(TABLE))
    changed = Counter()
    for pool in table["pools"]:
        for entry in pool["entries"]:
            namespace, _, item = entry["name"].partition(":")
            if namespace == "matteroverdrive" and item in RENAMES:
                entry["name"] = f"{namespace}:{RENAMES[item]}"
                changed[item] += 1
    if changed != Counter(RENAMES.keys()):
        raise ValueError("Expected each of the six loot entries exactly once")
    return json.dumps(table, indent=2) + "\n"


def matches(name, patterns):
    # Match a single filename as in pack/sync-and-export.ps1 (literal brackets).
    return any(re.fullmatch(re.escape(p).replace(r"\*", ".*").replace(r"\?", "."),
                            name, re.I) for p in patterns)


def mod_list(root, mods):
    manifest = json.loads((root / "pack/sync-manifest.json").read_text("utf-8-sig"))
    versions = tomllib.loads((root / "pack/pack.toml").read_text("utf-8-sig"))["versions"]
    index = {}
    for path in (mods / ".index").glob("*.pw.toml"):
        data = tomllib.loads(path.read_text("utf-8-sig"))
        name = data["filename"].replace("\\", "/").split("/")[-1].casefold()
        if name in index:
            raise ValueError(f"Duplicate Prism index for {name}")
        index[name] = path.name

    third_party, companion, tools = [], [], []
    for jar in sorted(mods.iterdir(), key=lambda p: p.name.casefold()):
        if not jar.is_file() or jar.suffix.lower() != ".jar":
            continue
        key = jar.name.casefold()
        names = (jar.name, index[key]) if key in index else (jar.name,)
        if any(matches(n, manifest["disabledContent"]) for n in names):
            continue
        if not re.fullmatch(r"[A-Za-z0-9_+. \[\]()-]+", jar.name):
            raise ValueError("Check unexpected JAR filename before publishing")
        if any(matches(n, manifest["excludeMods"]) for n in names):
            tools.append(jar.name)
        elif key.startswith("crust_to_cosmos-"):
            companion.append(jar.name)
        else:
            third_party.append(jar.name)
    if len(companion) != 1 or SOURCE not in third_party:
        raise ValueError(f"Expected one companion JAR and {SOURCE} in the player distribution")

    if not all(re.fullmatch(r"[0-9.]+", versions[k]) for k in ("minecraft", "neoforge")):
        raise ValueError("Review unexpected game or loader version before publishing")
    lines = ["# Crust to Cosmos", "",
             f"Minecraft {versions['minecraft']} · NeoForge {versions['neoforge']}", ""]
    for heading, files in (("玩家端第三方模组", third_party), ("整合包配套模组", companion),
                           ("开发与本地工具（不随包分发）", tools)):
        lines.extend([f"## {heading} · {len(files)}", "", "```text", *files, "```", ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="project root containing minecraft/ and pack/")
    parser.add_argument("--mods", action="store_true", help="select the mod list only")
    parser.add_argument("--write", action="store_true", help="create loot or update the mod list")
    args = parser.parse_args()
    root = args.root.resolve()
    mods = root / "minecraft/mods"
    if args.mods:
        target = outputs(root) / "source-v4/MODS.md"
        expected = mod_list(root, mods)
    else:
        target = root / "minecraft/kubejs" / TABLE
        expected = loot_override(mods)
    if target.is_symlink() or not target.resolve().is_relative_to(outputs(root) if args.mods else root):
        raise ValueError("Refusing to write through an unexpected link")
    if target.exists():
        if target.read_text("utf-8") == expected:
            print(f"Verified {target.name}")
            return
        if not args.mods:
            raise ValueError(f"Existing {target.name} differs. Preserved local changes.")
    if not args.write:
        raise ValueError(f"{target.name} missing or outdated. Use --write to generate it.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w" if args.mods else "x", encoding="utf-8", newline="\n") as output:
        output.write(expected)
    print(f"Wrote {target}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, BadZipFile) as error:
        sys.exit(f"Error: {error}")
