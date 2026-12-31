# CTC 服务端构建工具

## 永久安装器

[1.3.3](https://github.com/XNFu2/Crust-to-Cosmos/commit/96305f4c8411f4ad07575b278f64ee8631ae6b5a) 已签名上线，[server-beta](https://github.com/XNFu2/Crust-to-Cosmos/commit/5eecddc17fce284204855195efccd2844550aeff) 已切换为零内置 JAR 的 2 文件 `0.3.0-beta` 源（移除根目录及 `versions/0.3.0-beta/` 的 `ctc-companion.jar`，332 个模组含配套 `0.6.6` 全在线下载，无 Bridge 文件）。另行提供 `1.3.3-bridge` 独立程序（`build_installer.py --feed <DIR> --bridge-kit <ZIP> --write-bridge <DIR>`），通过 Go `-tags bridge` + `//go:embed` 直接内嵌 `mc_dev_bridge_data-0.3.1.jar` 与 `mcdb_recipes.js`，读取同一套无 JAR 更新源且屏蔽 `installer-stable` 自更新。旧版 3 文件历史归档（Beta.1、Beta.2）原字节保留。整合包从 `0.3.0-beta` 开始采用 `X.Y.Z-beta`，保留历史 `X.Y.Z-beta.N` 的读取和排序。正式版为 `X.Y.Z`，与 Beta 分开建源。WSL 下请从 ext4 等支持原子交换文件的 Linux 目录运行安装器，避免在 `/mnt/d` 自更新时遇到 `invalid argument`。

1.3.1 增加旧轻量包文件管理。停服、暂停守护进程重启并备份后，在已托管目录首页选 `C`。确认旧包版本与清单，选 `M` 暂存或在 `C` 菜单内选 `R` 恢复，再输入目录末级名称及本次六位确认码。核对当前世界锁并检查目录内其他世界，外部世界、启动参数和并发启动需服主另行确认。保留 `.ctc/legacy-zip-cache/` 及收据。满 30 天才可手动选 `P` 清空，仍需三步确认。没有自动删除任务。

1.3.0 起在首页按 `U` 只检查安装器，按 `Y` 后下载当前系统的程序并校验、备份、重启。旧程序请手动领取一次 [Windows x64](https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/installer-stable/CTC-Server-Installer-Windows-x64.exe) 或 [Linux x64](https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/installer-stable/CTC-Server-Installer-Linux-x64)。整合包的 `R`、`V` 继续使用 `server-beta`。

有实际开服记录的 Beta.1 升级到 Beta.2 请用 1.2.2 或更新的程序。保留原服务端目录和 `.ctc`，先停服、完整备份，再按 `V` 选 Beta.2。1.2.2 已覆盖 Linux 欢迎章节和 ServerCore 首启默认文件两处回写，命中精确内容后预览并备份替换，仍有冲突时先检查本地修改。升级完成后继续用同一个新程序检查更新，旧 ZIP 脚本和顶层清单仍保留原版。

服主使用 [Windows 或 Linux x64 独立程序](installer/README.md)。终端英文行输入，无需 Python 或 Go。普通更新继续使用同一个程序。服主提供本机 64 位 Java，建议 Java 21。1.2.1 起，先保存包文件和安装记录，再安装 NeoForge。若失败，回到同一目录，在首页按 `N` 只补装 NeoForge。`--files-only` 留给自行管理加载器的服主。轻量 ZIP 的 [Python 脚本](INSTALL.md) 也保留安装记录和重试入口。

在主实例目录执行 `python -B tools/release_bundle.py --native --write <新目录>` 可同时完成双端和独立安装器制作。单独重建时在本目录使用已通过主实例比对的轻量包。

```powershell
go -C installer test ./...
go -C installer vet ./...
python -B build_installer.py --installer <轻量安装包.zip> --write <新目录>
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

默认在线源是 `XNFu2/Crust-to-Cosmos` 的 [server-beta 分支](https://github.com/XNFu2/Crust-to-Cosmos/tree/server-beta)根目录，地址由 `installer/source.go` 定义。根目录三份文件供 `R` 和旧程序读取。1.2.0 起，`V` 和 `--pack-version` 使用 `server-versions.json`，按条目核对 `versions/<版本号>/server-manifest.json` 的 SHA-256 和实际版本号。选版仅本次生效。服主只需领取符合系统的独立程序。在线读取受限时可用 `--source <本地目录>` 或轻量 ZIP。

```powershell
python -B build_version_feed.py --installer <旧版轻量ZIP> --installer <新版轻量ZIP> --write <新目录>
python -B -m unittest -v test_build_version_feed
```

生成含全部版本的目录时，为每个保留版本传一次 `--installer`，父目录须已存在。支持同渠道 1 至 512 项。按数字排序，最高版本同时写入根目录。工具离线工作，失败返回非零。以后上线时核对现有版本的三个文件与原归档逐字节相同。经授权后用同一提交更新分支根目录的默认文件、索引和新增归档。匿名回读核对摘要，分别用 `R` 和 `V` 验证。工具不会上传，不需要 GitHub Releases。完整用法见主实例的 `docs/PACK_UPDATE.md`。

## 兼容的 ZIP 流程

离线重现 NeoForge 下载失败时，在本目录运行 `python -B rehearse_loader.py --installer <轻量包> --full <同版完整服务端ZIP> --temp <临时目录> --exe <本机安装器>`。换成 `--script` 可验证当前脚本。需要 PATH 中的 64 位 Java 21 或更高版本。仅在新临时目录填充真实缓存，本地代理拒绝 HTTPS 请求。两轮均应只向代理请求一次 NeoForge 主机并报 HTTP 403，全部文件摘要、时间戳及备份集合应保持一致。演练通过返回 0，不安装 NeoForge，不启服。

需要 Python 3.11+，在本目录执行。将 $instance 指向 Prism 实例根目录，其中包含 pack 和 minecraft。输出目录应已存在，目标 ZIP 必须是新文件。

```powershell
$instance = '<Prism instance root>'
$kit = '<Bridge build>/distributions/mc_dev_bridge-0.3.1-data-kit.zip'
python -B check_dependencies.py --instance "$instance"
python -B build.py --instance "$instance" --bridge-kit "$kit"
python -B build.py --instance "$instance" --bridge-kit "$kit" --write .\Server.zip --installer .\Server-Installer.zip
python -B -m unittest discover -b
```

- build.py 读取 pack/pack.toml 的 version。X.Y.Z-beta 和历史 X.Y.Z-beta.N 都需要 --bridge-kit，正式版须去掉此参数。只取已锁定 SHA-256 的接收端 JAR 和脚本。省略 --write、--installer 和 --assets 时只读预检。写入时输出 ZIP 的 SHA-256。成功返回 0，校验或文件错误返回 1，参数错误返回 2。
- mods.json 的 server、client 和 local 对照 Prism 的 minecraft/mods/.index 及本地文件名。保留原分类说明和 modrinthOnly 数据。构建器直接打入服务端 JAR，校验索引哈希和配套版本。需在内存中容纳全部服务端文件。
- 使用 pack/sync-manifest.json 的排除规则和配置白名单，跳过客户端菜单，YAML 只取 servercore/optimizations.yml。仅在 ZIP 内修正 FML 早期窗口。KubeJS 取 config/common.json、启动与服务端 JS、data 中的 JSON 和 mcfunction。新增类型需先复核。
- check_dependencies.py 只读检查基础模组、声明的 JarJar、必需依赖 ID、配套精确可选依赖和脚本直接引用的模组类。build.py 还将 Beta 接收端加入依赖检查。无法覆盖所有版本范围、动态引用、JarJar 实际选择或运行时兼容。
- 构建器不联网，不安装或启动游戏。日常从主实例运行 tools/release_bundle.py，产出带版本的完整 ZIP 和轻量安装包。源文件与安装包的用法分别在本页和 [INSTALL.md](INSTALL.md)。

## 同一份服务端的两种安装方式

- --write 生成完整 ZIP，只含 mods、config、kubejs，另备匹配的 NeoForge 服务端。
- --installer 生成轻量安装包，含启动安装的两个脚本、update.py、使用说明、任务书已审核回写表、server-manifest.json、server-overrides.zip 和 ctc-companion.jar。第三方 JAR 使用对应的索引和摘要，Beta Data 和适配脚本放在 overrides 内。群包不绑定公网源。
- 升级用新版安装脚本读取已安装的 .ctc/server-manifest.json，保护本地改动和未托管文件。只有经人工核对的任务书回写才能通过 import_quest_writebacks.py 的显式审批流程加入 quest-writebacks.json。

## 旧版脚本的可选更新源

需要托管更新文件时，给同一次构建另加 --assets NEW_DIRECTORY，生成三份清单及载荷文件和 ctc-server.zip 入口。已配置更新目录的服主只需再次运行脚本。添加 --repository OWNER/REPO 可让这个入口使用对应的 GitHub Release 来源，可选 --release-tag TAG 只锁定首次安装。未配置来源的入口需由服主指定 --source。上述参数不改变群包。构建只生成本地文件，QQ 群 Beta 不自动上传、发布或切换到 GitHub。

## 离线测试

在本目录执行下列命令。脚本使用临时目录，禁止联网下载，失败返回非零。旧版第三方 JAR 必须能在完整 ZIP 中按摘要找到。--fresh 还会通过本地导入完成一次整合包文件安装，预留约 2 GiB 空间。

```powershell
python -B rehearse_update.py --previous "<old installer ZIP>" --installer "<new installer ZIP>" --full "<full server ZIP>" --fresh
```
