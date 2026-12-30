# CTC 在 Prism 中安装和更新

## 玩家选择

**首次安装可选完整包，后续更新统一选普通包。** 适用范围为 Prism Launcher 12.0.0 的本地导入与 CurseForge「从文件更新」。游戏本体、库、NeoForge 和 Java 仍须单独满足。只使用来源可信、SHA-256 正确的文件。

| 当前状态 | 操作 |
|---|---|
| 想一次拿齐模组 | 从「添加实例 → 导入」选择 `Crust-to-Cosmos-<版本>-Prism-Full.zip`。这是 Prism 新建实例专用包。 |
| 能从 CurseForge 下载模组 | 可直接导入 `Crust-to-Cosmos-<版本>.zip` 普通包。个别模组可能需要手动下载。 |
| 普通包安装、Prism-Full 安装或已迁移 | 完整备份，优先在副本上「编辑 → CurseForge → 从文件更新」，选新版普通包。核对目标实例和版本后再继续。 |
| 旧 `-Client-Full.zip` 安装，当前为 Beta.1 或 Beta.2 | 先运行下方的一次性工具，即使已经补齐 `.index` 也一样。已经是 Beta.2 的实例转换后可等下一版。 |
| 修改、替换或禁用了随包模组，校验失败 | 保留报错和原实例，核对对应版本的文件。无法恢复时，另行导入新包再选择需要保留的玩家数据。 |

