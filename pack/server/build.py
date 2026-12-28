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

import update

HERE = Path(__file__).resolve().parent
DEFAULT_INSTANCE = HERE.parents[1]
Error = update.Error


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def describe(data):
    return {"size": len(data), "sha256": update.digest(data)}


def matches(name, patterns):
    return any(fnmatch.fnmatchcase(name.lower(), pattern.lower()) for pattern in patterns)


def inventory(mods, rules, excluded):
    """Match enabled JARs by stable Prism slugs or explicit local globs. Fail closed on drift."""
    server, client = rules["server"], rules["client"]
    classified = set(server + client)
    if not server or len(classified) != len(server) + len(client):
        raise Error("Empty or duplicate mod classifications in mods.json")
    local = rules["local"]
    if not set(local) <= classified or not set(rules.get("modrinthOnly", [])) <= set(server):
        raise Error("The local or modrinthOnly list references an unregistered mod")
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
            raise Error(f"Found duplicate mod metadata for {name}")
        entries[name] = (path.name.removesuffix(".pw.toml"), meta)
    result = {}
    for name, jar in sorted(active.items()):
        keys = [k for k, pattern in local.items() if matches(name, [pattern])]
        if name in entries:
            key, meta = entries[name]
            if keys:
                raise Error(f"{name} matches both the index and a local rule. Update mods.json.")
        elif len(keys) == 1:
            key, meta = keys[0], {}
        else:
            raise Error(f"Unindexed JAR {name} must match exactly one local rule")
        if key in result or jar.is_symlink():
            raise Error(f"Found a duplicate or linked JAR for {key}")
        result[key] = jar, meta
    if set(result) != classified:
        raise Error(f"Update mods.json. Unclassified mods: {sorted(set(result)-classified)}. Stale entries: {sorted(classified-set(result))}")
    return {key: result[key] for key in sorted(server)}


def mod_specs(mods, rules, excluded):
    files, companion = {}, None
    for key, (jar, meta) in inventory(mods, rules, excluded).items():
        data = jar.read_bytes()
        spec = dict(describe(data), sha1=hashlib.sha1(data).hexdigest(), slug=key)
        if meta:
            download = meta["download"]
            if hashlib.new(download["hash-format"], data).hexdigest() != download["hash"].lower():
                raise Error(f"Prism metadata does not match {jar.name}")
        cf = meta.get("update", {}).get("curseforge")
        if key == "crust_to_cosmos":
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                descriptor = tomllib.loads(archive.read("META-INF/neoforge.mods.toml").decode("utf-8-sig"))
            versions = [m.get("version") for m in descriptor["mods"] if m["modId"] == key]
            if len(versions) != 1 or jar.name != f"{key}-{versions[0]}.jar":
                raise Error(f"Companion filename {jar.name} does not match its internal version {versions}")
            spec["version"] = versions[0]
            spec["companion"] = True
            companion = data
        elif cf and key not in rules.get("modrinthOnly", []) and cf.get("allowModDistribution") is not False:
            spec["curseforge"] = {"project": cf["project-id"], "file": cf["file-id"]}
        files["mods/" + jar.name] = spec
    return files, companion


def override_paths(mc, sync):
    config = mc / "config"
    for pattern in sync["configInclude"]:
        if pattern.startswith(("fancymenu/", "drippyloadingscreen/")):
            continue
        found = False
        for path in config.glob(pattern + "/*" if pattern.endswith("/**") else pattern):
            if not path.is_file() or matches(path.relative_to(config).as_posix(), sync["configExclude"]):
                continue
            if path.suffix.lower() in (".json", ".json5", ".toml", ".snbt", ".properties"):
                found = True
                yield path
        if not found:
            raise Error(f"No files match required configuration pattern {pattern}")
    kube = mc / "kubejs"
    yield kube / "config/common.json"
    for folder in ("startup_scripts", "server_scripts", "data"):
        paths = [p for p in (kube / folder).rglob("*") if p.is_file()
                 and (folder == "data" or p.suffix == ".js")
                 and not p.name.endswith((".tmp", ".bak", ".log", ".disabled"))
                 and not p.name.startswith(".")]
        if not paths:
            raise Error(f"Missing KubeJS files in {folder}")
        yield from paths


