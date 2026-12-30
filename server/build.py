"""Build immutable CTC server releases from a read-only Prism instance."""
import argparse
import fnmatch
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import tomllib
import zipfile

import check_dependencies as dependencies
import update

HERE = Path(__file__).resolve().parent
RECEIVER, ADAPTER = update.RECEIVER, update.ADAPTER
COMPANION_PROJECT = 1918850


def describe(data):
    return {"size": len(data), "sha256": update.digest(data)}


def archive(items):
    """Build the small, deterministic installer or overrides archive in memory."""
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as z:
        for name, data in sorted(items.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    return output.getvalue()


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


def load_companion_meta(path):
    """Load and validate a Packwiz .pw.toml referencing crust_to_cosmos on CurseForge."""
    meta = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    ref = meta.get("update", {}).get("curseforge", {})
    download = meta.get("download", {})
    filename = meta.get("filename", "")
    if (not isinstance(filename, str) or Path(filename).name != filename
            or not filename.startswith("crust_to_cosmos-") or not filename.endswith(".jar")
            or meta.get("side") != "both"
            or download.get("mode") != "metadata:curseforge"
            or download.get("hash-format") != "sha256"
            or not re.fullmatch(r"[a-f0-9]{64}", str(download.get("hash", "")).lower())
            or type(ref.get("project-id")) is not int or ref["project-id"] != COMPANION_PROJECT
            or type(ref.get("file-id")) is not int or ref["file-id"] <= 0
            or ref.get("allowModDistribution") is False):
        raise ValueError(f"Invalid companion CurseForge metadata: {path}")
    return meta


def beta_files(version, kit):
    """Only beta builds may include the reviewed receiver and KubeJS adapter."""
    if not update.is_beta(version):
        if kit is not None:
            raise ValueError("--bridge-kit is only valid for beta builds")
        return {}
    if kit is None:
        return {}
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


def mod_spec(key, name, data, meta, rules):
    spec = dict(describe(data), sha1=hashlib.sha1(data).hexdigest(), slug=key)
    if meta:
        download = meta["download"]
        if hashlib.new(download["hash-format"], data).hexdigest() != download["hash"].lower():
            raise ValueError(f"Prism metadata does not match {name}")
    cf = meta.get("update", {}).get("curseforge")
    if key == "crust_to_cosmos":
        with zipfile.ZipFile(io.BytesIO(data)) as jar:
            descriptor = tomllib.loads(jar.read("META-INF/neoforge.mods.toml").decode("utf-8-sig"))
        versions = [m["version"] for m in descriptor["mods"] if m["modId"] == key]
        if len(versions) != 1 or name != f"{key}-{versions[0]}.jar":
            raise ValueError(f"Companion filename {name} does not match internal version {versions}")
        spec["version"] = versions[0]
        if cf and cf.get("allowModDistribution") is not False:
            if (meta.get("filename") and meta["filename"] != name) or (
                    type(cf.get("project-id")) is not int or cf["project-id"] != COMPANION_PROJECT
                    or type(cf.get("file-id")) is not int or cf["file-id"] <= 0):
                raise ValueError(f"Invalid companion CurseForge reference for {name}")
            spec["curseforge"] = {"project": cf["project-id"], "file": cf["file-id"]}
        else:
            spec["companion"] = True
        print(f"{name} SHA256 {spec['sha256']}")
    elif cf and key not in rules.get("modrinthOnly", []) and cf.get("allowModDistribution") is not False:
        spec["curseforge"] = {"project": cf["project-id"], "file": cf["file-id"]}
    return spec


def prepare(instance, kit, companion_meta=None):
    pack = instance / "pack"
    settings = tomllib.loads((pack / "pack.toml").read_text(encoding="utf-8-sig"))
    version = settings["version"]
    if not (update.PACK_RELEASE.fullmatch(version)
            or re.fullmatch(r"\d+\.\d+\.\d+-(?:alpha|rc)\.\d+", version)):
        raise ValueError(f"Unexpected pack version {version}")
    extras = beta_files(version, kit)
    sync = load_json(pack / "sync-manifest.json")
    mc = (instance / "minecraft").resolve(strict=True)
    rules = load_json(HERE / "mods.json")
    mods = inventory(mc / "mods", rules, sync["excludeMods"] + sync.get("disabledContent", []))
    companion_info = load_companion_meta(companion_meta) if companion_meta is not None else None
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
    jars, specs = [], {}
    for key, (jar, meta) in mods.items():
        if key == "crust_to_cosmos" and companion_info is not None:
            if meta:
                raise ValueError(f"Companion {jar.name} already has index metadata; omit --companion-meta or reconcile first")
            if companion_info["filename"] != jar.name:
                raise ValueError(f"Companion metadata filename {companion_info['filename']} does not match {jar.name}")
            meta = companion_info
        data = add(jar)
        specs["mods/" + jar.name] = mod_spec(key, jar.name, data, meta, rules)
        jars.append(io.BytesIO(data))
    if RECEIVER in extras:
        jars.append(io.BytesIO(extras[RECEIVER]))
    dependencies.check(jars, dependencies.class_references(paths))
    files.update(extras)
    if len({n.casefold() for n in files}) != len(files):
        raise ValueError("Case-insensitive ZIP name collision")
    print(f"CTC {version}, {len(mods)} base mods, {len(paths)} shared files, {len(extras)} beta files")
    metadata = dict(pack="crust_to_cosmos", version=version, minecraft=settings["versions"]["minecraft"],
                    neoforge=settings["versions"]["neoforge"])
    return metadata, files, specs


def release_assets(metadata, files, specs):
    """Derive the format-1 update source from the exact bytes going into the full ZIP."""
    content = {n: b for n, b in files.items() if not n.startswith("mods/") or n == RECEIVER}
    if set(specs) != files.keys() - content.keys():
        raise ValueError("Missing or unexpected mod download metadata")
    ctc_mods = [n for n in specs if n.startswith("mods/crust_to_cosmos-")]
    if len(ctc_mods) != 1:
        raise ValueError(f"Expected one crust_to_cosmos mod, found {ctc_mods}")
    records = {n: describe(data) for n, data in content.items()}
    if RECEIVER in records:
        records[RECEIVER].update(slug="mc_dev_bridge_data", version="0.3.1", archive=True,
                                 sha1=hashlib.sha1(content[RECEIVER]).hexdigest())
    companions = [n for n, s in specs.items() if s.get("companion")]
    if len(companions) > 1:
        raise ValueError("Unexpected multiple bundled companion mods")
    overrides = archive(content)
    manifest = update.validate(dict(metadata, format=1, files=specs | records, overrides=describe(overrides)))
    assets = {update.MANIFEST: (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode(),
              update.OVERRIDES: overrides}
    if companions:
        assets[update.COMPANION] = files[companions[0]]
    return assets


def scripts(version, repository=None, tag=None):
    if tag is not None and (not repository or not re.fullmatch(update.LABEL_RE, tag)):
        raise ValueError("--release-tag requires --repository and a valid GitHub release tag")
    update.quest_reviews(HERE / update.QUEST_REVIEW)
    names = ("install.bat", "install.sh", "update.py", update.QUEST_REVIEW)
    result = {n: (HERE / n).read_text("utf-8").encode() for n in names}
    result["README.md"] = (HERE / "INSTALL.md").read_text("utf-8").encode()
    result["install.bat"] = result["install.bat"].replace(b"\n", b"\r\n")
    if repository is not None:
        if not re.fullmatch(r"[\w-]+/[\w-][\w.-]*", repository, re.ASCII):
            raise ValueError("Use OWNER/REPO for --repository")
        result["source.txt"] = f"https://github.com/{repository}/releases/latest/download\n".encode()
    if tag is not None:
        result[update.RELEASE_PIN] = json.dumps({"tag": tag, "version": version}).encode()
    return result


def write_assets(target, assets):
    """Prepare an optional directory for an operator-managed update source. Never upload."""
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        pending = Path(tmp) / "assets"
        pending.mkdir()
        for name, data in assets.items():
            (pending / name).write_bytes(data)
        pending.rename(target)
    print(f"Local update assets: {target}. Nothing uploaded.")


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
    parser.add_argument("--companion-meta", type=Path,
                        help="Packwiz .pw.toml with CurseForge IDs for crust_to_cosmos so no companion JAR is bundled")
    parser.add_argument("--write", type=Path, help="new full server ZIP")
    parser.add_argument("--installer", type=Path, help="new ZIP with install scripts and local update assets")
    parser.add_argument("--assets", type=Path, help="new local directory for an optional update feed")
    parser.add_argument("--feed", type=Path, help="new local directory for pure feed assets (no scripts or ZIPs)")
    parser.add_argument("--repository", help="OWNER/REPO for the optional feed bootstrap only")
    parser.add_argument("--release-tag", help="pin the bootstrap's first installation to this tag")
    args = parser.parse_args()
    try:
        instance = args.instance.resolve(strict=True)
        targets = [p for p in (args.write, args.installer, args.assets, args.feed) if p is not None]
        if len({p.resolve() for p in targets}) != len(targets):
            parser.error("Use a distinct destination for each output")
        for p in targets:
            if p.exists() or p.is_symlink() or not p.parent.is_dir() or p.resolve().is_relative_to(instance / "minecraft"):
                parser.error(f"Choose a new path outside minecraft/ with an existing parent: {p}")
            if p not in (args.assets, args.feed) and p.suffix.lower() != ".zip":
                parser.error("ZIP output names must end with .zip")
        if (args.repository is not None or args.release_tag is not None) and args.assets is None:
            parser.error("--repository and --release-tag only configure --assets")
        metadata, files, specs = prepare(instance, args.bridge_kit, args.companion_meta)
        assets = release_assets(metadata, files, specs)
        local = scripts(metadata["version"])
        if args.assets:
            bootstrap = archive(scripts(metadata["version"], args.repository, args.release_tag))
        if args.write:
            write_zip(args.write, files, metadata)
        if args.installer:
            data = archive(local | assets)
            with args.installer.open("xb") as f:
                f.write(data)
            print(f"{args.installer} SHA256 {update.digest(data)}")
        if args.assets:
            write_assets(args.assets, assets | {"ctc-server.zip": bootstrap})
        if args.feed:
            write_assets(args.feed, assets)
        if not targets:
            print("Preflight passed. No output written.")
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, RuntimeError, update.Error) as exc:
        sys.exit(f"Server build aborted: {exc}")


if __name__ == "__main__":
    main()
