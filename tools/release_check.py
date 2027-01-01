"""Read-only checks for release_bundle.py. Use python -B tools/release_check.py BUNDLE_DIR."""
import argparse
import fnmatch
import hashlib
import io
import json
from pathlib import Path
import struct
import sys
import tomllib
from zipfile import BadZipFile, ZipFile

import pack_version
from ctc_paths import data_kit, project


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
    if name == "config/servercore/optimizations.yml":
        return True
    if name.startswith("config/"):
        return (not name.startswith(("config/fancymenu/", "config/drippyloadingscreen/"))
                and name.endswith((".json", ".json5", ".toml", ".snbt", ".properties")))
    return (name == "kubejs/config/common.json" or name.startswith("kubejs/data/") or
            (name.startswith(("kubejs/startup_scripts/", "kubejs/server_scripts/")) and name.endswith(".js")))


def _entries(z):
    names = [i.filename for i in z.infolist() if not i.is_dir()]
    _require(len({n.casefold() for n in names}) == len(names), "Duplicate ZIP entries")
    return set(names)


def _server_jars(mc, jars, rules):
    """Reconcile every enabled client JAR with exactly one side in the reviewed list."""
    slugs, origins = {}, {}
    for meta in (mc / "mods/.index").glob("*.pw.toml"):
        index = tomllib.loads(meta.read_text("utf-8-sig"))
        name = index["filename"]
        if name in jars:
            slugs[name] = meta.name.removesuffix(".pw.toml")
            origins[name] = index["update"]["curseforge"]
    server = set(rules["server"])
    all_mods = rules["server"] + rules["client"]
    _require(server and len(set(all_mods)) == len(all_mods), "Invalid mod classifications")
    names = {}
    for filename in jars:
        candidates = [slug for slug, pattern in rules["local"].items() if _matches(filename, [pattern])]
        if filename in slugs:
            candidates.append(slugs[filename])
        _require(len(candidates) == 1 and candidates[0] not in names, f"Ambiguous mod source: {filename}")
        names[candidates[0]] = "mods/" + filename
    _same(set(names), set(all_mods), "Server classification")
    result = {}
    for slug in server:
        name = names[slug]
        cf = origins.get(name[5:])
        spec = {"slug": slug}
        if slug == "crust_to_cosmos":
            spec.update(companion=True, version=name.removeprefix("mods/crust_to_cosmos-").removesuffix(".jar"))
        elif cf and cf.get("allowModDistribution") is not False and slug not in rules.get("modrinthOnly", []):
            spec["curseforge"] = {"project": cf["project-id"], "file": cf["file-id"]}
        result[name] = spec
    return result


def _installer(installer, srv, source, origins, receiver):
    """Independently check the exact installer payload, without importing packaged code."""
    def description(data):
        return dict(size=len(data), sha256=hashlib.sha256(data).hexdigest())

    scripts = {"install.bat", "install.sh", "update.py", "quest-writebacks.json", "README.md"}
    assets = {"server-manifest.json", "server-overrides.zip", "ctc-companion.jar"}
    with ZipFile(installer) as z:
        _same(_entries(z), scripts | assets, "Installer ZIP")
        _require(len(z.infolist()) == len(scripts | assets), "Unexpected installer directory")
        for name in scripts:
            original = source / ("INSTALL.md" if name == "README.md" else name)
            body = original.read_text("utf-8").encode()
            if name == "install.bat":
                body = body.replace(b"\n", b"\r\n")
            _require(z.read(name) == body, f"Different installer script or instructions: {name}")
        manifest = json.loads(z.read("server-manifest.json"))
        contents = _entries(srv)
        _same(set(manifest["files"]), contents, "Installer manifest")
        body = z.read("server-overrides.zip")
        _require(manifest["overrides"] == description(body), "Installer override archive hash mismatch")
        with ZipFile(io.BytesIO(body)) as overrides:
            bundled = contents - origins.keys()
            _same(_entries(overrides), bundled, "Installer overrides")
            _require(len(overrides.infolist()) == len(bundled), "Unexpected overrides directory")
            for name in sorted(contents):
                data = srv.read(name)
                spec = description(data)
                if name in bundled:
                    _require(overrides.read(name) == data, f"Installer override differs: {name}")
                if name.startswith("mods/"):
                    spec.update(sha1=hashlib.sha1(data).hexdigest())
                    if name == receiver:
                        spec.update(archive=True, slug="mc_dev_bridge_data", version="0.3.1")
                    else:
                        spec.update(origins[name])
                    if spec.get("companion"):
                        _require(z.read("ctc-companion.jar") == data, "Installer companion differs")
                _require(manifest["files"][name] == spec, f"Installer file metadata differs: {name}")
        print(f"Installer verified: {len(contents)} managed files, {len(bundled)} bundled overrides")


