"""CTC pack version: preview by default. --write syncs pack.toml and the title.
Examples: python -B tools/pack_version.py --bump patch [--write]
          python -B tools/pack_version.py --set 0.3.0-beta [--write]
          python -B tools/pack_version.py --verify <project>/dist/packs/<version>/bundle/<archive>.zip
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TOML = Path("pack/pack.toml")
ICON = Path("branding/ctc-icon-1024.png")
TITLE = Path("config/fancymenu/customization/ctc_title.txt")
NUMBER = r"(?:0|[1-9][0-9]*)"
VERSION = re.compile(rf"({NUMBER})\.({NUMBER})\.({NUMBER})(?:-([0-9a-z-]+(?:\.[0-9a-z-]+)*))?")
ASSIGN = re.compile(r"""(?m)^[ \t]*version[ \t]*=[ \t]*(["'])([^"'\r\n]+)\1[ \t]*(?:#.*)?\r?$""")
ELEMENT = re.compile(r"(?ms)^element \{\r?\n(.*?)^\}\r?$")
IDENT = re.compile(r"(?m)^[ \t]*instance_identifier = ctc-pack-version[ \t]*\r?$")
CAPTION = re.compile(r"(?m)^[ \t]*source = \^\^\^%n%CTC v([^%\r\n]+)%n%\^\^\^[ \t]*\r?$")


def validate_version(value: str) -> str:
    match = VERSION.fullmatch(value) if isinstance(value, str) else None
    if not match or len(value) > 20 or any(
        p.isdecimal() and len(p) > 1 and p[0] == "0" for p in (match[4] or "").split(".")
    ):
        raise ValueError("版本应为 0.3.0 或 0.3.0-beta，至多 20 位小写 ASCII 字符，数字段不带前导零")
    return value


def read_version(root: Path = ROOT) -> str:
    return validate_version(tomllib.loads((root / TOML).read_text("utf-8-sig")).get("version"))


def is_beta(version):
    """Numbered Betas remain readable for historical builds and upgrades."""
    suffix = VERSION.fullmatch(validate_version(version))[4]
    return suffix is not None and re.fullmatch(r"beta(?:\.[0-9]+)?", suffix) is not None


def version_key(value):
    m = VERSION.fullmatch(validate_version(value))
    parts = tuple((0, int(p)) if p.isdecimal() else (1, p) for p in (m[4] or "").split("."))
    return (*map(int, m.groups()[:3]), m[4] is None, parts)


def next_version(current, bump):
    major, minor, patch, stable, _ = version_key(current)
    beta = is_beta(current)
    suffix = "-beta" if beta else ""
    if bump == "patch":
        return f"{major}.{minor}.{patch + int(stable or beta)}{suffix}"
    if bump == "minor":
        return f"{major}.{minor + 1}.0{suffix}"
    return f"{major + 1}.0.0{suffix}"


def caption_span(text):
    elements = [m for m in ELEMENT.finditer(text) if IDENT.search(m[1])]
    if len(elements) != 1 or len(IDENT.findall(text)) != 1:
        raise ValueError("标题布局必须恰有一个 ctc-pack-version 元素，请检查 tools/menu_v4.py")
    element = elements[0]
    captions = list(CAPTION.finditer(element[1]))
    if len(captions) != 1 or len(re.findall(r"(?m)^\s*source\s*=", element[1])) != 1:
        raise ValueError("版本文本格式异常，停止自动改写")
    a, b = captions[0].span(1)
    return a + element.start(1), b + element.start(1)


def title_version(text):
    a, b = caption_span(text)
    return text[a:b]


def replace_bytes(path, before, after):
    if path.is_symlink() or path.read_bytes() != before:
        raise ValueError(f"文件已被其他程序更改或为链接，停止写入 {path}")
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as temp:
        tmp = Path(temp.name)
        try:
            temp.write(after)
        except BaseException:
            temp.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def sync(root, requested=None, bump=None, write=False):
    manifest = json.loads((root / "pack/sync-manifest.json").read_text("utf-8-sig"))
    mc = (root / "pack" / manifest["instanceMinecraftDir"].replace("\\", "/")).resolve()
    if mc != (root / "minecraft").resolve():
        raise ValueError("版本工具只管理当前实例，检查 instanceMinecraftDir")
    paths = [root / TOML, mc / TITLE]
    before = [p.read_bytes() for p in paths]
    pack, title = (data.decode("utf-8") for data in before)
    old = validate_version(tomllib.loads(pack.removeprefix("\ufeff")).get("version"))
    target = validate_version(next_version(old, bump) if bump else (old if requested is None else requested))
    if target != old:
        match = VERSION.fullmatch(target)
        if match[4] not in (None, "beta") or any(len(n) > 9 for n in match.groups()[:3]):
            raise ValueError("新版本仅使用 X.Y.Z 或 X.Y.Z-beta，每段最多 9 位。旧版 -beta.N 仅供读取")
    if version_key(target) < version_key(old):
        raise ValueError(f"拒绝从 {old} 降版到 {target}，回滚时请恢复上一份完整备份")
    matches = list(ASSIGN.finditer(pack))
    if len(matches) != 1 or matches[0][2] != old:
        raise ValueError("pack.toml 的 version 字段无法唯一定位")
    a, b = matches[0].span(2)
    x, y = caption_span(title)
    current = title[x:y]
    print(f"pack.toml  {old}  ->  {target}    FancyMenu  {current}  ->  {target}")
    if not write:
        if current != old and requested is None and bump is None:
            raise ValueError("菜单与包版本不一致，运行 --write 按 pack.toml 修复")
        return target
    after = [(pack[:a] + target + pack[b:]).encode(), (title[:x] + target + title[y:]).encode()]
    changed = []
    try:
        for i, path in enumerate(paths):
            if before[i] != after[i]:
                replace_bytes(path, before[i], after[i])
                changed.append(i)
        if any(p.read_bytes() != data for p, data in zip(paths, after)):
            raise ValueError("写入后文件不符")
    except BaseException:
        for i in reversed(changed):
            replace_bytes(paths[i], after[i], before[i])
        raise
    print(f"已更新 {len(changed)} 个文件，未执行打包或发布")
    return target


def add_icon(path, root):
    """Add the Prism import icon to a staged CurseForge export only."""
    icon = (root / ICON).read_bytes()
    if not icon.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Expected a PNG for the Prism instance icon")
    if path.suffix != ".zip" or not path.is_file():
        raise ValueError("Expected an existing CurseForge ZIP")
    with zipfile.ZipFile(path, "a") as archive:
        if archive.namelist().count("manifest.json") != 1:
            raise ValueError("Expected a single CurseForge manifest")
        if "icon.png" in archive.namelist():
            if archive.namelist().count("icon.png") != 1 or archive.read("icon.png") != icon:
                raise ValueError("Unexpected existing instance icon")
            return
        archive.writestr("icon.png", icon)


def verify(path, root, expected):
    pack = tomllib.loads((root / TOML).read_text("utf-8-sig"))
    prefix = json.loads((root / "pack/sync-manifest.json").read_text("utf-8-sig"))["exportFilePrefix"]
    if path.name.endswith("-Server-Installer.zip"):
        if path.name != f"{prefix}-{expected}-Server-Installer.zip":
            raise ValueError(f"服务端安装包归档名与包版本不一致 {path.name}")
        with zipfile.ZipFile(path) as archive:
            if archive.namelist().count("server-manifest.json") != 1:
                raise ValueError("缺少或重复的服务端更新清单")
            manifest = json.loads(archive.read("server-manifest.json"))
            if (manifest.get("format") != 1 or manifest.get("pack") != "crust_to_cosmos"
                    or manifest.get("version") != expected
                    or any(manifest.get(k) != pack["versions"][k] for k in ("minecraft", "neoforge"))):
                raise ValueError("服务端安装包清单版本、包名或加载器不符")
    elif path.name.endswith("-Server.zip"):
        if path.name != f"{prefix}-{expected}-Server.zip":
            raise ValueError(f"服务端归档名与包版本不一致 {path.name}")
        with zipfile.ZipFile(path) as archive:
            metadata = json.loads(archive.comment)
        if metadata != {"pack": "crust_to_cosmos", "version": expected,
                        "minecraft": pack["versions"]["minecraft"], "neoforge": pack["versions"]["neoforge"]}:
            raise ValueError("服务端 ZIP 注释中的包名、版本或加载器不符")
    else:
        modrinth = path.suffix == ".mrpack"
        if path.name != f"{prefix}-{expected}" + (".mrpack" if modrinth else ".zip"):
            raise ValueError(f"归档名与包版本不一致 {path.name}")
        with zipfile.ZipFile(path) as archive:
            if not modrinth and (archive.namelist().count("icon.png") != 1 or
                                 archive.read("icon.png") != (root / ICON).read_bytes()):
                raise ValueError("Missing, duplicate or incorrect Prism icon.png")
            meta = "modrinth.index.json" if modrinth else "manifest.json"
            if archive.namelist().count(meta) != 1:
                raise ValueError(f"缺少或重复的清单 {meta}")
            data = json.loads(archive.read(meta))
            if data.get("versionId" if modrinth else "version") != expected:
                raise ValueError(f"归档清单版本与 {expected} 不一致")
            directory = "overrides" if modrinth else data.get("overrides", "overrides")
            title = f"{directory}/{TITLE.as_posix()}"
            if archive.namelist().count(title) != 1 or title_version(archive.read(title).decode("utf-8-sig")) != expected:
                raise ValueError("归档内菜单版本缺失、重复或不一致")
    with path.open("rb") as f:
        print(f"OK  {path.name}  SHA-256 {hashlib.file_digest(f, 'sha256').hexdigest()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--set", dest="requested", metavar="VERSION")
    group.add_argument("--bump", choices=("patch", "minor", "major"))
    group.add_argument("--verify", action="append", type=Path, help="check client, full server or installer archive")
    group.add_argument("--add-icon", type=Path, help="add icon.png to a staged CurseForge ZIP")
    parser.add_argument("--write", action="store_true", help="apply the preview, or repair menu from pack.toml")
    args = parser.parse_args()
    if args.verify and args.write:
        parser.error("--verify is read-only")
    try:
        if args.add_icon:
            if args.write:
                parser.error("--add-icon cannot change the pack version")
            add_icon(args.add_icon, ROOT)
            return 0
        expected = sync(ROOT, args.requested, args.bump, args.write)
        for path in args.verify or ():
            verify(path, ROOT, expected)
        if not args.write and (args.requested is not None or args.bump):
            print("仅预览。确认版本后加 --write 写入")
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print(f"ERROR  {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
