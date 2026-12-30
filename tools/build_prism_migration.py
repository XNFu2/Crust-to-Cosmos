"""Build the offline CTC legacy Full conversion utility. Preview by default.

python -X utf8 -B tools/build_prism_migration.py --pair NORMAL1 FULL1 --pair NORMAL2 FULL2
    [--index pack/mods] [--write NEW_DIR]

Requires both original pairs, adjacent SHA256SUMS.txt and matching Packwiz
metadata. Go 1.25+ is only needed for --write. No downloads or instance writes.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from check_prism_clients import checked_pair
from release_check import _require

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools/prism_migrate"
# Never trust a local recalculation alone to authorize adopting existing JARs.
RELEASES = {
    "0.2.0-beta.1": ("42dd2e9d2d65054ff363a41b14ba4ec8f45e9600606777ede58f9b3dc5a5d04d",
                     "d8c4b5f54f19762eff279ecd59e51248c16a86c9e812928993a63096ece6a07f"),
    "0.2.0-beta.2": ("477106d407fd85229ce5bd218fc28751fe3baefcb7084c1ed540ae9ec545c95f",
                     "e37dee51e23878ca6043ecb915465aa8f068fa6b6764f12598ecc5af4d42cea2"),
}
GUIDE = """CTC Prism 旧 Full 一次性转换工具 1.0.0

适用范围为 Prism 从 0.2.0-beta.1 或 0.2.0-beta.2 的 Client-Full.zip 导入的实例。
已经用普通包、Prism-Full 安装，或已经转换完成的实例不需要重复操作。

1. 先完整备份实例。关闭游戏和 Prism。只选对应系统的一个程序，放在与 instance.cfg 同一层。
2. Windows 双击运行。Linux x64 先 chmod +x CTC-Prism-Migrate-Linux-x64 再运行 ./CTC-Prism-Migrate-Linux-x64。
3. 检查显示的目标、版本与 377 个模组校验结果，输入 YES 并按回车才会写入。
   检查失败请停止，不要删除 .index，不要跳过检查。保留原实例及提示信息。
4. 转换不改变整合包版本。重新打开 Prism，编辑该实例，选择 CurseForge → 从文件更新，
   选目标版本的普通 Crust-to-Cosmos-版本.zip。Beta.2 用户可等待下一个普通包。
   不要用两个 Full 包做这一步。模组有变化的版本仍可能需要下载。

命令行运行时可把程序放在实例外。以下 PATH 是实例根目录，带空格需加引号。
  -instance PATH             只读检查
  -instance PATH -apply      直接执行转换
  -instance PATH -rollback   直接恢复原两份记录，仅限尚未更新或改动它们时

只转换 flame/manifest.json 与 flame/overrides.txt。实例根目录的 ctc-prism-backup.json
只备份这两份记录，不含游戏、存档或模组。转换期间如发生中断，保留备份，关闭 Prism 后
重新运行或用 -rollback。升级后要退回旧版本请使用完整实例备份。
"""


def catalog(pairs, index):
    versions = {}
    for ordinary, full in pairs:
        with ZipFile(ordinary) as z:
            version = json.loads(z.read("manifest.json"))["version"]
        _require(version in RELEASES and version not in versions, f"Unsupported or duplicate version: {version}")
        pair = checked_pair(ordinary, full, index, trusted=RELEASES[version])
        _require(not pair.native and pair.manifest["version"] == version and len(pair.downloads) == 377,
                 "Expected the original Client-Full")
        versions[version] = {
            "version": version, "manifest": pair.manifest,
            "overrides": sorted(pair.content.keys() - pair.downloads),
            "jars": {n.removeprefix("mods/"): pair.content[n] for n in sorted(pair.downloads)},
        }
    _require(versions.keys() == RELEASES.keys(), "Both original release pairs are required")
    return {"versions": [versions[v] for v in sorted(versions)]}


def build(db, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".ctc-prism-") as temp:
        work = Path(temp)
        for name in ("go.mod", "main.go", "main_test.go"):
            shutil.copyfile(SOURCE / name, work / name)
        (work / "data.json").write_text(json.dumps(db, ensure_ascii=False, sort_keys=True), "utf-8")
        # Run host tests before building the two standalone executables.
        env = dict(os.environ, CGO_ENABLED="0", GOWORK="off", GOPROXY="off", GOTOOLCHAIN="local", GOFLAGS="")
        for key in ("GOOS", "GOARCH"):
            env.pop(key, None)
        subprocess.run(["go", "test", "-count=1", "./..."], cwd=work, env=env, check=True)
        stage = work / "result"
        stage.mkdir()
        for system, suffix in (("windows", "Windows-x64.exe"), ("linux", "Linux-x64")):
            target = stage / ("CTC-Prism-Migrate-" + suffix)
            subprocess.run(["go", "build", "-trimpath", "-buildvcs=false", "-ldflags=-s -w", "-o",
                            str(target), "."], cwd=work, env=dict(env, GOOS=system, GOARCH="amd64"), check=True)
        (stage / "使用说明.txt").write_text(GUIDE, "utf-8-sig", newline="\n")
        sums = "".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n" for f in sorted(stage.iterdir()))
        (stage / "SHA256SUMS.txt").write_text(sums, encoding="utf-8", newline="\n")
        stage.rename(output)
        print(output, sums, sep="\n", end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pair", type=Path, nargs=2, action="append", required=True, metavar=("ORDINARY", "LEGACY_FULL"))
    parser.add_argument("--index", type=Path, default=ROOT / "pack/mods")
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    if args.write and (args.write.exists() or args.write.is_symlink() or args.write.resolve().is_relative_to(ROOT)):
        parser.error("Use a new directory outside the development instance")
    db = catalog(args.pair, args.index)
    for v in db["versions"]:
        print(v["version"], "核验 JAR", len(v["jars"]), "保留覆盖记录", len(v["overrides"]), flush=True)
    if args.write:
        build(db, args.write.resolve())


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, TypeError, BadZipFile, subprocess.CalledProcessError) as exc:
        sys.exit(f"Prism migration build failed: {exc}")
