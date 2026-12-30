"""Create a fresh Prism instance from a pre-verified CTC CurseForge client."""
import hashlib
import json
import re
import tomllib
from zipfile import ZIP_DEFLATED, ZipFile

from release_check import _entries, _require, _same

EXT = "x-prismlauncher-"
FIELDS = {"name": str, "filename": str, "side": str, EXT + "loaders": list,
          EXT + "mc-versions": list, EXT + "release-type": str,
          EXT + "version-number": str, EXT + "lock-update": bool}
DEPS = EXT + "dependencies"


def _encode(meta):
    """Rebuild TOML from known fields only, discarding comments and local formatting."""
    download = meta["download"]
    cf = meta["update"]["curseforge"]
    _require(meta.keys() <= FIELDS.keys() | {"download", "update", DEPS}
             and {"filename", "name", "side"} <= meta.keys()
             and meta["update"].keys() == {"curseforge"}
             and cf.keys() == {"project-id", "file-id"}
             and download.keys() <= {"hash", "hash-format", "mode", "url"}
             and download.get("url", "") == "" and download["mode"] == "metadata:curseforge"
             and download["hash-format"] == "sha1", "Unexpected Prism metadata")
    lines = []

    def field(key, value):
        for item in value if isinstance(value, list) else [value]:
            if isinstance(item, str):
                _require(not re.search(r"[\\\x00-\x1f]|://|[A-Za-z]:/|^/", item), "Unsafe metadata")
        lines.append(f"{key} = {json.dumps(value, ensure_ascii=False)}")

    for key, kind in FIELDS.items():
        if key in meta:
            value = meta[key]
            _require(type(value) is kind and (kind != list or all(type(x) is str for x in value)),
                     f"Invalid {key}")
            field(key, value)
    for section, data in (("download", download), ("update.curseforge", cf)):
        lines.append(f"\n[{section}]")
        for key, value in data.items():
            _require(type(value) is (int if data is cf else str), f"Invalid {key}")
            field(key, value)
    deps = meta.get(DEPS, [])
    _require(type(deps) is list, "Invalid dependency list")
    if DEPS in meta and not deps:
        lines.insert(0, DEPS + " = []")
    for dep in deps:
        _require(dep.keys() == {"addonId", "type"} and re.fullmatch("[0-9]+", dep["addonId"])
                 and dep["type"] in {"OPTIONAL", "REQUIRED", "EMBEDDED"}, "Invalid dependency")
        lines.append(f"\n[[{DEPS}]]")
        for key, value in dep.items():
            field(key, value)
    text = "\n".join(lines) + "\n"
    _require(tomllib.loads(text) == meta, "Prism metadata round-trip failed")
    return text.encode()


def _indexes(index_dir, files, additions):
    pairs = {(f["projectID"], f["fileID"]) for f in files if f["required"] is True}
    _require(pairs and len(pairs) == len(files) == len(additions), "Unexpected mod count")
    entries, hashes = {}, {}
    for path in index_dir.glob("*.pw.toml"):
        meta = tomllib.loads(path.read_text("utf-8-sig"))
        name = "overrides/mods/" + meta["filename"]
        if name not in additions:
            continue
        _require(name not in hashes and additions[name].name == meta["filename"], "Wrong index filename")
        entries["minecraft/mods/.index/" + path.name] = _encode(meta)
        cf = meta["update"]["curseforge"]
        pair = cf["project-id"], cf["file-id"]
        _require(pair in pairs, f"Wrong CurseForge reference for {name}")
        pairs.remove(pair)
        hashes[name] = meta["download"]["hash"].lower()
    _same(hashes.keys(), additions.keys(), "Indexed mods")
    return entries, hashes