不要把 Prism-Full、旧 Client-Full 或只含部分改动的 ZIP 当作普通更新包。「模组 → 检查更新」会逐个更新模组，可能偏离整合包和服务器指定的版本，也不会同步任务、配置或脚本。本流程不依赖线上整合包项目 ID，没有设置远程更新地址。[Prism 导入说明](https://prismlauncher.org/wiki/help-pages/zip-import/) · [本地更新入口](https://github.com/PrismLauncher/PrismLauncher/blob/12.0.0/launcher/ui/pages/instance/ManagedPackPage.cpp#L452-L525)

## 旧 Full 的一次性迁移

1. 完整备份实例，包括存档。退出游戏与 Prism。在目标实例中找到 `instance.cfg` 和 `flame/` 所在的目录。
2. 只取本机系统对应的程序，放到这一层。Windows 双击 `CTC-Prism-Migrate-Windows-x64.exe`。Linux x64 用 `chmod +x CTC-Prism-Migrate-Linux-x64` 后运行 `./CTC-Prism-Migrate-Linux-x64`。无需安装 Python 或 Go。
3. 核对显示的实例路径、实际版本及 377 个模组校验结果。输入 `YES` 再回车才会修改。版本取自清单，目录名可与版本不同。若失败，先保留现场。
4. 工具完成后整合包版本不变。Beta.1 升 Beta.2 时，重新打开 Prism，在该实例中选择「编辑 → CurseForge → 从文件更新」，选择 `Crust-to-Cosmos-0.2.0-beta.2.zip`。确认所选文件和内嵌模组来源。以后有新版本继续选新的普通包。

**Beta.1 升 Beta.2 的提示**　Prism 会提示更新可能改变实例文件。此次普通包的「且慢！」清单中只有 `mods/crust_to_cosmos-0.5.1.jar`。如果清单不同或不确定来源，先取消并检查所选 ZIP。更新完成后实例名可能仍带旧版本，实际版本可在 `flame/manifest.json` 的 `version` 中查看。旧实例缺少 `.index` 也能复用这批模组，无需手动补删索引。

命令行也可在实例之外运行。以下每条命令独立使用，`$instance` 指向目标实例根目录。

```powershell
# 只读预览
.\CTC-Prism-Migrate-Windows-x64.exe -instance "$instance"
# 确认目标正确、已关闭游戏与 Prism 后，直接转换
.\CTC-Prism-Migrate-Windows-x64.exe -instance "$instance" -apply
# 如要撤销，仅在尚未升级时使用
.\CTC-Prism-Migrate-Windows-x64.exe -instance "$instance" -rollback
```

工具离线检查受管状态、旧版本清单、完整覆盖记录和 377 个指定第三方 JAR 的 SHA-256。缺失、改名、哈希不符、存在同名禁用副本、管理记录有未知增删，或同一实例同时包含 `minecraft` 和 `.minecraft` 时会停止。额外个人模组不在这 377 项的校验范围内，不保证其兼容性。

实例根目录下的 `ctc-prism-backup.json` 仅备份 `flame/manifest.json` 和 `flame/overrides.txt` 的原始字节。转换只改这两份记录，不移动 JAR、不补删索引、不写入游戏目录。两份文件依次替换。中断时保留备份，关闭 Prism 后重新运行或回滚。若 Prism 已更新或改写记录，恢复整个实例应使用事先保留的完整副本。

## 为什么能复用模组

| 记录 | Prism 的处理方式 |
|---|---|
| `flame/manifest.json` | 更新时对照 CurseForge 文件 ID 并跳过相同引用。跳过时不会为玩家查验本地文件是否完好。 |
| `flame/overrides.txt` | 清理旧包登记的覆盖路径，再写入新包内容。旧 Full 把第三方 JAR 也登记在这里。只补清单会使这些 JAR 被跳过下载后又遭清理。 |
| `minecraft/mods/.index/*.pw.toml` | 单模组信息。补充或删除它们不会同步前两份整合包记录。 |

新 Prism-Full 使用原生实例 ZIP。根目录含 `instance.cfg`、`mmc-pack.json` 和专用图标，游戏内容只放在 `minecraft/` 内。实例声明为本地 CurseForge 受管包，`flame/manifest.json` 按字节保留普通包清单。覆盖记录仅列普通包的随包文件，包括自研 JAR。第三方 JAR 和经过字段筛选的索引一同交付。制作工具不复制个人实例设置、存档、账号或玩家目录。

旧 Full 转换时写入**当前版本**的普通包记录。Beta.1 保留 331 条覆盖路径，Beta.2 保留 352 条。未来变更或删除引用可能需要访问 CurseForge 查询旧文件及下载新文件。即使此次没有模组换版，也不能保证启动器全程离线。

可对照 Prism 12 的[实例包识别与导入](https://github.com/PrismLauncher/PrismLauncher/blob/12.0.0/launcher/InstanceImportTask.cpp#L129-L184)、[旧清单比较及清理](https://github.com/PrismLauncher/PrismLauncher/blob/12.0.0/launcher/modplatform/flame/FlameInstanceCreationTask.cpp#L167-L220)和[新覆盖清单的写入](https://github.com/PrismLauncher/PrismLauncher/blob/12.0.0/launcher/modplatform/flame/FlameInstanceCreationTask.cpp#L359-L383)。

## 作者制作与验证

每个新版本从当前主实例经 Packwiz 生成一份完整普通包，用它派生 Prism-Full。不要把已经操作过的 Play 实例打包。沿用[双端制作](PACK_UPDATE.md)的 `$pair`、`$v`、`$full` 和 `$project`。只在新输出目录生成，所有 ZIP 均需同目录校验表。

```powershell
$normalZip = Join-Path $pair "Crust-to-Cosmos-$v.zip"
$fullZip = Join-Path $full "Crust-to-Cosmos-$v-Prism-Full.zip"
python -X utf8 -B tools/release_full_client.py $normalZip
if ($LASTEXITCODE -ne 0) { throw '预览失败' }
python -X utf8 -B tools/release_full_client.py $normalZip --write $full
if ($LASTEXITCODE -ne 0) { throw 'Full 生成失败' }
python -X utf8 -B tools/check_prism_clients.py $normalZip $fullZip
if ($LASTEXITCODE -ne 0) { throw '客户端核对失败' }
```

- 默认 `--format prism`。需要给其他启动器或服务端安装器的 `--client-zip` 提供旧式 `-Client-Full.zip` 时，使用 `--format curseforge` 或 `--format both`。旧格式的 `files` 仍为空。两个 Full 都按群测范围管理，公开分发前另核对许可。
- 保留每个版本的 `pack/mods/*.pw.toml`。核对工具可选 `--index 映射目录`、`--previous 旧普通.zip 旧Full.zip` 和 `--previous-index 旧映射目录`。加 `--instance 实例根目录` 严格比对目标版本的两份 Prism 记录。退出码 0 为通过，1 为包或输入错误，2 为参数错误，3 为实例记录或安装内容不匹配。
- 验收新导入或刚升级的副本时，在启动游戏前运行下面的命令。`$instance` 指向该副本根目录。工具只读核对所有随包游戏文件的 SHA-256，遇到同名禁用 JAR 会报错。它不检查玩家额外文件或已安装的索引。只有末节所述的单条误记可在内容完全匹配且没有同名冲突后带警告通过。导出 ZIP 的检查始终严格。

```powershell
python -X utf8 -B tools/check_prism_clients.py $normalZip $fullZip --instance $instance --verify-installed
if ($LASTEXITCODE -ne 0) { throw '安装核对失败' }
```

- `python -X utf8 -B tools/test_prism_full.py -v` 运行合成测试。新包生成和独立核对均检查原始普通包、游戏环境、索引与 JAR 对应关系，并限制导出路径。

### 维护旧 Full 迁移工具

只供构建者使用。需要 Go 1.25+、Python 3.11+，同一份 Packwiz 映射可覆盖这两个版本。程序锁定四份原版 ZIP 的 SHA-256，编译时临时嵌入两份清单、路径及每个第三方 JAR 的 SHA-256。源目录 `data.json` 是空占位，直接从那里编译的程序没有可用版本。后续采用 Prism-Full 的版本不需要再加入历史转换程序。

```powershell
# $normal1、$legacy1、$normal2、$legacy2 分别指向两版普通 ZIP 与旧 Client-Full ZIP。
# $migration 为新目录，$bench 为开发实例外已存在的临时测试父目录。
python -X utf8 -B tools/build_prism_migration.py --pair $normal1 $legacy1 --pair $normal2 $legacy2 --write $migration
if ($LASTEXITCODE -ne 0) { throw '转换工具构建失败' }
$program = Join-Path $migration 'CTC-Prism-Migrate-Windows-x64.exe'
python -X utf8 -B tools/rehearse_prism_migration.py $program $normal1 $legacy1 $normal2 $legacy2 --scratch $bench
if ($LASTEXITCODE -ne 0) { throw '演练失败' }
```

去掉构建命令的 `--write $migration` 只核对输入。Linux 使用对应程序和路径。演练会运行指定的本地程序，只使用从原始归档生成的临时实例，不接收玩家实例。

## Beta.1 到 Beta.2 的验证结果

两个原版均为 Minecraft 1.21.1、NeoForge 21.1.268。378 个 JAR 逐个 SHA-256 相同。游戏文件从 708 项增至 729 项，新增 21 项、修改 4 项、移除 0 项。这里的计数不含启动器管理文件和索引。

| 起点 → Beta.2 普通包 | 可跳过的引用 | 待解析的引用 | 新包自带 JAR |
|---|---:|---:|---:|
| 普通包 | 377 | 0 | 1 |
| 未转换的旧 Full | 0 | 377 | 1 |
| 已转换的旧 Full | 377 | 0 | 1 |

表格按两版清单计算。第三行另有 Windows 上的 Prism Launcher 12.0.0 实测。

- **新包首装**　从「导入」新建 Beta.2 Prism-Full，未使用模板。Prism 显示 378 个模组全部启用，CurseForge 页可从文件更新。729 项游戏文件与 377 份索引均同分发包，352 项覆盖记录正确。
- **旧版升级**　全新导入旧 Beta.1 Full 后 708 项匹配。在独立副本迁移并导入后，用 Beta.2 普通 ZIP 从文件更新。升级前后索引均为 0。日志显示从下载列表移除的 377 个文件 ID 与目标清单完全一致。这 377 个 JAR 的文件标识、修改时间、大小及 SHA-256 都没变。自研 JAR 由普通包重新写入，内容相同。最终 729 项全部匹配，迁移备份仍在。
- **迁移程序**　Windows x64 与 WSL Ubuntu Linux x64 在隔离副本均完成取消、转换、重复转换、回滚、再次转换及跨版回滚拒绝。新装和实际升级后的两个 Beta.2 实例均通过 Windows 只读预览，无需再次转换。
- **验证范围**　两版第三方模组没有换版。未验证实际增删或换版时的下载量，也未对启动器抓包、启动游戏或进服。

### Prism 12 的一条覆盖路径误记

旧 Beta.1 Full 首装和普通 Beta.2 更新都将 `kubejs/data/blueprint/tags/trim_material/generates_overrides.json` 记成了 `json`。这是 Prism [截取路径](https://github.com/PrismLauncher/PrismLauncher/blob/12.0.0/launcher/modplatform/helpers/OverrideUtils.cpp#L20-L27)时按 `overrides` 拆分文件名所致。实际文件位置及内容正确。旧 Full 迁移时会写回完整路径，后续普通包更新可能再生成这条误记。

Prism 会在下一次更新时[按旧记录安排清理](https://github.com/PrismLauncher/PrismLauncher/blob/12.0.0/launcher/InstanceTask.cpp#L102-L124)。如果游戏根目录另有名为 `json` 的文件，请先备份到实例外并核实。今后若移除此标签，制作者需检查旧路径是否残留。常规 `--instance` 严格比对会报告该差异并返回 3。加 `--verify-installed` 后才会核实实际文件及同名冲突，整个检查不会改写实例。
