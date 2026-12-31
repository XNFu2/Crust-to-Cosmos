# Crust to Cosmos 版本更新与回滚

## 给玩家和服主

| 文件 | 用途 |
|---|---|
| `Crust-to-Cosmos-<版本>.zip` | 普通客户端。首次安装按清单下载模组，也用于 Prism 后续整包更新 |
| `Crust-to-Cosmos-<版本>-Prism-Full.zip` | Prism 新建实例专用。随包提供完整模组及索引，后续选普通 ZIP 更新 |
| `Crust-to-Cosmos-<版本>-Client-Full.zip` | 旧式 CurseForge 全模组包。按需为其他启动器或服务端安装器的 `--client-zip` 制作 |
| `CTC-Prism-Migrate-Windows-x64.exe` 或 `CTC-Prism-Migrate-Linux-x64` | 旧 Beta.1、Beta.2 Client-Full 实例切换至普通包更新方式，各运行一次即可 |
| `CTC-Server-Installer-Windows-x64.exe` 或 `CTC-Server-Installer-Linux-x64` | 标准版永久安装器（已上线 `1.3.3`）。零内置模组，全部模组（含配套模组）均在线下载，无 Bridge 文件 |
| `CTC-Server-Installer-Bridge-Windows-x64.exe` 或 `CTC-Server-Installer-Bridge-Linux-x64` | Beta 专用 Bridge 版安装器（`1.3.3-bridge`）。程序内嵌 `mc_dev_bridge_data-0.3.1.jar` 与 `mcdb_recipes.js`，其余模组从同一个无 JAR 的 `server-beta` 源在线下载；独立分发，不走 `installer-stable` 自动覆盖 |
| `Crust-to-Cosmos-<版本>-Server-Installer.zip` | 服务端轻量安装包，首次安装可下载 NeoForge 和第三方模组，已有服务端可增量更新 |
| `Crust-to-Cosmos-<版本>-Server.zip` | 同一服务端的完整游戏文件，解压后直接得到 `mods/`、`config/`、`kubejs/` |
| `CTC-Server-Installer-<安装器版本>-Windows-Linux.zip` | 标准无 Bridge 双平台安装器合集包（通过 GitHub Releases 分发，Linux 项保留 `0755`） |
| `SHA256SUMS.txt` | 核对同一目录的交付文件。独立程序与更新文件另有一份清单 |

Prism 首次安装可选普通包或 Prism-Full。后续用「编辑 → CurseForge → 从文件更新」选新版普通包。旧 Client-Full 用户升级前先完整备份，关闭游戏及 Prism，按[一次性迁移说明](PRISM_CLIENTS.md)转换记录。各客户端都需要匹配的游戏、加载器和 Java 环境。专属中文资源包由作者单独提供。

## 服务端安装和更新

所有入口使用同一份服务端内容。核对来源、版本和 SHA-256。服主在 PATH 中提供 64 位 `java`，建议使用 Java 21。修正版轻量脚本也允许 64 位 Java 25 等更高版本。能通过安装检查不保证所有模组都兼容。需要时安装器调用它安装 NeoForge 21.1.268，供 Minecraft 1.21.1 使用。程序不会安装 Java、修改系统环境、同意 EULA 或启动服务端。

### 首选方式 · 长期使用同一个程序

Windows 直接运行 EXE。Linux 首次执行 `chmod +x CTC-Server-Installer-Linux-x64`，再执行 `./CTC-Server-Installer-Linux-x64`。两端都不需要安装 Python 或 Go。

WSL 下运行 Linux 版时，请把程序放在 Linux 本地目录，例如 ext4 上的主目录。实测在 `/mnt/d` 上自更新遇到 `invalid argument`，该挂载盘不支持原子交换两个文件。原程序仍为旧版。可从下方链接重新下载到 Linux 目录，启动后核对服务端路径。

首次领取或从 1.2.2 及更早版本升级时，手动下载一次 [Windows x64](https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/installer-stable/CTC-Server-Installer-Windows-x64.exe) 或 [Linux x64](https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/installer-stable/CTC-Server-Installer-Linux-x64)。英文菜单用字母或数字加回车，字母大小写均可。方括号里是直接回车的选择。首页按 `Q` 退出。