def _metadata(manifest, icon, overrides):
    mc = manifest["minecraft"]
    loaders = mc["modLoaders"]
    _require(len(loaders) == 1 and loaders[0]["primary"] is True
             and re.fullmatch(r"neoforge-\d+(?:\.\d+)+(?:-beta)?", loaders[0]["id"])
             and re.fullmatch(r"\d+(?:\.\d+)+", mc["version"]), "Expected Minecraft + NeoForge")
    _require(manifest["name"] == "Crust to Cosmos" and re.fullmatch(r"[A-Za-z0-9.-]+", manifest["version"])
             and manifest["overrides"] == "overrides", "Expected a CTC release")
    name = f"Crust-to-Cosmos-{manifest['version']}-Prism-Full"
    key = f"Flame_{name}_Icon"
    cfg = ("[General]\nConfigVersion=1.3\nInstanceType=OneSix\nManagedPack=true\nManagedPackType=flame\n"
           "ManagedPackID=\nManagedPackVersionID=\nManagedPackVersionName=\n"
           f"ManagedPackName={name}\nname={name}\niconKey={key}\n")
    components = [{"uid": "net.minecraft", "version": mc["version"], "important": True},
                  {"uid": "net.neoforged", "version": loaders[0]["id"].removeprefix("neoforge-")}]
    return {"instance.cfg": cfg.encode(),
            "mmc-pack.json": json.dumps({"formatVersion": 1, "components": components}, indent=2).encode(),
            key + ".png": icon,
            "flame/overrides.txt": "".join(n.removeprefix("overrides/") + "\n"
                                           for n in sorted(overrides)).encode()}


def _check_paths(names):
    folded = {n.casefold() for n in names}
    _require(len(folded) == len(names), "Duplicate output path")
    for name in folded:
        parts = name.split("/")
        _require(not re.search(r'[\\:\x00-\x1f<>?"|*]', name)
                 and all(p and not p.endswith((" ", ".")) for p in parts)
                 and not any("/".join(parts[:i]) in folded for i in range(1, len(parts))),
                 f"Unsafe or conflicting path {name}")


def layout(source, manifest, additions, index_dir):
    """Plan a new Prism instance without reading any player's instance settings."""
    names = _entries(source)
    overrides = names - {"manifest.json", "modlist.html", "icon.png"}
    _require(all(n.startswith(("overrides/config/", "overrides/configureddefaults/",
                               "overrides/kubejs/")) or re.fullmatch(r"overrides/mods/[^/]+\.jar", n)
                 for n in overrides), "Unexpected override")
    _require(all(re.fullmatch(r"overrides/mods/[^/]+\.jar", n) for n in additions), "Unexpected addition")
    raw = source.read("manifest.json")
    _require(json.loads(raw) == manifest, "Original manifest required")
    entries = _metadata(manifest, source.read("icon.png"), overrides)
    entries["flame/manifest.json"] = raw
    indexes, hashes = _indexes(index_dir, manifest["files"], additions)
    entries.update(indexes)
    originals = {"minecraft/" + n.removeprefix("overrides/"): n for n in sorted(overrides)}
    jars = {"minecraft/" + n.removeprefix("overrides/"): n for n in sorted(additions)}
    paths = [*entries, *originals, *jars]
    _check_paths(paths)
    return entries, originals, jars, hashes


def build(source, target, manifest, additions, index_dir):
    """The caller checks the ordinary release inventory and stages a new target."""
    entries, originals, jars, hashes = layout(source, manifest, additions, index_dir)
    paths = [*entries, *originals, *jars]
    with ZipFile(target, "x", ZIP_DEFLATED, compresslevel=1) as out:
        for name, data in entries.items():
            out.writestr(name, data)
        for name, original in originals.items():
            out.writestr(name, source.read(original))
        for name, original in jars.items():
            out.write(additions[original], name)

    with ZipFile(target) as result:
        _require(result.namelist() == paths, "Unexpected Prism ZIP layout")
        for name, data in entries.items():
            _require(result.read(name) == data, f"Changed metadata {name}")
        for name, original in originals.items():
            _require(result.read(name) == source.read(original), f"Changed override {name}")
        for name, original in jars.items():
            data = result.read(name)
            _require(hashlib.sha1(data).hexdigest() == hashes[original]
                     and data == additions[original].read_bytes(), f"Wrong indexed JAR {name}")
