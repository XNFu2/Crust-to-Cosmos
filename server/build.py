"""Build immutable CTC server releases from a read-only Prism instance."""
import argparse
import fnmatch
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tomllib
import zipfile

import check_dependencies as dependencies

HERE = Path(__file__).resolve().parent
RECEIVER = "mods/mc_dev_bridge_data-0.3.1.jar"
ADAPTER = "kubejs/server_scripts/mcdb_recipes.js"


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def matches(name, patterns):
    return any(fnmatch.fnmatchcase(name.lower(), pattern.lower()) for pattern in patterns)


def inventory(mods, rules, excluded):
    """Match enabled JARs by stable Prism slugs or explicit local globs. Fail closed on drift."""
    server, client = rules["server"], rules["client"]
    classified = set(server + client)
    if not server or len(classified) != len(server) + len(client):
        raise ValueError("Empty or duplicate mod classifications in mods.json")
    local = rules["local"]
    if not set(local) <= classified or not set(rules.get("modrinthOnly", [])) <= set(server):
        raise ValueError("The local or modrinthOnly list references an unregistered mod")
    active = {p.name: p for p in mods.glob("*.jar") if not matches(p.name, excluded)}
    entries = {}
    for path in sorted((mods / ".index").glob("*.pw.toml")):
        meta = tomllib.loads(path.read_text(encoding="utf-8-sig"))
        name = meta["filename"]
        if name not in active:
            continue
        if matches(path.name, excluded):
            active.pop(name)
            continue
        if name in entries:
            raise ValueError(f"Found duplicate mod metadata for {name}")
        entries[name] = (path.name.removesuffix(".pw.toml"), meta)
    result = {}
    for name, jar in sorted(active.items()):
        keys = [k for k, pattern in local.items() if matches(name, [pattern])]
        if name in entries:
            key, meta = entries[name]
            if keys:
                raise ValueError(f"{name} matches both the index and a local rule. Update mods.json.")
        elif len(keys) == 1:
            key, meta = keys[0], {}
        else:
            raise ValueError(f"Unindexed JAR {name} must match exactly one local rule")
        if key in result or jar.is_symlink():
            raise ValueError(f"Found a duplicate or linked JAR for {key}")
        result[key] = jar, meta
    if set(result) != classified:
        raise ValueError(f"Update mods.json. Unclassified mods: {sorted(set(result)-classified)}. Stale entries: {sorted(classified-set(result))}")
    return {key: result[key] for key in sorted(server)}


def override_paths(mc, sync):
    config = mc / "config"
    for pattern in sync["configInclude"]:
        if pattern.startswith(("fancymenu/", "drippyloadingscreen/")):
            continue
        found = False
        for path in config.glob(pattern + "/*" if pattern.endswith("/**") else pattern):
            if not path.is_file() or matches(path.relative_to(config).as_posix(), sync["configExclude"]):
                continue
            if path.relative_to(config).as_posix() == "servercore/optimizations.yml" or path.suffix.lower() in (".json", ".json5", ".toml", ".snbt", ".properties"):
                found = True
                yield path
        if not found:
            raise ValueError(f"No files match required configuration pattern {pattern}")
    kube = mc / "kubejs"
    yield kube / "config/common.json"
    for folder in ("startup_scripts", "server_scripts", "data"):
        paths = [p for p in (kube / folder).rglob("*") if p.is_file()
                 and (p.suffix in (".json", ".mcfunction") if folder == "data" else p.suffix == ".js")
                 and not p.name.endswith((".tmp", ".bak", ".log", ".disabled"))
                 and not p.name.startswith(".")]
        if not paths:
            raise ValueError(f"Missing KubeJS files in {folder}")
        yield from paths


def server_config(name, data):
    if name != "config/fml.toml":
        return data
    # The client points at Drippy's early window provider, which is excluded here.
    # Match FML's own persisted default to avoid a false conflict after first boot.
    config = tomllib.loads(data.decode("utf-8-sig"))
    if config.get("earlyWindowProvider") == "fmlearlywindow":
        return data
    if config.get("earlyWindowProvider") != "drippy_early_window":
        raise ValueError("Unexpected FML early window provider")
    filtered = re.sub(rb"""(?m)^([ \t]*earlyWindowProvider[ \t]*=[ \t]*["'])drippy_early_window(["'])""",
                      rb"\g<1>fmlearlywindow\g<2>", data, count=1)
    config["earlyWindowProvider"] = "fmlearlywindow"
    if tomllib.loads(filtered.decode("utf-8-sig")) != config:
        raise ValueError("Cannot isolate the client loading window setting. Check earlyWindowProvider in config/fml.toml.")
    return filtered


