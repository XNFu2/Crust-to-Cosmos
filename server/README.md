# CTC 服务端构建工具

> 2027-01-02：安装器已重构为 **v2.0.1**（详见 `installer/README.md`）。采用新版 `.ctc/` v2 结构（`state.json`、`cache/`、`backups/`、`logs/`），由隔离包 `internal/migrate` 自动将旧版 v1 `.ctc/` 一次性迁移至 v2；服务端默认配置改用内置 `Configured Defaults`（`configureddefaults/server.properties`），MOTD 同步改为从 `configureddefaults/server.properties` 读取目标值（仅当现有值以 `Crust-to-Cosmos` / `Crust to Cosmos` 开头或等于原版默认 `A Minecraft Server` 时精准替换）；移除了 `quest-writebacks.json`、旧轻量 ZIP 清理菜单 `C`、硬链接事务与复杂 Win32/Linux 换位代码，保留 Ed25519 签名自更新、JVM 代理透传、NeoForge 日志归档、Client-Full/Prism-Full `--client-zip` 复用与 Standard/Bridge 双版构建。旧版 v1.3.5 源码已备份至 `history/installer-v1.3.5-before-refactor/`。

> 2027-01-01：原 Python 轻量安装脚本（`update.py`、`install.sh`、`install.bat`、`INSTALL.md` 及其专属测试/演练脚本）已归档到 `history/legacy-python-installer-20270101/`。服主侧现在只使用 Go 独立安装程序（Windows/Linux x64）与纯 `feed` 目录更新源；构建侧共享的清单校验逻辑在 `ctc_manifest.py`，不再保留 Python 运行时安装器。

## 永久安装器