def archive(items):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as z:
        for name, data in sorted(items.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    return output.getvalue()


def server_config(name, data):
    if name != "config/fml.toml":
        return data
    # The client points at Drippy's early window provider, which is excluded here.
    # Match FML's own persisted default to avoid a false conflict after first boot.
    config = tomllib.loads(data.decode("utf-8-sig"))
    if config.get("earlyWindowProvider") != "drippy_early_window":
        return data
    filtered = re.sub(rb"""(?m)^([ \t]*earlyWindowProvider[ \t]*=[ \t]*["'])drippy_early_window(["'])""",
                      rb"\g<1>fmlearlywindow\g<2>", data, count=1)
    config["earlyWindowProvider"] = "fmlearlywindow"
    if tomllib.loads(filtered.decode("utf-8-sig")) != config:
        raise Error("Cannot isolate the client loading window setting. Check earlyWindowProvider in config/fml.toml.")
    return filtered


def build(instance, version, rules, repo, release_tag=None):
    if release_tag is not None and (not repo or not re.fullmatch(update.LABEL_RE, release_tag)):
        raise Error("--release-tag requires --repository and a valid GitHub release tag")
    pack = instance / "pack"
    sync = load_json(pack / "sync-manifest.json")
    settings = tomllib.loads((pack / "pack.toml").read_text(encoding="utf-8-sig"))
    mc = (instance / "minecraft").resolve()
    files, companion = mod_specs(mc / "mods", rules, sync["excludeMods"])
    content = {}
    for path in sorted(set(override_paths(mc, sync))):
        name = path.relative_to(mc).as_posix()
        update.check_path(name)
        content[name] = server_config(name, update.safe_path(mc, name).read_bytes())
        files[name] = describe(content[name])
    overrides = archive(content)
    manifest = update.validate({
        "format": 1, "pack": "crust_to_cosmos", "version": version or settings["version"],
        "minecraft": settings["versions"]["minecraft"], "neoforge": settings["versions"]["neoforge"],
        "files": files, "overrides": describe(overrides)
    })
    scripts = {name: (HERE / name).read_text(encoding="utf-8").encode()
               for name in ("update.py", "install.bat", "install.sh", "README.md")}
    update.quest_reviews(HERE / update.QUEST_REVIEW)
    scripts[update.QUEST_REVIEW] = (HERE / update.QUEST_REVIEW).read_text(encoding="utf-8").encode()
    scripts["install.bat"] = scripts["install.bat"].replace(b"\n", b"\r\n")
    if repo:
        if not re.fullmatch(r"[\w-]+/[\w.-]+", repo, re.ASCII):
            raise Error("Use OWNER/REPO for --repository")
        scripts["source.txt"] = f"https://github.com/{repo}/releases/latest/download\n".encode()
    if release_tag is not None:
        scripts[update.RELEASE_PIN] = json.dumps({"tag": release_tag, "version": manifest["version"]}).encode("utf-8")
    output = {update.OVERRIDES: overrides, "ctc-server.zip": archive(scripts),
              update.MANIFEST: (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode()}
    if companion is not None:
        output[update.COMPANION] = companion
    return manifest, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance", type=Path, default=DEFAULT_INSTANCE, help="read-only instance root containing minecraft/ and pack/")
    parser.add_argument("--version", help="release version (defaults to the version in pack/pack.toml)")
    parser.add_argument("--list", type=Path, default=HERE / "mods.json", help="server mod classification file")
    parser.add_argument("--repository", help="GitHub OWNER/REPO for the installer. Omit to supply a release directory with --source")
    parser.add_argument("--release-tag", help="pin the first install to this GitHub release tag. Updates default to the latest stable release")
    parser.add_argument("--write", type=Path, help="write release files to a new directory (default: validate only)")
    args = parser.parse_args()
    try:
        rules = load_json(args.list)
        manifest, output = build(args.instance.resolve(), args.version, rules, args.repository, args.release_tag)
        mods = [s for k, s in manifest["files"].items() if k.startswith("mods/")]
        print(f"CTC {manifest['version']} | Server mods: {len(mods)}, client-only exclusions: {len(rules['client'])}, "
              f"configs and scripts: {len(manifest['files']) - len(mods)}, CDN candidates: {sum('curseforge' in s for s in mods)}")
        print("Modrinth hash lookup only:", ", ".join(s["slug"] for s in mods if not (s.get("curseforge") or s.get("companion"))))
        if not args.write:
            print("Static checks passed. No files written.")
            return
        out = args.write.resolve()
        if out.exists() or out.is_relative_to(args.instance.resolve() / "minecraft"):
            raise Error("Choose a new directory outside minecraft/")
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as temp:
            pending = Path(temp) / "release"
            pending.mkdir()
            for name, data in output.items():
                (pending / name).write_bytes(data)
                print(f"  {name}  {len(data):,} bytes")
            pending.rename(out)
        print(f"Created {out}. Nothing uploaded.")
    except (Error, OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as exc:
        sys.exit(f"Build aborted: {exc}")


if __name__ == "__main__":
    main()
