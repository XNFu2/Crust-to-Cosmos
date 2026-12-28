"""Read-only checks for release_bundle.py. Call verify(instance, client_zip, server_dir)."""
import fnmatch
import hashlib
import json
from pathlib import Path
import struct
import tomllib
from zipfile import BadZipFile, ZipFile


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _same(actual, expected, label):
    missing, extra = expected - actual, actual - expected
    _require(not missing and not extra, f"{label}: {len(missing)} missing {sorted(missing)[:4]}, {len(extra)} unexpected {sorted(extra)[:4]}")


def _matches(name, patterns):
    # Like sync-and-export.ps1, **/ also covers files directly in the root.
    return any(fnmatch.fnmatchcase(name.lower(), p.lower()) or
               (p.startswith("**/") and fnmatch.fnmatchcase(name.lower(), p[3:].lower()))
               for p in patterns)


def _inventory(mc, sync):
    excluded = sync["excludeMods"] + sync.get("disabledContent", []) + [
        "mc_dev_bridge*", "modpackassistant*", "craftingrecipeexporter*", "jecharacters*", "i18nupdatemod*"]
    mods = mc / "mods"
    jars = {p.name: p for p in mods.glob("*.jar") if not _matches(p.name, excluded)}
    indexed = {}
    for path in (mods / ".index").glob("*.pw.toml"):
        meta = tomllib.loads(path.read_text("utf-8-sig"))
        name = meta["filename"]
        if name not in jars:
            continue
        if _matches(path.name, excluded):
            del jars[name]
            continue
        cf = meta["update"]["curseforge"]
        _require(name not in indexed, "Duplicate Prism index entry")
        indexed[name] = (cf["project-id"], cf["file-id"])
        download = meta["download"]
        with jars[name].open("rb") as stream:
            digest = hashlib.file_digest(stream, download["hash-format"]).hexdigest()
        _require(digest == download["hash"].lower(), f"Stale Prism metadata for {name}")
    _require(indexed and len(set(indexed.values())) == len(indexed), "Empty or duplicate CurseForge index")
    raw = {"mods/" + n: jars[n] for n in jars.keys() - indexed.keys()}
    return indexed, jars, raw


def _files(mc, sync):
    dirs = {d["name"]: d["exclude"] for d in sync["syncDirectories"]}
    _same(set(dirs), {"kubejs", "configureddefaults"}, "Sync directories")
    dirs["config"] = sync["configExclude"]
    for folder, exclusions in dirs.items():
        base = mc / folder
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(base).as_posix()
            if folder == "config" and not _matches(rel, sync["configInclude"]):
                continue
            if _matches(rel, exclusions):
                continue
            name = folder + "/" + rel
            _require(not name.lower().startswith(("kubejs/logs/", "kubejs/local/", "kubejs/probe/",
                                                  "kubejs/exported/", "kubejs/config/web_server.json",
                                                  "kubejs/config/probe-settings.json")) and
                     not name.lower().endswith((".jar", ".disabled", ".log", ".bak", ".tmp", ".d.ts")),
                     "Development or temporary file in sync selection")
            yield name, path


def _shared(name):
    if name.startswith("config/"):
        return (not name.startswith(("config/fancymenu/", "config/drippyloadingscreen/"))
                and name.endswith((".json", ".json5", ".toml", ".snbt", ".properties")))
    return (name == "kubejs/config/common.json" or name.startswith("kubejs/data/") or
            (name.startswith(("kubejs/startup_scripts/", "kubejs/server_scripts/")) and name.endswith(".js")))


def _entries(z):
    names = [i.filename for i in z.infolist() if not i.is_dir()]
    _require(len({n.casefold() for n in names}) == len(names), "Duplicate ZIP entries")
    return set(names)


def _check_data(data, spec, name):
    _require(len(data) == spec["size"] and hashlib.sha256(data).hexdigest() == spec["sha256"],
             f"Server size or SHA-256 mismatch for {name}")


def _motion(client):
    for layout, stem in (("title", "main"), ("resources", "loading")):
        asset = f"/config/fancymenu/assets/ctc/{stem}"
        text = client.read(f"overrides/config/fancymenu/customization/ctc_{layout}.txt").decode()
        _require(f"image_path = [source:local]{asset}.apng" in text and
                 f"fallback_path = [source:local]{asset}.png" in text,
                 f"Invalid FancyMenu references for {stem}")
        client.getinfo(f"overrides{asset}.png")
        data = client.read(f"overrides{asset}.apng")
        _require(data.startswith(b"\x89PNG\r\n\x1a\n") and
                 struct.unpack_from(">II", data, 16) == (640, 360) and
                 b"acTL" + struct.pack(">II", 34, 0) in data and data.count(b"fcTL") == 34,
                 f"Incorrect APNG dimensions, frames or loop for {stem}")
    drippy = client.read("overrides/config/drippyloadingscreen/options.txt")
    _require(b"early_loading_background_texture_path = '/config/fancymenu/assets/ctc/loading.apng'" in drippy,
             "Invalid Drippy animation reference")


