"""Local pre-release pair. Run python -B tools/release_bundle.py [--write pack/dist/test-0.1.0].
Requires Python 3.11+, pwsh and Packwiz. No game, Git or upload operations.
"""
import argparse
from hashlib import sha256
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED, BadZipFile

import pack_version
from prepare_sources import mod_list, loot_override, TABLE
from release_check import verify

ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = {"ctc-server.zip", "ctc-companion.jar", "server-manifest.json", "server-overrides.zip"}


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True, stdin=subprocess.DEVNULL)


def stage(dest, sync):
    """Copy only author inputs. Both builders consume the same private, disposable snapshot."""
    def copy(rel):
        src = ROOT / rel
        if src.resolve() != src or not src.is_file():
            raise ValueError(f"Unexpected source: {rel}")
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)

    for item in ("pack/.packwizignore", "pack/sync-manifest.json", "pack/pack.toml",
                 "pack/sync-and-export.ps1", "tools/pack_version.py", "branding/ctc-icon-1024.png"):
        copy(item)
    # This fresh Packwiz mirror has no index.toml. Forget only the previous mirror's
    # index digest so sync-and-export can initialize its own matching index.
    toml = dest / "pack/pack.toml"
    text = toml.read_text("utf-8-sig")
    text, count = re.subn(r"""(?m)^([ \t]*hash[ \t]*=[ \t]*)["'][0-9a-fA-F]*["'][ \t]*$""",
                          r'\g<1>""', text)
    if count != 1:
        raise ValueError("Expected a single Packwiz index digest")
    toml.write_text(text, encoding="utf-8", newline="\n")
    game = ROOT / "minecraft"
    for glob in ("mods/*.jar", "mods/.index/*.pw.toml"):
        for f in game.glob(glob):
            copy(f.relative_to(ROOT))
    config = game / "config"
    for mask in sync["configInclude"]:
        for f in config.glob(mask + "/*" if mask.endswith("/**") else mask):
            if not f.is_file() or f.name.startswith(".") or f.name.endswith((".bak", ".tmp", ".log")):
                continue
            if "ftbquests/quests/" in f.as_posix() and f.name != "data.snbt":
                continue
            copy(f.relative_to(ROOT))
    for spec in sync["syncDirectories"]:
        if spec["name"] not in ("kubejs", "configureddefaults"):
            raise ValueError("Review new sync directory before bundling")
        folder = game / spec["name"]
        for f in folder.rglob("*"):
            rel = f.relative_to(folder)
            if not f.is_file() or any(part.startswith(".") for part in rel.parts):
                continue
            if any(rel.match(p) or (p.endswith("/**") and rel.is_relative_to(p[:-3]))
                   for p in spec["exclude"]):
                continue
            copy(f.relative_to(ROOT))
    book = dest / "minecraft/config/ftbquests/quests"
    run(sys.executable, "-B", "tools/quests/campaign.py", "--book", book, "--write")
    extra = {p.relative_to(book) for p in book.rglob("*.snbt")}
    original = config / "ftbquests/quests"
    if {p.relative_to(original) for p in original.rglob("*.snbt")} - extra:
        raise ValueError("Found unmanaged quest files. Review before bundling.")


def combine(server, target):
    """Unzip into a fresh directory. install.bat finds the adjacent local manifest."""
    if {p.name for p in server.iterdir()} != PAYLOAD:
        raise ValueError("Unexpected server assets")
    with ZipFile(server / "ctc-server.zip") as src, ZipFile(target, "x", ZIP_DEFLATED) as dest:
        for item in src.infolist():
            if item.filename != Path(item.filename).name or item.filename in PAYLOAD:
                raise ValueError(f"Unexpected installer member: {item.filename}")
            dest.writestr(item, src.read(item))
        for name in sorted(PAYLOAD - {"ctc-server.zip"}):
            dest.write(server / name, name)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--server", type=Path, help="checkout containing pack/server and tools/server_dist")
    cli.add_argument("--write", type=Path, help="create a NEW directory after both packages pass")
    args = cli.parse_args()
    server = args.server or (ROOT if (ROOT/"pack/server/build.py").exists()
                             else ROOT.parent / "CTC-Server-Distribution")
    server = server.resolve()
    builder = server / "pack/server/build.py"
    if not builder.is_file():
        cli.error("Cannot find pack/server/build.py. Supply --server PATH.")
    if args.write and (args.write.exists() or args.write.is_symlink()):
        cli.error("Output exists. Use a new directory.")
    version = pack_version.sync(ROOT)
    sync = json.loads((ROOT / "pack/sync-manifest.json").read_text("utf-8-sig"))
    if sync["exportDir"] != "dist":
        cli.error("Expected the project's dist directory")
    mods = ROOT / "minecraft/mods"
    if mod_list(ROOT, mods) != (ROOT / "MODS.md").read_text("utf-8"):
        cli.error("MODS.md is stale. Run tools/prepare_sources.py --mods --write and review the result.")
    if (ROOT / "minecraft/kubejs" / TABLE).read_text("utf-8") != loot_override(mods):
        cli.error("Check the generated loot table with tools/prepare_sources.py")
    check = server / "tools/server_dist/check_dependencies.py"
    if not args.write:
        run(sys.executable, "-B", check, "--instance", ROOT)
        run(sys.executable, "-B", builder, "--instance", ROOT)
        run("pwsh", "-NoProfile", "-File", ROOT / "pack/sync-and-export.ps1", "-DryRun", "-Export")
        return
    output = args.write.resolve()
    if output.is_relative_to(ROOT / "minecraft"):
        cli.error("Keep bundles outside the live game directory.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".ctc-", dir=output.parent) as temp:
        tmp = Path(temp)
        instance = tmp / "src"
        stage(instance, sync)
        run(sys.executable, "-B", check, "--instance", instance)
        result = tmp / "result"
        result.mkdir()
        client = result / (sync["exportFilePrefix"] + "-" + version + ".zip")
        dedicated = result / "server"
        run("pwsh", "-NoProfile", "-File", instance / "pack/sync-and-export.ps1", "-Export")
        shutil.copyfile(instance / "pack/dist" / client.name, client)
        run(sys.executable, "-B", builder, "--instance", instance, "--write", dedicated)
        pack_version.verify(dedicated / "server-manifest.json", instance, version)
        verify(instance, client, dedicated)
        combine(dedicated, result / (client.stem + "-Server-local.zip"))
        hashes = [sha256(p.read_bytes()).hexdigest() + "  " + p.relative_to(result).as_posix()
                  for p in sorted(result.rglob("*")) if p.is_file()]
        (result / "SHA256SUMS.txt").write_text("\n".join(hashes) + "\n", "utf-8", newline="\n")
        if output.exists():
            raise ValueError("Output appeared during build, refusing overwrite")
        result.rename(output)
    print(f"Local pair ready: {output}. Nothing published or launched.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, BadZipFile, subprocess.CalledProcessError) as exc:
        sys.exit(f"Bundle failed: {exc}")
