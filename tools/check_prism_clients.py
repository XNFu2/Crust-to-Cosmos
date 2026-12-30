"""Read-only comparison of CTC CurseForge, Prism-Full and legacy Client-Full ZIPs.

python -X utf8 -B tools/check_prism_clients.py CLIENT FULL [--previous OLD_CLIENT OLD_FULL]
    [--index pack/mods] [--previous-index OLD_PACK_MODS] [--instance PRISM_INSTANCE [--verify-installed]]

Each ZIP needs its adjacent SHA256SUMS.txt. Use matching Packwiz metadata for
each pair. Exit 1 for inconsistent packages, 2 for usage, 3 for mismatched
instance records or content. No game launch, downloads, extractions or instance writes.
"""
import argparse
from configparser import ConfigParser, Error as ConfigError
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import sys
import tomllib
from zipfile import BadZipFile, ZipFile

import prism_full
from release_check import _entries, _require, _same

TRIM_TAG = "kubejs/data/blueprint/tags/trim_material/generates_overrides.json"


@dataclass
class Pair:
    manifest: dict
    ids: set
    downloads: set
    content: dict
    native: bool = False

    @property
    def jars(self):
        return sum(n.startswith("mods/") for n in self.content)


def manifest_ids(manifest):
    refs = manifest["files"]
    _require(isinstance(refs, list) and refs, "Expected the ordinary ZIP first")
    ids = {r["fileID"] for r in refs if r["required"] is True}
    _require(len(ids) == len(refs) == len({r["projectID"] for r in refs})
             and all(type(r[k]) is int and r[k] > 0 for r in refs for k in ("projectID", "fileID")),
             "Duplicate project/file ID or optional reference")
    return ids


def check_native(normal, embedded, paths, m, names, checks):
    """Check instance metadata independently of the author's local Prism profile."""
    cfg = ConfigParser(interpolation=None)
    cfg.optionxform = str
    cfg.read_string(embedded.read("instance.cfg").decode("utf-8-sig"))
    name = f"Crust-to-Cosmos-{m['version']}-Prism-Full"
    key = f"Flame_{name}_Icon"
    _require(cfg.sections() == ["General"] and not cfg.defaults() and dict(cfg["General"]) == {
        "ConfigVersion": "1.3", "InstanceType": "OneSix", "ManagedPack": "true",
        "ManagedPackType": "flame", "ManagedPackID": "", "ManagedPackVersionID": "",
        "ManagedPackVersionName": "", "ManagedPackName": name, "name": name, "iconKey": key,
    }, "Unexpected instance settings")
    _require(embedded.read(key + ".png") == normal.read("icon.png"), "Different Prism icon")
    mc = m["minecraft"]
    loaders = mc["modLoaders"]
    _require(len(loaders) == 1 and loaders[0]["primary"] is True
             and loaders[0]["id"].startswith("neoforge-"), "Unexpected loader")
    _require(json.loads(embedded.read("mmc-pack.json")) == {
        "formatVersion": 1, "components": [
            {"uid": "net.minecraft", "version": mc["version"], "important": True},
            {"uid": "net.neoforged", "version": loaders[0]["id"][len("neoforge-"):]},
        ]}, "Different Prism game versions")
    _require(embedded.read("flame/manifest.json") == normal.read("manifest.json"), "Different Prism manifest")
    overrides = {n.removeprefix("overrides/") for n in _entries(normal) if n.startswith("overrides/")}
    records = embedded.read("flame/overrides.txt").decode("utf-8").splitlines()
    _same(set(records), overrides, "Prism overrides")
    _require(len(records) == len(overrides), "Duplicate Prism override records")
    indexes = {n for n in paths if n.startswith("minecraft/mods/.index/") and n.endswith(".pw.toml")}
    remaining = names.copy()
    for path in indexes:
        raw = embedded.read(path)
        meta = tomllib.loads(raw.decode("utf-8"))
        _require(path.count("/") == 3 and prism_full._encode(meta) == raw, "Unexpected Prism metadata")
        cf, jar = meta["update"]["curseforge"], "mods/" + meta["filename"]
        _require(remaining.pop((cf["project-id"], cf["file-id"]), None) == jar
                 and checks[jar]["hash-format"] == "sha1"
                 and checks[jar]["hash"].lower() == meta["download"]["hash"].lower(),
                 f"Different Prism mod mapping: {path}")
    _require(not remaining, f"Missing {len(remaining)} Prism indexes")
    game = overrides | set(names.values())
    prism_full._check_paths(paths)
    _same(paths, {"instance.cfg", "mmc-pack.json", key + ".png", "flame/manifest.json",
                  "flame/overrides.txt"} | indexes | {"minecraft/" + n for n in game}, "Prism ZIP")
    return game