def beta_files(version, kit):
    """Only beta builds include the reviewed receiver and KubeJS adapter."""
    beta = re.fullmatch(r"\d+\.\d+\.\d+-beta\.\d+", version)
    if not beta:
        if kit is not None:
            raise ValueError("--bridge-kit is only valid for beta builds")
        return {}
    if kit is None:
        raise ValueError("Beta builds require --bridge-kit mc_dev_bridge-0.3.1-data-kit.zip")
    pins = {
        RECEIVER: "5771e3f56a24265ccc5b6030dfd32cfa6279ee467eb2211012c5dead8c10156b",
        ADAPTER: "b21fd31ba0ffd207f2f4941fe486cbe27a0b2cfbd1bfbd680133716a8b4c7bcd",
    }
    with zipfile.ZipFile(kit) as z:
        result = {}
        for name, expected in pins.items():
            entry = "server/" + name
            if z.namelist().count(entry) != 1 or hashlib.sha256(z.read(entry)).hexdigest() != expected:
                raise ValueError(f"Unexpected or missing Bridge 0.3.1 file: {entry}")
            result[name] = z.read(entry)
    return result


def prepare(instance, kit):
    pack = instance / "pack"
    version = tomllib.loads((pack / "pack.toml").read_text(encoding="utf-8-sig"))["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-(?:alpha|beta|rc)\.\d+)?", version):
        raise ValueError(f"Unexpected pack version {version}")
    extras = beta_files(version, kit)
    sync = load_json(pack / "sync-manifest.json")
    mc = (instance / "minecraft").resolve(strict=True)
    mods = inventory(mc / "mods", load_json(HERE / "mods.json"), sync["excludeMods"] + sync.get("disabledContent", []))
    paths = sorted(set(override_paths(mc, sync)))
    files = {}

    def add(path):
        name = path.relative_to(mc).as_posix()
        if ".." in path.parts or path.resolve(strict=True) != path:
            raise ValueError(f"Linked or unsafe input {path}")
        if name in extras or name == ADAPTER or name.lower().startswith("mods/mc_dev_bridge"):
            raise ValueError(f"Unexpected Bridge input {name}")
        files[name] = server_config(name, path.read_bytes())
        return files[name]

    for path in paths:
        add(path)
    for name in ("config/servercore/optimizations.yml", "config/fml.toml"):
        if name not in files:
            raise ValueError(f"Missing required file {name}")
    jars = []
    for key, (jar, meta) in mods.items():
        data = add(jar)
        if meta:
            download = meta["download"]
            if hashlib.new(download["hash-format"], data).hexdigest() != download["hash"].lower():
                raise ValueError(f"Prism metadata does not match {jar.name}")
        if key == "crust_to_cosmos":
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                descriptor = tomllib.loads(archive.read("META-INF/neoforge.mods.toml").decode("utf-8-sig"))
            versions = [m["version"] for m in descriptor["mods"] if m["modId"] == key]
            if len(versions) != 1 or jar.name != f"{key}-{versions[0]}.jar":
                raise ValueError(f"Companion filename {jar.name} does not match internal version {versions}")
            print(f"{jar.name} SHA256 {hashlib.sha256(data).hexdigest()}")
        jars.append(io.BytesIO(data))
    if RECEIVER in extras:
        jars.append(io.BytesIO(extras[RECEIVER]))
    dependencies.check(jars, dependencies.class_references(paths))
    files.update(extras)
    if len({n.casefold() for n in files}) != len(files):
        raise ValueError("Case-insensitive ZIP name collision")
    print(f"CTC {version}, {len(mods)} base mods, {len(paths)} shared files, {len(extras)} beta files")
    return files


def write_zip(target, files, metadata=None):
    if target.suffix.lower() != ".zip":
        raise ValueError("--write requires a new .zip path")
    with target.open("xb") as output:
        try:
            with zipfile.ZipFile(output, "w") as archive:
                if metadata is not None:
                    archive.comment = json.dumps(metadata, sort_keys=True).encode("utf-8")
                for name, data in sorted(files.items()):
                    method = zipfile.ZIP_STORED if name.endswith(".jar") else zipfile.ZIP_DEFLATED
                    archive.writestr(zipfile.ZipInfo(name), data, compress_type=method)
        except BaseException:
            output.close()
            target.unlink()
            raise
    with target.open("rb") as stream:
        print(f"{target} SHA256 {hashlib.file_digest(stream, 'sha256').hexdigest()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--instance", type=Path, required=True)
    parser.add_argument("--bridge-kit", type=Path)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    try:
        files = prepare(args.instance.resolve(strict=True), args.bridge_kit)
        if args.write:
            pack = tomllib.loads((args.instance / "pack/pack.toml").read_text("utf-8-sig"))
            write_zip(args.write, files, {"pack": "crust_to_cosmos", "version": pack["version"],
                                         "minecraft": pack["versions"]["minecraft"],
                                         "neoforge": pack["versions"]["neoforge"]})
        else:
            print("Preflight passed. No output written.")
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, RuntimeError) as exc:
        sys.exit(f"Server build aborted: {exc}")


if __name__ == "__main__":
    main()