[1.3.3](https://github.com/XNFu2/Crust-to-Cosmos/commit/96305f4c8411f4ad07575b278f64ee8631ae6b5a) 已签名上线，[server-beta](https://github.com/XNFu2/Crust-to-Cosmos/commit/5eecddc17fce284204855195efccd2844550aeff) 已切换为零内置 JAR 的 2 文件 `0.3.0-beta` 源（移除根目录及 `versions/0.3.0-beta/` 的 `ctc-companion.jar`，332 个模组含配套 `0.6.6` 全在线下载，无 Bridge 文件）。另行提供 `1.3.3-bridge` 独立程序（`build_installer.py --feed <DIR> --bridge-kit <ZIP> --write-bridge <DIR>`），通过 Go `-tags bridge` + `//go:embed` 直接内嵌 `mc_dev_bridge_data-0.3.1.jar` 与 `mcdb_recipes.js`，读取同一套无 JAR 更新源且屏蔽 `installer-stable` 自更新。旧版 3 文件历史归档（Beta.1、Beta.2）原字节保留。整合包从 `0.3.0-beta` 开始采用 `X.Y.Z-beta`，保留历史 `X.Y.Z-beta.N` 的读取和排序。正式版为 `X.Y.Z`，与 Beta 分开建源。WSL 下请从 ext4 等支持原子交换文件的 Linux 目录运行安装器，避免在 `/mnt/d` 自更新时遇到 `invalid argument`。

1.3.1 增加旧轻量包文件管理。停服、暂停守护进程重启并备份后，在已托管目录首页选 `C`。确认旧包版本与清单，选 `M` 暂存或在 `C` 菜单内选 `R` 恢复，再输入目录末级名称及本次六位确认码。核对当前世界锁并检查目录内其他世界，外部世界、启动参数和并发启动需服主另行确认。保留 `.ctc/legacy-zip-cache/` 及收据。满 30 天才可手动选 `P` 清空，仍需三步确认。没有自动删除任务。

1.3.0 起在首页按 `U` 只检查安装器，按 `Y` 后下载当前系统的程序并校验、备份、重启。旧程序请手动领取一次 [Windows x64](https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/installer-stable/CTC-Server-Installer-Windows-x64.exe) 或 [Linux x64](https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/installer-stable/CTC-Server-Installer-Linux-x64)。整合包的 `R`、`V` 继续使用 `server-beta`。

有实际开服记录的 Beta.1 升级到 Beta.2 请用 1.2.2 或更新的程序。保留原服务端目录和 `.ctc`，先停服、完整备份，再按 `V` 选 Beta.2。1.2.2 已覆盖 Linux 欢迎章节和 ServerCore 首启默认文件两处回写，命中精确内容后预览并备份替换，仍有冲突时先检查本地修改。升级完成后继续用同一个新程序检查更新，旧 ZIP 脚本和顶层清单仍保留原版。

服主使用 [Windows 或 Linux x64 独立程序](installer/README.md)。终端英文行输入，无需 Python 或 Go。普通更新继续使用同一个程序。服主提供本机 64 位 Java，建议 Java 21。1.2.1 起，先保存包文件和安装记录，再安装 NeoForge。若失败，回到同一目录，在首页按 `N` 只补装 NeoForge。`--files-only` 留给自行管理加载器的服主。托管服务端升级/修复时，安装器会把现有 `server.properties` 中符合 `Crust-to-Cosmos-<版本>-Server` 格式的 `motd` 精准改写为当前版本，其余字节与配置保留并备份到 `.ctc/backup-*`；自定义 MOTD 不改。

在主实例目录执行 `python -B tools/release_bundle.py --native --write <新目录>` 可同时完成客户端、完整服务端、纯 `feed` 更新源和独立安装器制作。单独重建时在本目录使用已通过主实例比对的 `feed` 目录。

```powershell
go -C installer test ./...
go -C installer vet ./...
python -B build.py --instance <主实例目录> --bridge-kit <Bridge data kit.zip> --feed <新feed目录>
python -B build_installer.py --feed <feed目录> --write <新目录>
```

构建端需要 Go 1.25+ 和 Python 3.11+。`build_installer.py` 从 `quest-writebacks.json` 嵌入本地已审批的回写记录，分别编译 Windows PE 和 Linux ELF，检查架构及五项 SHA-256。`--source` 可替换编译时默认的公开 HTTPS 目录。程序按运行时清单选定游戏版本，不把某个 Beta 版本写死。引擎改动或新增回写特例需要重新构建程序。

### 作者制作安装器更新源

发布新版本时只提升 `installer/internal/selfupdate/manifest.go` 的 `Current`，使用三段递增版本号。保留原 `PublicKey`。标准版走 `installer-stable`（默认 `-channel stable`），Bridge 版走 `installer-bridge`（`-channel bridge`）。先运行上方测试和构建命令，确认两端 `--version`。从本目录使用已存在的签名密钥和新的输出目录。下列三个变量分别指向仓库外的密钥文件、上述构建目录、尚不存在的更新源目录，均使用绝对路径。

```powershell
go -C installer run ./cmd/installerfeed -channel stable -key "$signingKey" -input "$buildDir" -write "$feedDir" -note "Summarize the change here."
go -C installer run ./cmd/installerfeed -channel stable -verify "$feedDir"
go -C installer run ./cmd/installerfeed -channel bridge -key "$signingKey" -input "$bridgeBuildDir" -write "$bridgeFeedDir" -note "Summarize the change here."
go -C installer run ./cmd/installerfeed -channel bridge -verify "$bridgeFeedDir"
```

`-note` 可重复。密钥参数只传文件路径。`-init-key` 仅用于创建全新独立渠道的首把密钥，会在预先限制访问的私有目录中独占写入新文件，并输出要固定到程序的公钥。现有渠道须复用原密钥并离线备份。若丢失，已发程序无法直接信任新密钥。

验收通过并获得发布授权后，只将新目录里的两个程序、`latest.json` 和二进制 `latest.json.sig` 原样提交至 `installer-stable`。保留原分支历史，禁用换行转换。`build_installer.py` 的 `feed/` 属于整合包。匿名下载公开四文件到干净目录，再用 `-verify` 检查签名、程序身份、架构、大小及 SHA-256。分别在 Windows 和 Linux 运行 `--check-installer`。若发布期间出现不同步，保留现有程序并等缓存更新后重试。

**同步发布 GitHub Release（CurseForge 服务端下载入口）**。因 CurseForge 禁止在服务端 ZIP 中包含 `.exe`/`.bat` 文件，公开服务端安装器统一经 GitHub Releases 分发。标签使用 `server-installer-v<安装器版本>`，指向 `installer-stable` 并标记为 `--latest`（不使用 `--prerelease`，确保 `/releases/latest` 始终可用）。附件仅含标准无 Bridge 版的 `CTC-Server-Installer-Windows-x64.exe`、`CTC-Server-Installer-Linux-x64`、`CTC-Server-Installer-<版本>-Windows-Linux.zip`（Linux 项保留 `0755`）与 `SHA256SUMS.txt`，严禁混入 Bridge 版程序。发布后用 `gh release view` 核对 `isLatest=true` 及全部附件大小。

默认在线源是 `XNFu2/Crust-to-Cosmos` 的 [server-beta 分支](https://github.com/XNFu2/Crust-to-Cosmos/tree/server-beta)根目录，地址由 `installer/source.go` 定义。根目录清单与 overrides 供 `R` 和旧程序读取。1.2.0 起，`V` 和 `--pack-version` 使用 `server-versions.json`，按条目核对 `versions/<版本号>/server-manifest.json` 的 SHA-256 和实际版本号。选版仅本次生效。服主只需领取符合系统的独立程序。在线读取受限时可用 `--source <本地 feed 目录>`。

```powershell
python -B build_version_feed.py --feed <旧版feed目录> --feed <新版feed目录> --write <新目录>
python -B -m unittest -v test_build_version_feed
```

生成含全部版本的目录时，为每个保留版本传一次 `--feed`，父目录须已存在。支持同渠道 1 至 512 项。按数字排序，最高版本同时写入根目录。工具离线工作，失败返回非零。以后上线时核对现有版本的文件与原归档逐字节相同。经授权后用同一提交更新分支根目录的默认文件、索引和新增归档。匿名回读核对摘要，分别用 `R` 和 `V` 验证。工具不会上传，不需要 GitHub Releases。完整用法见主实例的 `docs/PACK_UPDATE.md`。

## 已归档的 Python 轻量脚本

旧 Python 轻量安装/更新流程（`update.py`、`install.sh`、`install.bat`、`INSTALL.md` 以及 `rehearse_update.py`、`rehearse_loader.py`、`rehearse_native.py`、`test_update.py`、`test_install_flow.py`、`test_parallel.py`、`test_release_selection.py`）已于 2027-01-01 整体移至 `history/legacy-python-installer-20270101/server/`，仅作历史参考与旧包核查，不再随当前流程构建、测试或分发。Go 安装器仍保留对旧 Beta.1/Beta.2 轻量 ZIP 的清理能力（`C` 菜单与 `.ctc/legacy-zip-cache/`）。

## 当前构建与测试

主实例根目录：

```powershell
python -B tools/release_bundle.py
python -B tools/release_bundle.py --native --write <新目录>
```

## 服务端工具目录（`server/`）

```powershell
go -C installer test ./...
go -C installer vet ./...
python -B -m unittest discover -s . -p "test_*.py" -b
python -B build.py --instance <主实例目录> --bridge-kit <Bridge data kit.zip> --feed <新feed目录>
python -B build_installer.py --feed <feed目录> --write <新目录>
python -B build_version_feed.py --feed <旧feed目录> --feed <新feed目录> --write <新版本源目录>
```

- `build.py` 读取 `pack/pack.toml` 的版本，只输出完整服务端 ZIP（`--write`）和纯 `feed` 目录（`--feed`：`server-manifest.json`、`server-overrides.zip`，需要时加 `ctc-companion.jar`）。不再生成 Python 轻量安装包。
- `build_installer.py` 只从 `--feed DIR` 生成 Windows/Linux 独立安装器（`--feed` 内的清单与 overrides 会被校验并逐个比较 SHA-256；`--write-bridge` 生成 Bridge 版）。
- `build_version_feed.py` 用 `--feed DIR` 生成多版本更新源；历史版本可从现有归档恢复出对应 feed 后加入。
- 清单校验等共享逻辑位于 `ctc_manifest.py`。