def checked_pair(ordinary, full, index, *, trusted=None):
    for i, path in enumerate((ordinary, full)):
        with path.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        if trusted is not None:
            _require(digest == trusted[i], f"Not the original release: {path.name}")
        sums = path.with_name("SHA256SUMS.txt").read_text("utf-8-sig").splitlines()
        _require(f"{digest}  {path.name}" in sums, f"Unverified ZIP: {path.name}")
    with ZipFile(ordinary) as normal, ZipFile(full) as embedded:
        base, all_files = _entries(normal), _entries(embedded)
        m = json.loads(normal.read("manifest.json"))
        _require(m["manifestType"] == "minecraftModpack" and m["manifestVersion"] == 1
                 and m["overrides"] == "overrides", "Expected a CurseForge pack")
        ids = manifest_ids(m)
        native = "instance.cfg" in all_files
        refs = {(r["projectID"], r["fileID"]) for r in m["files"]}
        names, checks = {}, {}
        for p in index.glob("*.pw.toml"):
            meta = tomllib.loads(p.read_text("utf-8-sig"))
            cf = meta.get("update", {}).get("curseforge", {})
            key = cf.get("project-id"), cf.get("file-id")
            if key not in refs:
                continue
            jar = "mods/" + meta["filename"]
            _require(key not in names and jar.count("/") == 1 and jar.endswith(".jar"),
                     f"Duplicate reference or unexpected file: {p.name}")
            names[key] = jar
            checks[jar] = meta["download"]
        _same(names.keys(), refs, "Packwiz mappings for this version")
        downloads = set(names.values())
        _require(len(downloads) == len(ids), "Multiple projects use the same JAR path")
        additions = {"overrides/" + n for n in downloads}
        _require(not base.intersection(additions), "Both embedded and downloaded")
        if native:
            prefix = "minecraft/"
            game = check_native(normal, embedded, all_files, m, names, checks)
        else:
            prefix = "overrides/"
            _require(json.loads(embedded.read("manifest.json")) == dict(m, files=[]),
                     "Full manifest differs beyond files[]")
            _same(all_files, base | additions, "Full vs ordinary")
            game = {n.removeprefix(prefix) for n in all_files if n.startswith(prefix)}
            for name in base - {"manifest.json"}:
                if not name.startswith(prefix):
                    _require(normal.read(name) == embedded.read(name), f"Changed shared file: {name}")
        content = {}
        for rel in sorted(game):
            name = prefix + rel
            _require(not rel.startswith("mods/") or (rel.count("/") == 1 and rel.endswith(".jar")),
                     f"Unexpected mods entry: {name}")
            sha = hashlib.sha256()
            indexed = hashlib.new(checks[rel]["hash-format"]) if rel in checks else None
            with embedded.open(name) as f:
                while chunk := f.read(1024 * 1024):
                    sha.update(chunk)
                    if indexed:
                        indexed.update(chunk)
            if indexed:
                _require(indexed.hexdigest() == checks[rel]["hash"].lower(), f"Indexed JAR mismatch: {rel}")
            else:
                _require(hashlib.sha256(normal.read("overrides/" + rel)).digest() == sha.digest(),
                         f"Changed shared file: {rel}")
            content[rel] = sha.hexdigest()
    pair = Pair(m, ids, downloads, content, native)
    if native:
        print(f"Prism-Full 原生实例，索引 {len(ids)}，覆盖记录 {len(content) - len(ids)}")
    print(f"{m['version']}  普通包引用 {len(ids)}，内嵌 JAR "
          f"{pair.jars - len(ids)}，Full 内嵌 JAR {pair.jars}，"
          f"两者对应 {len(content)} 份相同文件")
    return pair