**更新安装器**。从 1.3.0 起，打开交互首页会后台检查 [installer-stable](https://github.com/XNFu2/Crust-to-Cosmos/tree/installer-stable)，2 秒内未完成就跳过。按 `U` 重新检查，最多等待 8 秒。确认版本、大小及变更后，按 `Y` 只下载本机程序，回车或 `B` 返回。下载单独限时 3 分钟。程序验证清单签名、版本、大小和 SHA-256，在旁边保留 `.previous-` 备份并重启。重启后请重新核对服务端路径。这一步不会更新整合包或修改世界。

用 `--check-installer` 可以单独检查安装器版本。无法连接 GitHub Raw 时可继续原来的操作，或为本次运行配置 `HTTPS_PROXY`。若系统无法启动新程序，会尝试恢复旧程序。断电、路径被其他程序改动或新版进程启动后崩溃时，先关闭安装器，保留不明文件，核对备份后手动恢复旧程序。作者签名和验收步骤见专项 `server/README.md`。安装器更新源仅含双平台程序、`latest.json` 和 `latest.json.sig`，与下文整合包版本源分开维护。

从旧轻量 ZIP 转到单文件安装器时，先正常停服并完整备份，保留隐藏的 `.ctc` 目录。指向原服务端根目录，确认首页显示 `Installed  0.2.0-beta.1`。按 `V` 后按列表版本号选择 Beta.2。1.2.2 会在确认前列出已识别的首启回写，包括 Linux 的欢迎章节和 ServerCore 的 `optimize-command-blocks` 从 `false` 改为 `true`。确认后会备份被替换的原文件，世界需由服主单独备份。若仍显示冲突，请保留原文件并核对差异。

**暂存旧 ZIP 文件**。从安装器 1.3.1 起，确认接管成功后停服、关闭自动重启并备份。在已托管的服务端目录首页按 `C`，核对完整路径和文件列表。仅识别 Beta.1、Beta.2 原版轻量 ZIP，要求根目录清单及 `update.py` 或 `server-overrides.zip` 的 SHA-256 匹配同一版。逐项比对其余原件，改过的文件会保留，安装记录 `.ctc/server-manifest.json` 继续使用。无法确认世界锁、存在链接或正在恢复更新时请先核查。自定义启动参数指向目录外的世界需服主确认已经停服。

在 `C` 菜单内选 `M` 暂存，逐字输入服务端文件夹末级名称，再输入本次显示的六位数字。空输入或错误答案会取消。文件和收据保存在 `.ctc/legacy-zip-cache/`。恢复时从首页选 `C` 再选 `R`，完成同样的三步确认。遇到同名文件先保留双方并检查，安装器不会覆盖。从暂存起至少 30 天后才提供永久清空 `P`，仍需三步确认。安装器不会定时清空、注册计划任务或在启动时删除缓存。

1. 在 `SETUP` 核对 `Folder`。程序会检查当前工作目录和原来的 `CTC-Server` 子目录。空目录或只放安装器的目录可以直接使用，混有其他文件时通常会建议新建子目录。按 `F` 可改选路径。使用支持同卷硬链接的本地文件系统，例如 NTFS、ext4。已有服务端更新前先停服并完整备份，包括世界和隐藏的 `.ctc`。
2. 选 `R` 检查当前来源和安装记录。默认从 GitHub 的 [server-beta 分支](https://github.com/XNFu2/Crust-to-Cosmos/tree/server-beta)读取版本，无需登录。仅发程序时新服直接回车即可预览在线版本。若安装器旁有作者提供的 `feed/`，可按 `L` 预览本地版本。新服首次运行且未另选来源时优先预览它。旧服仍以原来的更新源为准。选择本地版本只影响本次操作，实际安装可能还要下载模组和 NeoForge。
3. 要指定版本，选 `V`，对照屏幕上的完整版本号输入对应数字。最新版本排第一，列表会随发布变化。新服可选任一收录版本，已有服可选同版修复或同渠道的较新版升级。降级、换渠道和更换 NeoForge 版本受保护。选版只对本次生效。列表读取失败会返回菜单，可另选 `R` 预览默认版。
4. 要手动选来源，按 `S` 再选 `P` 输入可信的 `feed` 目录或轻量 `Server-Installer.zip` 路径，或选 `U` 输入 HTTPS 目录。`G` 返回默认来源。单版 ZIP 不显示 `V`。完整服务端 ZIP 不能用作更新源。
5. 在 `Review changes` 看目标、来源、版本、加载器、增删替换、本地改动和冲突。按 `B` 返回改选。按 `N` 或直接回车取消。核对无误再按 `Y` 确认。完成后自行运行 `run.bat` 或 `sh run.sh`。提示 `Pack files only` 时先检查加载器和自定义启动脚本。
6. 首次下载中断后，在原专用目录重开会识别安装锁和下载缓存。确认 `Folder`，需要时按 `F` 改选，重新选定当时的版本。缓存经校验才会复用。若中断发生在提交文件期间，先按恢复提示处理，再重开选版。`.ctc/backup-*` 只保存受管文件的替换和删除前副本以及旧清单，不能替代世界备份。
7. 1.2.1 起，首次安装先提交文件、补装标记和清单，再安装 NeoForge。若提示 `NeoForge setup is incomplete`，不要删目录或启动服务。按报错修正 Java 或网络，回到原目录，首页选 `N`，核对版本后在确认页按 `Y`。程序从本机核验受管文件，只补装原版 NeoForge。确认页上的 `N` 仍表示取消。若有意外文件或启动参数不匹配，保留现场并人工检查。

Windows 双击在独立的经典控制台中运行时，会尝试临时调整标题栏、边框、字体和短菜单的滚动条。已有终端和 Linux 沿用宿主的窗口样式与字体。需要纯文本时用 `--no-color` 或设置 `NO_COLOR`，输出重定向到文件时也不含终端颜色控制符。

如果清单读取失败，检查本机能否访问 [GitHub Raw 清单](https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/server-beta/server-manifest.json)。1.1.1 起，Windows 版在未显式设置 `HTTPS_PROXY` 或 `NO_PROXY` 时可沿用系统静态代理和例外列表。安装器不执行 PAC，也不修改系统或 Java 的网络设置。仍不可用时选 `S → P` 指定本地来源。第三方模组和 NeoForge 需要各自的下载地址可达。

指定 `--target` 时默认只预览。以下使用 Windows 示例，Linux 只需换程序名和路径。

```powershell
.\CTC-Server-Installer-Windows-x64.exe --target "D:\CTC-Server"
.\CTC-Server-Installer-Windows-x64.exe --target "D:\CTC-Server" --pack-version 0.2.0-beta.1
.\CTC-Server-Installer-Windows-x64.exe --target "D:\CTC-Server" --source ".\feed" --interactive
.\CTC-Server-Installer-Windows-x64.exe --target "D:\CTC-Server" --recover
```

- `--pack-version` 从清单选择目标版本，`--expect-version` 只校验解析出的版本。找不到指定项、版本不一致或归档清单摘要不符都会停止。预览通过后可加 `--interactive` 确认，或在已停服并完整备份的前提下加 `--apply`。
- `--source` 指定可信的 HTTPS 目录、本地目录或轻量安装 ZIP。要记住固定目录，配合 `--save-source` 确认后写入目标的 `.ctc/source.txt`。指定 ZIP 只对当次有效。切换已保存的地址时人工核对后编辑这一行。
- `--client-zip <Client-Full.zip>` 可按服务端清单复用完整客户端中的同名同大小、SHA-256 匹配的第三方模组。其他文件跳过，缺失项继续按正常来源补齐。`--files-only` 只同步整合包文件，留给自行管理 NeoForge 的服主。
- `--target <原服务端目录> --retry-neoforge` 预览待补装的 NeoForge，加 `--apply` 才写入。仅适用于存在匹配安装记录和补装标记的目录。第一次下载尚未完成时仍用原入口和版本续装。主动选择 `--files-only` 不会留下补装标记。
- 中断后先停服并确认没有安装进程。`--recover` 只检查恢复状态，`--recover --apply` 校验并回退未提交的受管文件操作，恢复后再正常运行。不要手动删除来源不明的锁。无法识别的旧服、加载器变更或切换正式版需要人工核对。

### 备用方式 · 轻量脚本或完整 ZIP

准备 Python 3.11+，将轻量安装包解压到空目录，双击 `install.bat` 或执行 `sh install.sh`。核对目录及版本并确认。修正版脚本先校验并保存整合包文件，再装 NeoForge。成功后用 `run.bat` 或 `sh run.sh` 开服。已有对应版本的空白 NeoForge 服务端时，也可直接将完整 ZIP 的三个目录解压到其根目录。

旧 Beta.2 轻量 ZIP 的脚本仍限制 Java 21。遇到下载完成后 NeoForge 安装失败，先保留原目录、`.ctc/downloads/` 和其他文件。备份旧 `update.py` 后，只换同名修复脚本，再运行 `sh install.sh` 或 `install.bat`。之前另选过目标时仍指定原 `--target` 并带 `--interactive`。若旧版尚未提交文件，按摘要复用缓存并补齐缺项。修复版有补装记录时默认从本机继续。不会从线上自动替换已发出的脚本。

### 使用旧版兼容脚本从 Beta.1 更新

先停服，完整备份旧服及世界，保留 `.ctc/server-manifest.json`。把新版轻量安装包解压到单独目录，在该目录打开终端并将下方示例路径换成旧服根目录。删除 `--interactive` 参数可只预览。

```powershell
.\install.bat --target "D:\CTC-Server" --interactive
```

```sh
sh install.sh --target "/srv/ctc" --interactive
```

确认目标版本和差异后输入 `y`。未变化的模组直接复用。1.2.2 同批的 `legacy/update.py` 也支持上述两处已核验的首启回写。已发出的旧 ZIP 内脚本保持原状。其他内容冲突仍需备份后逐项核对。脚本的自动备份只覆盖被替换或删除的文件和原清单。回滚需停服并恢复同一时间点的完整备份。

### 兼容脚本的更新来源

群包默认读取随附清单。Beta.1 原脚本可用 `--source` 指向新版轻量包的解压目录，直接双击旧脚本仍会读旧清单。升级后请用新版脚本。Beta.2 起也可把 `--source` 指向新版轻量 ZIP。需要在每次运行时自动检查固定来源，可在脚本旁的 `source.txt` 写入受信任的绝对路径或 HTTPS 更新目录。仅推送源码不会改变更新源。详见轻量包里的 `README.md`。

### QQ 群 Beta 和正式版

整合包使用三段数字。自 `0.3.0-beta` 起，内测版写作 `X.Y.Z-beta`，正式版写作 `X.Y.Z`。同一版号只对应一套已交付内容。Beta 期间用 `tools/pack_version.py --bump patch` 预览补丁版，例如 `0.3.1-beta`。`--bump minor` 和 `--bump major` 同样保留渠道。决定转正式时显式设为相应的 `X.Y.Z`。版本串总长不超过 20，数字各段最多 9 位，不带前导零。

旧 `-beta.N` 仍按 Beta 读取，保留归档原名和摘要。`0.2.0-beta.2` 可以升级到 `0.3.0-beta`。同一数字版本按 `-beta`、`-beta.0`、`-beta.1`、正式版递增。Beta 与正式版分开建源。**先交付兼容的安装器，再切换默认更新源**。安装器 1.3.1 不识别无序号的 Beta，[1.3.2](https://github.com/XNFu2/Crust-to-Cosmos/commit/8110ca57ba41cd09e797ec1aa45b5361855fc94c) 曾先上线无序号 Beta 支持，[1.3.3](https://github.com/XNFu2/Crust-to-Cosmos/commit/96305f4c8411f4ad07575b278f64ee8631ae6b5a) 已签名上线并支持无内置 JAR 的 2 文件更新源；随后 [server-beta](https://github.com/XNFu2/Crust-to-Cosmos/commit/5eecddc17fce284204855195efccd2844550aeff) 已移除线上 `ctc-companion.jar` 及 `0.3.0-beta` 中的 Bridge 文件，全部 332 个模组（含配套 `0.6.6`）改为在线下载。使用旧版标准安装器的服主请先按 `U`，核对后按 `Y`，重启到 1.3.3 再选 `R` 或 `V`。旧轻量包用户改用新版程序。程序自更新、整合包更新和源码推送各自核准。

需要受控 Bridge Data 的 QQ 群 Beta 服务端，请改用独立分发的 `CTC-Server-Installer-Bridge-Windows-x64.exe` 或 `CTC-Server-Installer-Bridge-Linux-x64`（`1.3.3-bridge`）。它读取同一个零 JAR `server-beta` 源，仅在 Beta 目标上释放内嵌的 `mods/mc_dev_bridge_data-0.3.1.jar` 和 `kubejs/server_scripts/mcdb_recipes.js`，不会从 `installer-stable` 自动覆盖。使用在线认证，只给受信任的管理者 OP 权限。数据变更入口要求已认证、在 OP 名单内且权限等级至少为 2。此权限可影响持久化数据。完整开发桥不随包分发，客户端也不含接收端和适配脚本。

作者和群友实际游玩、根据反馈修改且决定正式上架 CurseForge 后，再制作正式版。正式版服务端包排除上述两项。旧 Beta 服切换时按上文在新目录部署，确认两个文件均不存在。已写入世界的数据仍需在副本中单独核对。制作本地候选、交付 QQ 群与公开发布分别确认。

## 发布前手动校验

在 Prism 主实例根目录运行，需 Python 3.11+、PowerShell 7、Packwiz，以及相应检查所需的 Java、Node 和本地模组。下文示例版本为 `0.3.0-beta`。任一步返回非零时，查明该步原因再继续。新建目标目录须由命令创建，避免覆盖旧包。

### 1. 同步原稿和主实例

- 任务书维护在 `tools/quests/`。先用 `python -B tools/quests/campaign.py` 查差异，确认游戏内手改已回写，再用 `--write` 更新生成文件并复查。工业配方检查见[根目录说明](../README.md#修改流程与回归)。
- 用 `python -B tools/prepare_sources.py` 核对掉落表。缺少时按根目录说明生成。用 `python -B tools/prepare_sources.py --mods --write` 生成 `outputs/source-v4/MODS.md`，与根目录 `MODS.md` 比较，核准后更新。模组变化时同步检查专项目录的 `server/mods.json`。
- `minecraft/` 是主实例真实内容。配置白名单和版本在 `pack/` 中维护。游戏内容镜像统一由 Packwiz 同步。版本号由整合包工具同步到主菜单，配套模组 JAR 另行管理。

### 2. 设置路径和版本

本机私有的 `.ctc-local.json` 用 `project` 指向独立的专项目录，`bridgeKit` 指向已构建的 0.3.1 data-kit ZIP。专项目录下的 `server/` 保存服务端构建代码和分类表。此私有文件不得随包导出。使用独立源码副本时，如没有本机配置，默认在根目录找 `server/`，也可为双端构建与复核命令传入 `--server <目录>`，Beta 另传 `--bridge-kit <ZIP>`。正式版不要传套件。

```powershell
$v = '0.3.0-beta'
$project = (Get-Content -LiteralPath .ctc-local.json -Raw -Encoding UTF8 | ConvertFrom-Json).project
$pair = Join-Path $project "dist/packs/$v/bundle"
$full = Join-Path $project "dist/packs/$v/full"
python -B tools/pack_version.py
python -B tools/pack_version.py --set $v
```

在实例根目录用 `.\pack\sync-and-export.ps1 -DryRun -Version $v` 同时预览版本与镜像变化，检查将删除和覆盖的路径。确认后去掉 `-DryRun` 同步。单独 Packwiz 导出只用于客户端。

### 3. 本地构建与复查

专项 `dist/README.md` 列出当前成品。构建时将上例的 `$v` 换成待制作版本，`$pair` 和 `$full` 须为尚不存在的目录。复查已有成品只运行下面两条检查命令。独立工具按 `dist/tools/<工具名>/<工具版本>/` 保存。旧批次在 `dist/archive/` 下沿用相同分类，遇到同版本候选在归档目录名后加配套版本或批次，保留原始文件名和校验表。

```powershell
python -B tools/release_bundle.py
python -B tools/release_bundle.py --native --write "$pair"
python -B tools/release_check.py "$pair"
python -B tools/release_full_client.py "$pair/Crust-to-Cosmos-$v.zip" --write "$full"
python -B tools/check_prism_clients.py "$pair/Crust-to-Cosmos-$v.zip" "$full/Crust-to-Cosmos-$v-Prism-Full.zip"
```

上一步失败时先停止并核查。默认生成 Prism-Full。额外需要旧 Client-Full 时，在生成命令加 `--format both`，使用新输出目录。只需旧格式时用 `--format curseforge`。两种 Full 都只用于受控群测。制作、回滚及验证见 [Prism 分发说明](PRISM_CLIENTS.md)。

双端构建从主实例复制白名单输入到临时目录，在那里生成任务书、导出客户端并制作服务端。完整服务端和轻量安装包来自同一组内存中的文件。独立复核会比对主实例、客户端和服务端的实际文件，检查模组分类、版本、摘要、更新清单、下载标识、内嵌文件、任务书、ServerCore YAML 和菜单资源。服务端 `config/fml.toml` 使用 FML 自带的早期窗口。全模组客户端另从已校验的普通客户端和主实例 JAR 生成。工具不启动游戏、不上传或发布。

`--native` 需要 Go 1.25+，输出额外的 `server-installer/`。省略此参数仍可按旧方式生成三份 ZIP。作者也可以直接使用已复核的轻量 ZIP 执行 `python -B "$project/server/build_installer.py" --installer "$pair/Crust-to-Cosmos-$v-Server-Installer.zip" --write <新目录>`。两个可执行文件的版本独立于整合包版本。通常仅在安装程序自身变化时才需要服主重新领取。

**普通 GitHub 仓库更新**。默认地址为 `https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/server-beta`。[首次提交](https://github.com/XNFu2/Crust-to-Cosmos/commit/735b9679b5532145e3ea4c9ce4faf630d27e5cec)提供 Beta.2。[选版提交](https://github.com/XNFu2/Crust-to-Cosmos/commit/095373ec51d475f03fd576d9e42bdd6817862560)增加 Beta.1、Beta.2 归档和 `server-versions.json`。根目录的 `server-manifest.json`、`server-overrides.zip`、`ctc-companion.jar` 继续供 `R` 和旧程序读取。

用各版已核对过的轻量 ZIP 生成一个全新的本地目录。Beta.1 的历史文件名虽为 `Server.zip`，内容为轻量包。以下示例保留 Beta.1 和 Beta.2，`$channel` 指向新的输出目录。

```powershell
$channel = "$project/outputs/server-beta-$v"
$beta1 = "$project/history/dist/0.2.0-beta.1/Crust-to-Cosmos-0.2.0-beta.1-Server.zip"
$beta2 = "$project/dist/archive/packs/0.2.0-beta.2/bundle/Crust-to-Cosmos-0.2.0-beta.2-Server-Installer.zip"
python -B "$project/server/build_version_feed.py" --installer "$beta1" --installer "$beta2" --installer "$pair/Crust-to-Cosmos-$v-Server-Installer.zip" --write "$channel"
```

以后每次构建都要为保留的每个版本各传一次 `--installer`，同一渠道按数字排序。最高版本的三份文件同时位于根目录，归档在 `versions/<完整版本号>/`。先核对授权、目标分支和现有归档摘要。保留历史版本的原字节，有内容变化时另升版本。用一个提交同步新增归档、清单和默认版三文件，分支根目录不套 `feed/`。匿名回读核对摘要，分别测试 `R` 和 `V`。群内按系统发单个程序即可。安装器程序自身改版时另发新程序。更新源公开可读，独立于 `main` 和 GitHub Releases。第三方模组仍按清单获取。

#### GitHub Release 发布（CurseForge 服务端下载入口）

由于 CurseForge 审核禁止在服务端压缩包中包含 `.exe` / `.bat` 可执行文件，公开服务端安装器统一通过 GitHub Releases（`https://github.com/XNFu2/Crust-to-Cosmos/releases/latest`）分发。

- **标签与目标**：使用 `server-installer-v<安装器版本>`，指向 `installer-stable` 分支并标记 `--latest`（不使用 `--prerelease`，确保 `/releases/latest` 始终指向最新标准版）。
- **附件范围（仅限标准无 Bridge 版）**：`CTC-Server-Installer-Windows-x64.exe`、`CTC-Server-Installer-Linux-x64`、`CTC-Server-Installer-<版本>-Windows-Linux.zip`（Linux 项保留 `0755` 权限）与 `SHA256SUMS.txt`。**严禁**将 Bridge 版程序放入公开 Release。
- **发布与核验**：

```powershell
gh release create "server-installer-v<安装器版本>" -R XNFu2/Crust-to-Cosmos `
  --target installer-stable `
  --title "Server Installer <安装器版本> (Windows & Linux x64)" `
  --notes-file "<notes.md>" `
  --latest `
  "<staging>\CTC-Server-Installer-Windows-x64.exe" `
  "<staging>\CTC-Server-Installer-Linux-x64" `
  "<staging>\CTC-Server-Installer-<安装器版本>-Windows-Linux.zip" `
  "<staging>\SHA256SUMS.txt"

gh release view "server-installer-v<安装器版本>" -R XNFu2/Crust-to-Cosmos `
  --json url,tagName,isLatest,isDraft,isPrerelease,assets
```

发布完成后，在 CurseForge 整合包主页描述第一行与当前版本更新公告第一行均保留指向 `releases/latest`（或对应 `releases/tag/server-installer-v<版本>`）的服务端下载链接。

### 4. 隔离核对安装和升级

获准测试后先做离线核对。使用临时目录，不读取真实服务端或玩家存档。工具说明和可选更新源制作见服务端构建工具目录的 `README.md`。

```powershell
python -B tools/test_release_check.py
python -B -m unittest discover -s "$project/server" -b
go -C "$project/server/installer" test ./...
```

测试 `0.2.0-beta.1` 和 `0.2.0-beta.2` 分别直升 `0.3.0-beta`。以每版原件还原各自的安装记录和受管目录，勿用新版替代缺失的旧 JAR。另用空目录验证新装。离线文件测试可以用同版 Client-Full 提供第三方模组，由安装清单校验。单文件程序使用 `--target <隔离目录> --source <本地版本源或归档> --expect-version <目标版本> --files-only --client-zip <目标版本Client-Full>`。显式选择历史版本时加 `--pack-version <历史版本>`。先检查预览、备份和变更范围，确认无意外操作后加 `--apply`，逐一复核替换、移除、保留、备份和再次预览的结果。此模式跳过加载器安装。实机启动需另核对实例、世界和授权。

**旧世界先在完整备份的副本上试升。** 0.3.0-beta 移除了 Survivalist Essentials 和 Flint Tools - Reworked，旧物品没有自动映射，请先在旧版清点物品栏、容器及已放置方块。Beta.1 临时世界升级后首次加载旧区块时出现 `survivalistessentials:stone_loose_rock -> using default`，旧碎石可能消失。安装器的文件备份不含世界或玩家数据。正式迁移前停服，完整备份世界、配置、模组和 `.ctc`，保留匹配版本的恢复环境。

现有 `rehearse_update.py` 假设旧第三方 JAR 均可从新包按摘要取回。`rehearse_native.py` 固定核对 Beta.1 → Beta.2 的版本与变更数。两者不能直接验证本次换包。先准备上述双版本素材和隔离步骤，避免把缺少旧 JAR 误判为安装失败。

另可在服务端工具目录用 `python -B rehearse_loader.py --installer <轻量包> --full <同版完整服务端ZIP> --temp <临时目录> --exe <对应系统的独立程序>` 验证加载器下载失败。将 `--exe <程序>` 改为 `--script` 验证修复脚本。使用本地临时目录和拒绝请求的回环代理，检查两次预期失败后受管文件、安装记录和备份未变，且没有请求整合包源或模组站。

## 客户端更新与回滚

保留原实例及其存档和个人设置。将新包导入独立实例，先在副本上检查资源包、控制设置和任务进度。需要回退时使用版本匹配的旧实例和旧存档。按玩家选择单独启用中文资源包。