def _verify(root, client, server):
    pack = tomllib.loads((root / "pack/pack.toml").read_text("utf-8-sig"))
    sync = json.loads((root / "pack/sync-manifest.json").read_bytes())
    mc = root / "minecraft"
    indexed, jars, raw = _inventory(mc, sync)
    expected = dict(_files(mc, sync))
    shared = {n for n in expected if _shared(n)}
    expected.update(raw)
    _same({p.name for p in server.iterdir()}, {"ctc-server.zip", "server-manifest.json",
          "server-overrides.zip", "ctc-companion.jar"}, "Server artifacts")
    with ZipFile(server / "ctc-server.zip") as installer:
        scripts = _entries(installer)
        _same(scripts - {"source.txt", "release.json"}, {"update.py", "install.bat", "install.sh",
              "README.md", "quest-writebacks.json"}, "Installer")
        _require(installer.testzip() is None, "Damaged installer")
    manifest = json.loads((server / "server-manifest.json").read_bytes())
    files = manifest["files"]
    mods = {n for n in files if n.startswith("mods/")}
    _same(files.keys() - mods, shared, "Shared server manifest")
    _require(mods <= {"mods/" + n for n in jars}, "Server mod outside client inventory")
    companions = [n for n in raw if n.startswith("mods/crust_to_cosmos-")]
    _require(len(companions) == 1 and companions[0] in mods and files[companions[0]].get("companion"),
             "Missing or duplicate companion")
    _require((server / "ctc-companion.jar").read_bytes() == raw[companions[0]].read_bytes(),
             "Server companion differs from source")
    for name in mods:
        spec = files[name]
        jar = jars[name.removeprefix("mods/")]
        data = jar.read_bytes()
        _check_data(data, spec, name)
        _require(hashlib.sha1(data).hexdigest() == spec["sha1"], f"Server SHA-1 mismatch for {name}")
        if "curseforge" in spec:
            cf = spec["curseforge"]
            _require(indexed.get(jar.name) == (cf["project"], cf["file"]), f"Incorrect server source for {name}")
    overrides = server / "server-overrides.zip"
    _check_data(overrides.read_bytes(), manifest["overrides"], overrides.name)
    with ZipFile(client) as cf, ZipFile(overrides) as srv:
        _same(_entries(srv), shared, "Server overrides")
        _same(_entries(cf) - {"modlist.html"}, {"manifest.json", "icon.png"} | {"overrides/" + n for n in expected},
              "CurseForge ZIP")
        _require(cf.read("icon.png") == (root / "branding/ctc-icon-1024.png").read_bytes(),
                 "Prism import icon differs from branding")
        meta = json.loads(cf.read("manifest.json"))
        _require(meta["overrides"] == "overrides" and meta["version"] == manifest["version"] == pack["version"]
                 and meta["minecraft"]["version"] == manifest["minecraft"] == pack["versions"]["minecraft"]
                 and manifest["neoforge"] == pack["versions"]["neoforge"]
                 and [v["id"] for v in meta["minecraft"]["modLoaders"]] == ["neoforge-" + manifest["neoforge"]],
                 "Incorrect pack, Minecraft or NeoForge version or overrides root")
        pairs = {(v["projectID"], v["fileID"]) for v in meta["files"] if v["required"] is True}
        _require(len(pairs) == len(meta["files"]), "Duplicate or optional CurseForge mod")
        _same(pairs, set(indexed.values()), "CurseForge project/file pairs")
        for name, path in expected.items():
            data = cf.read("overrides/" + name)
            _require(data == path.read_bytes(), f"Client payload differs for {name}")
            if name in shared:
                if name == "config/fml.toml":
                    _require(tomllib.loads(data.decode("utf-8-sig"))["earlyWindowProvider"] == "drippy_early_window",
                             "Unexpected client loading provider")
                    data = data.replace(b"drippy_early_window", b"fmlearlywindow", 1)
                _require(data == srv.read(name), f"Server payload differs for {name}")
                _check_data(data, files[name], name)
        _motion(cf)
    print(f"Verified: {len(indexed)} CurseForge, {len(raw)} local, {len(mods)} server mods, "
          f"{len(expected) - len(raw)} client overrides, {len(shared)} shared, 2 APNG")


def verify(root: Path, client: Path, server: Path) -> None:
    """Raise ValueError on mismatch without exposing local paths."""
    try:
        _verify(root, client, server)
    except (OSError, BadZipFile, KeyError, TypeError, AttributeError, RuntimeError, struct.error) as exc:
        raise ValueError(f"Missing or malformed release input ({type(exc).__name__})") from None