def compare(old, new):
    _require(old.manifest["name"] == new.manifest["name"], "Different modpacks")
    if old.manifest["minecraft"] != new.manifest["minecraft"]:
        print("两版游戏环境不同，以下清单差异未计入游戏或加载器下载")
    a, b = old.content, new.content
    changed = {n for n in a.keys() & b.keys() if a[n] != b[n]}
    for label, paths in (("新增", b.keys() - a.keys()), ("变化", changed), ("移除", a.keys() - b.keys())):
        print(f"{label} {len(paths)}，其中模组 {sum(n.startswith('mods/') for n in paths)}")
    print("以下为 Prism 12 按清单计算的条目数，不代表实际网络请求或已成功升级")
    sources = [("普通", old.ids)]
    if old.native:
        sources.append(("Prism-Full", old.ids))
    else:
        sources += [("旧 Full 未迁移", set()), ("旧 Full 迁移后", old.ids)]
    targets = [("普通", new.ids)]
    if not new.native:
        targets.append(("旧 Full", set()))
    for src, before in sources:
        for dst, after in targets:
            print(f"{src} -> {dst}  跳过 {len(before & after)}，待解析 {len(after - before)}，"
                  f"旧引用待清理 {len(before - after)}，目标内嵌 JAR "
                  f"{new.jars - len(after)}")


def verify_game_files(root, pair, *, alias):
    # Use only the checked archive inventory. Never follow paths from overrides.txt.
    prism_full._check_paths(pair.content)
    root = root.resolve(strict=True)
    games = [root / n for n in ("minecraft", ".minecraft") if os.path.lexists(root / n)]
    if len(games) != 1 or not games[0].is_dir() or games[0].resolve() != games[0]:
        print("无法确认唯一的游戏目录")
        return False
    game = games[0]
    if alias and any(os.path.lexists(game / n) for n in ("json", "json.disabled")):
        print("覆盖记录中的 json 与游戏根目录实际条目冲突，请先备份并核查")
        return False
    for rel, expected in pair.content.items():
        path = game / rel
        if path.resolve() != path or not path.is_file():
            print("缺失或链接路径", rel)
            return False
        if rel.startswith("mods/") and os.path.lexists(path.with_name(path.name + ".disabled")):
            print("发现同名禁用副本", rel)
            return False
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                print("安装文件 SHA-256 不符", rel)
                return False
    print(f"随包游戏文件 {len(pair.content)} 项 SHA-256 全部匹配，未检查额外文件和索引")
    if alias:
        print("警告：Prism 12 把上面的真实路径误记为 json，已核实内容，未修改记录")
    return True


def inspect_records(root, pair, *, verify_installed=False):
    flame = root / "flame"
    recorded = json.loads((flame / "manifest.json").read_text("utf-8-sig"))
    expected = set(pair.content)
    if recorded == dict(pair.manifest, files=[]):
        variant = "旧 Full"
    elif recorded == pair.manifest:
        variant = "普通或兼容 Full"
        expected -= pair.downloads
    else:
        print("实例清单与所选版本不符")
        return False
    lines = (flame / "overrides.txt").read_text("utf-8-sig").splitlines()
    seen = set(lines)
    print(f"实例清单 {recorded['version']} {variant}，覆盖记录 {len(lines)}，"
          f"重复 {len(lines) - len(seen)}，缺少 {len(expected - seen)}，额外 {len(seen - expected)}")
    missing, extra = expected - seen, seen - expected
    if missing or extra:
        print("缺少项示例", sorted(missing)[:3], "额外项示例", sorted(extra)[:3])
    # Keep record-only and archive checks strict. The observed Prism 12 alias
    # can only be accounted for after checking the real file and its contents.
    alias = missing == {TRIM_TAG} and extra == {"json"}
    if len(lines) != len(seen) or (expected != seen and not (verify_installed and alias)):
        return False
    return not verify_installed or verify_game_files(root, pair, alias=alias)


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("client", type=Path)
    cli.add_argument("full", type=Path)
    cli.add_argument("--index", type=Path, default=Path(__file__).resolve().parents[1] / "pack/mods")
    cli.add_argument("--previous", type=Path, nargs=2, metavar=("OLD_CLIENT", "OLD_FULL"))
    cli.add_argument("--previous-index", type=Path)
    cli.add_argument("--instance", type=Path, help="check recorded manifest and override paths for the target pair")
    cli.add_argument("--verify-installed", action="store_true",
                     help="also hash all packaged game files; allow only the verified Prism 12 trim tag alias")
    args = cli.parse_args()
    if args.verify_installed and not args.instance:
        cli.error("--verify-installed requires --instance")
    if args.previous_index and not args.previous:
        cli.error("--previous-index requires --previous")
    new = checked_pair(args.client, args.full, args.index)
    if args.previous:
        old = checked_pair(*args.previous, args.previous_index or args.index)
        compare(old, new)
    if args.instance and not inspect_records(args.instance, new, verify_installed=args.verify_installed):
        return 3
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, KeyError, ValueError, TypeError, BadZipFile, ConfigError) as exc:
        sys.exit(f"Prism package check failed: {exc}")