def _feed(feed_dir, srv, origins, receiver):
    """Independently check a pure update feed directory against the server ZIP."""
    def description(data):
        return dict(size=len(data), sha256=hashlib.sha256(data).hexdigest())

    feed_dir = Path(feed_dir)
    _require(feed_dir.is_dir() and feed_dir.resolve() == feed_dir.absolute(),
             "Unexpected feed directory redirection")
    manifest_path = feed_dir / "server-manifest.json"
    _require(manifest_path.is_file() and not manifest_path.is_symlink(), "Missing feed manifest")
    manifest = json.loads(manifest_path.read_bytes())
    contents = _entries(srv)
    names = {p.name for p in feed_dir.iterdir()}
    expected_names = {"server-manifest.json", "server-overrides.zip"}
    if any(s.get("companion") for s in manifest["files"].values()):
        expected_names.add("ctc-companion.jar")
    _same(names, expected_names, "Server feed")
    _same(set(manifest["files"]), contents, "Server feed manifest")
    body = (feed_dir / "server-overrides.zip").read_bytes()
    _require(manifest["overrides"] == description(body), "Server feed override archive hash mismatch")
    with ZipFile(io.BytesIO(body)) as overrides:
        bundled = contents - origins.keys()
        _same(_entries(overrides), bundled, "Server feed overrides")
        _require(len(overrides.infolist()) == len(bundled), "Unexpected server feed overrides directory")
        for name in sorted(contents):
            data = srv.read(name)
            spec = description(data)
            if name in bundled:
                _require(overrides.read(name) == data, f"Server feed override differs: {name}")
            if name.startswith("mods/"):
                spec.update(sha1=hashlib.sha1(data).hexdigest())
                if name == receiver:
                    spec.update(archive=True, slug="mc_dev_bridge_data", version="0.3.1")
                else:
                    spec.update(origins[name])
                if spec.get("companion"):
                    _require((feed_dir / "ctc-companion.jar").read_bytes() == data,
                             "Server feed companion differs")
            _require(manifest["files"][name] == spec, f"Server feed file metadata differs: {name}")
    print(f"Server feed verified: {len(contents)} managed files, {len(bundled)} bundled overrides")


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


def _verify(root, client, server, bridge_kit, rules, installer, feed=None):
    version = pack_version.read_version(root)
    pack_version.verify(client, root, version)
    pack_version.verify(server, root, version)
    pack = tomllib.loads((root / "pack/pack.toml").read_text("utf-8-sig"))
    sync = json.loads((root / "pack/sync-manifest.json").read_bytes())
    mc = root / "minecraft"
    indexed, jars, raw = _inventory(mc, sync)
    expected = dict(_files(mc, sync))
    shared = {n for n in expected if _shared(n)}
    _require("config/servercore/optimizations.yml" in shared, "Missing ServerCore config or whitelist")
    expected.update(raw)
    _require(not any(n.lower().endswith("/crust-to-cosmos-zh_cn.zip") for n in expected),
             "The standalone translation must be distributed separately")
    receiver = "mods/mc_dev_bridge_data-0.3.1.jar"
    adapter = "kubejs/server_scripts/mcdb_recipes.js"
    _require(adapter not in expected and not any("mc_dev_bridge" in n for n in expected),
             "Bridge files must never enter the client")
    beta = pack_version.is_beta(pack["version"])
    _require(beta == (bridge_kit is not None), "Bridge kit selection does not match the pack version")
    extra = {}
    if beta:
        with ZipFile(bridge_kit) as kit:
            extra = {n: kit.read("server/" + n) for n in (receiver, adapter)}
    origins = _server_jars(mc, jars, json.loads(rules.read_text("utf-8-sig")))
    base = set(origins)
    mods = base | {n for n in extra if n.startswith("mods/")}
    _require(len([n for n in mods if n.startswith("mods/crust_to_cosmos-")]) == 1,
             "Missing or duplicate companion")
    with ZipFile(client) as cf, ZipFile(server) as srv:
        root_file = "configureddefaults/server.properties"
        root_data = (mc / root_file).read_bytes()
        server_expected = shared | base | extra.keys() | {root_file}
        _same(_entries(srv), server_expected, "Server ZIP")
        _require(len(srv.infolist()) == len(server_expected), "Unexpected server directories")
        for name, data in extra.items():
            _require(srv.read(name) == data, f"Incorrect server-only payload: {name}")
        for name in sorted(base):
            _require(srv.read(name) == jars[name.removeprefix("mods/")].read_bytes(),
                     f"Server JAR differs from source: {name}")
        _require(srv.read(root_file) == root_data, "Server configureddefaults/server.properties differs from source")
        _same(_entries(cf) - {"modlist.html"}, {"manifest.json", "icon.png"} | {"overrides/" + n for n in expected},
              "CurseForge ZIP")
        _require(cf.read("icon.png") == (root / "branding/ctc-icon-1024.png").read_bytes(),
                 "Prism import icon differs from branding")
        meta = json.loads(cf.read("manifest.json"))
        _require(meta["overrides"] == "overrides" and meta["version"] == pack["version"]
                 and meta["minecraft"]["version"] == pack["versions"]["minecraft"]
                 and [v["id"] for v in meta["minecraft"]["modLoaders"]] == ["neoforge-" + pack["versions"]["neoforge"]],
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
        _motion(cf)
        if installer is not None:
            pack_version.verify(installer, root, version)
            _installer(installer, srv, rules.parent, origins, receiver)
        if feed is not None:
            _feed(feed, srv, origins, receiver)
    print(f"Verified: {len(indexed)} CurseForge, {len(raw)} local, {len(mods)} server mods, "
          f"{len(expected) - len(raw)} client overrides, {len(shared)} shared, 2 APNG")


def verify(root: Path, client: Path, server: Path, bridge_kit: Path | None = None,
           rules: Path | None = None, *, installer: Path | None = None, feed: Path | None = None) -> None:
    """Raise ValueError on mismatch without exposing local paths."""
    try:
        _verify(root, client, server, bridge_kit, rules or project(root) / "server/mods.json", installer, feed)
    except (OSError, BadZipFile, KeyError, TypeError, AttributeError, RuntimeError, struct.error) as exc:
        raise ValueError(f"Missing or malformed release input ({type(exc).__name__})") from None


def verify_native(folder: Path, feed_dir: Path):
    """Check a local, unexecuted pair of binaries and their feed against the checked feed."""
    files = {"CTC-Server-Installer-Windows-x64.exe": b"MZ", "CTC-Server-Installer-Linux-x64": b"\x7fELF"}
    feed_dir = Path(feed_dir)
    _require(folder.resolve() == folder.absolute(), "Unexpected native folder redirection")
    _same({p.name for p in folder.iterdir()}, set(files) | {"feed", "SHA256SUMS.txt"}, "Native output")
    _require((folder / "feed").resolve() == (folder / "feed").absolute(), "Unexpected feed redirection")
    _same({p.name for p in (folder / "feed").iterdir()}, {p.name for p in feed_dir.iterdir()},
          "Server update folder")
    def read(name):
        path = folder / name
        _require(path.resolve() == path.absolute() and path.is_file(), "Unexpected native output path")
        return path.read_bytes()
    sums = []
    for name in sorted(set(files) | {"feed/" + p.name for p in feed_dir.iterdir()}):
        data = read(name)
        if name in files:
            _require(data.startswith(files[name]), f"Wrong binary format: {name}")
        else:
            _require(data == (feed_dir / name[5:]).read_bytes(), f"Update file differs: {name}")
        sums.append(hashlib.sha256(data).hexdigest() + "  " + name)
    _require(read("SHA256SUMS.txt").decode("ascii").splitlines() == sums, "Native SHA256SUMS mismatch")
    print("Verified: Windows/Linux file signatures and hashes, update assets match the feed")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("bundle", type=Path)
    cli.add_argument("--bridge-kit", type=Path)
    cli.add_argument("--server", type=Path, help="directory containing mods.json")
    args = cli.parse_args()
    root = Path(__file__).resolve().parents[1]
    version = pack_version.sync(root)
    prefix = json.loads((root / "pack/sync-manifest.json").read_text("utf-8-sig"))["exportFilePrefix"]
    client = args.bundle / f"{prefix}-{version}.zip"
    dedicated = args.bundle / f"{prefix}-{version}-Server.zip"
    feed = args.bundle / "feed"
    kit = data_kit(root, version, args.bridge_kit)
    verify(root, client, dedicated, kit, (args.server or project(root) / "server") / "mods.json",
           feed=feed)
    sums = []
    paths = [client, dedicated, *sorted(p for p in feed.iterdir() if p.is_file())]
    for f in sorted(paths):
        with f.open("rb") as stream:
            sums.append(hashlib.file_digest(stream, "sha256").hexdigest() + "  " + f.relative_to(args.bundle).as_posix())
    recorded = (args.bundle / "SHA256SUMS.txt").read_text("utf-8-sig").splitlines()
    _same(set(recorded), set(sums), "SHA256SUMS")
    _require(len(recorded) == len(sums), "Duplicate checksums")
    native = args.bundle / "server-installer"
    if native.exists() or native.is_symlink():
        verify_native(native, feed)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(f"Verification failed: {exc}")
