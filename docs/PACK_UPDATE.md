# Crust to Cosmos 版本更新与回滚

作者从开发实例根目录运行 PowerShell 命令。服主直接看[专服安装和更新](#专服安装和更新)。以下以 `0.1.1` 为示例，按实际目标版本和路径替换。各步骤依次执行，任何命令报错或退出码非零就停止，先查原因。

## 发布前手动校验

首次打包或为新版本制作验收包时，统一按下面的流程执行。两个 ZIP 来自同一份隔离快照。先在源码仓库合入上游更改，检查贡献者名单和本版说明。按下节准备依赖，并核对 `pack/pack.toml`、标题版本和配套 JAR。如需更新版本，先按下文升版，确认更改后再冻结源码。

1. 在实例根目录运行 `python -B tools/prepare_sources.py --write` 生成缺少的战利品表。运行 `python -B tools/prepare_sources.py --mods --write` 并比对 `outputs/source-v4/MODS.md` 与根目录的 `MODS.md`。核实变化后同步清单。更新依赖时一起检查 `pack/server/mods.json`，仅剔除明确的纯客户端模组和开发工具。
2. 运行 `python -B tools/release_bundle.py` 只读预检。需要 Python 3.11+、PowerShell 7 的 `pwsh` 和 Packwiz。使用独立专服工作树时工具会自动定位相邻的 `CTC-Server-Distribution`，也可传入 `--server <专服源码根目录>`。任务书以作者源为准，游戏内编辑需要先回写作者源。
3. 将整合包、配套源码和专服脚本的本次改动按公开范围提交推送，保留对应提交号。不得将开发实例、私有配置、下载缓存、第三方 JAR、日志、预览图和存档提交到公开仓库。
4. 执行下方命令。输出目录须尚不存在。工具在临时目录复制构建输入、重建任务书，调用 Packwiz 客户端导出和独立专服构建，再校对双端模组、清单、共用数据、菜单版本和动画资源。专服 `config/fml.toml` 切回 FML 内置窗口。失败时不交付半成品，不改游戏实例，不上传附件。
5. 手动在空目录试装两端。客户端在 Prism 里导入普通 ZIP。服务端解压 `-Server-local.zip`，双击 `install.bat` 或运行 `sh install.sh`，确认摘要和版本后按 `y`。安装器自动读取同目录的本地清单，仍需联网获取第三方模组和加载器。按下文完成 EULA 和启动流程。确认能进新世界，正常停服后再开服检查持久化。首次升级前另用副本检查差异预览、备份和回滚。
6. 记录结论、提交号和 `SHA256SUMS.txt`。验收有问题则修正源文件，在新目录生成整套附件，勿混用旧文件。发布前单独核对直接嵌入的第三方 JAR 和美术资源的分发条件。已公开的版本号不覆盖旧内容。

```powershell
python -B tools/release_bundle.py --write pack/dist/test-0.1.0
```

第六批本地包起，CurseForge ZIP 根目录包含一份与 `branding/ctc-icon-1024.png` 相同的 `icon.png`，供 Prism 新导入时识别。已导入实例的图标不会自动改变。双端包保留 NEI Features for JEI，专服工程的 `pack/server/mods.json` 在 `server` 列表维护 `nei-features-for-jei`。客户端自动合成及按键预设在 ConfiguredDefaults 中维护。

第八批起使用配套 0.5.1、Immersive Convergence b126 和 Immersive Technology b1528。技术扳手的物品 ID 更新为 `immersiveconvergence:formation_tool`。三份模组及任务书应成套更新。按上面的常规命令导出，重复生成需换新输出目录。

输出根目录的两个 ZIP 用于本地手动验收。`server/` 中保存同批四份标准专服附件。正式发布如需 GitHub 自动选版，按下方步骤生成带固定标签的引导包；确认其余三份附件与已验收包摘要一致。手动验收包不绑定尚不存在的 GitHub Release。正式上传前需要单独确认。

## 作者预览

准备 Python 3.11+。客户端正式导出还需 Packwiz。公开仓库的专服构建脚本位于 `pack/server/`，分开维护时也可使用相邻的 `../CTC-Server-Distribution/` 工作树。下文用 `--instance .` 读取当前开发实例。构建前先按主 README 生成战利品表，准备好对应版本的 JAR 和 Prism 的 `minecraft/mods/.index/*.pw.toml` 索引，未收录的 JAR 需匹配 `pack/server/mods.json` 中唯一的本地规则。**整合包版本只取当前实例 [pack/pack.toml](../pack/pack.toml) 顶层 `version`**。配套模组 JAR、Minecraft 和 NeoForge 各有独立版本。

以下命令只读，不生成发行包。在同一 PowerShell 会话保留变量。

```powershell
$v = '0.1.1'
$server = if (Test-Path './pack/server/build.py') { (Resolve-Path '.').Path } else { (Resolve-Path '../CTC-Server-Distribution').Path }
python -B tools/pack_version.py
python -B tools/pack_version.py --set $v
.\pack\sync-and-export.ps1 -Version $v -Export -ExportModrinth -DryRun
python -B "$server/pack/server/build.py" --instance . --version $v
python -B "$server/tools/server_dist/check_dependencies.py" --instance .
```

- 第一项核对源版本和主菜单 `CTC v…`。若只有菜单数字过期，确认源版本正确后运行 `python -B tools/pack_version.py --write` 修复，再重新检查。版本元素缺失或重复时先查[菜单布局](MENU_V4.md)。
- 客户端预览核对计划文件名、模组数量及配置白名单。正式同步会重建 `pack/` 中的镜像，直接修改 `minecraft/` 下的源文件。强制配置列入 [sync-manifest.json](../pack/sync-manifest.json)，个人默认预设放入 `minecraft/configureddefaults/`。
- 专服检查模组分类、文件摘要、配置与依赖。分类变化时检查独立工程的 `pack/server/mods.json`。静态通过不代表能启动。测试如需实际附件，可在专服构建命令后追加 `--write "$server/pack/dist/test-$v"`，仅写入全新测试目录。此处的 `--version` 只覆盖本次专服构建，不能当作主包升版。

## 作者升版与发布

先保存可恢复的开发实例和两个工程的当前快照，包括未跟踪的发行源文件、原版客户端归档及同版专服附件。确认目标版本没有已发布的同名成品。版本示例为 `1.2.3` 或 `1.2.3-rc.1`，最长 20 个 ASCII 字符，字母小写，纯数字段不加前导零，不输入 `v`。工具拒绝降版。

**交互入口**为 [pack/pack-menu.bat](../pack/pack-menu.bat)。按 `5` 预览当前同步，按 `V` 输入版本或 `patch`、`minor`、`major`，确认预览后输入 `y` 才改版。输入 `sync` 可按源版本修复菜单。随后按 `1` 导出客户端 ZIP，或按 `3` 同时导出 ZIP 和 MRPACK。也可直接按 `2` 输入版本并确认导出 ZIP。按 `7` 检查最新 ZIP。菜单不生成独立专服附件。

**命令行入口**与上述菜单二选一。只改版本可运行 `python -B tools/pack_version.py --set $v --write`。自动递增时先运行 `python -B tools/pack_version.py --bump patch`，确认后再加 `--write`。`patch` 会把 `1.2.3-rc.1` 转为 `1.2.3`。已经升版时，导出命令省略 `-Version $v`，将变量 `$v` 设为已确认的版本。

```powershell
.\pack\sync-and-export.ps1 -Version $v -Export -ExportModrinth
```

只发布 CurseForge 时去掉 `-ExportModrinth`。不传版本会严格检查菜单，一致才继续。脚本先生成并校验所选归档，再逐个替换同名文件。导出失败后已写入的版本与镜像可能保留，最后替换失败时两种格式可能不同步。逐个核对再重试，避免重复递增。详见[打包手册](../pack/README.md)。不要用 `-Side server` 生成专服发行附件，它与同版本客户端共用 ZIP 文件名。

**正式专服构建**沿用已确认的主包版本，省略 `--version`。输出目录必须尚不存在。以下命令仅在本地生成附件。将 `v$v` 换成实际准备发布的 GitHub Release 标签，确保与附件中的整合包版本对应。首装会核对随包的标签和版本，已登记专服默认检查同仓库的最新正式版。仅本地测试时同时省略 `--repository` 和 `--release-tag`。

```powershell
$release = "$server/pack/dist/server-$v"
python -B "$server/pack/server/build.py" --instance . --repository XNFu2/Crust-to-Cosmos --release-tag "v$v" --write $release
```

**发布前复核**只保留实际生成的 `--verify` 参数。客户端校验文件名、清单和包内菜单版本。专服清单校验包标识、版本、MC 和 NeoForge。另将四个附件的 SHA-256 与实际待发文件逐一比对，留存发布记录。

```powershell
python -B tools/pack_version.py --verify "pack/dist/Crust-to-Cosmos-$v.zip" --verify "pack/dist/Crust-to-Cosmos-$v.mrpack" --verify "$release/server-manifest.json"
Get-ChildItem -LiteralPath $release -File | Get-FileHash -Algorithm SHA256
```

先在隔离环境核对候选版本。正式发布时，将同次构建的 `ctc-server.zip`、`server-manifest.json`、`server-overrides.zip`、`ctc-companion.jar` 按原名传齐同一个草稿 Release，复核后再发布，并注明匹配的客户端版本和摘要。引导包只含更新工具和说明。预发布版或未公开测试请明确指定本地附件目录或固定标签，避免误取最新正式版。导出和推送代码都不会直接更新玩家或专服。

## 客户端更新与回滚

关闭游戏，保留旧实例和完整备份。将同版本 ZIP 或 MRPACK 导入新的 Prism 实例，核对主菜单版本后再迁移需要的个人配置和存档副本。旧 `mods/`、整套 `config/` 与 `kubejs/` 不要覆盖新版。回滚时保留新版实例供排查，重新使用旧实例及更新前的存档，避免旧版本打开已经升级过的世界。

## 专服安装和更新

本地验收包默认读取安装器旁边的 `server-manifest.json`。重复运行同一份安装器时，若本地清单与已安装内容一致，显示 `Already at the target version` 后正常结束。源码仓库更新不会改变本地清单。要测试下一批，请将新包解压到单独的目录，从新目录运行 `.\install.bat --target "原专服目录的完整路径" --interactive`。两批即使显示相同版本号，也会逐文件核对差异。

第六包起，Windows 终端在单行下载进度刷新期间暂时隐藏光标，离开进度显示时恢复原状态。无法控制光标时，刷新后将光标留在行末。只有一个待准备文件时只启用一个下载任务。

准备 Python 3.11+。自动安装 NeoForge 使用 64 位 Java 21。启动游戏时可尝试 **Java 25 和 ZGC**。本包 8 GiB 客户端以 Java 25 + ZGC 联机暂未发现相关问题，6 GiB 专服仅实测 Java 21。要试用 ZGC，先备份 `user_jvm_args.txt`，再单独加入一行 `-XX:+UseZGC`，不要同时启用其他垃圾收集器。脚本保留原 JVM 参数。参见 [NeoForge 专服指南](https://docs.neoforged.net/user/docs/server/)。

分发包内的安装、更新、帮助信息和 README 统一使用英文。安装入口参考 [FTB 专服流程](https://docs.feed-the-beast.com/docs/support/Guides/Server/)。新服可把引导包完整解压到空的专服目录，双击 `install.bat` 或在终端运行 `sh install.sh`。无参数且有交互式终端时进入向导。核对目录、版本、加载器和待写入文件后输入 `y` 确认，直接回车取消。新服同时安装 NeoForge 和整合包，已有服按差异更新。安装后另行运行 `run.bat` 或 `sh run.sh`，首次启动生成 EULA 后请阅读并在同意时自行接受。

下面演示把工具和专服分开维护。示例把可信的同版四个附件放在 `D:\CTC\releases\0.1.1`，先核对作者公布的 SHA-256。用 `--target` 指向实际专服，省略时默认写入引导脚本所在目录。每版解压新的引导包，包含任务书写回审核表 `quest-writebacks.json`。保留已有专服的 `.ctc/`。脚本不会自动停服、开服或同意 EULA。

```powershell
$v = '0.1.1'
$source = "D:\CTC\releases\$v"
$helper = "D:\CTC\updater\$v"
$live = 'D:\CTC\live'
Get-ChildItem -LiteralPath $source -File | Get-FileHash -Algorithm SHA256
```

确认摘要后执行。首次解压用新目录，已有同版工具时跳过解压。Linux 可在解压目录使用 `sh install.sh --target /srv/ctc --source /srv/releases/0.1.1`，其余选项相同。

```powershell
Expand-Archive -LiteralPath "$source/ctc-server.zip" -DestinationPath $helper
& "$helper/install.bat" --target $live --source $source --expect-version $v
```

带参数默认只预览。追加 `--verbose` 查看完整差异，追加 `--interactive` 看完差异再确认，`--apply` 则直接执行。两种执行方式互斥。`--expect-version` 严格核对目标清单版本。核对旧版、目标版、NeoForge、补齐和移除项目。本地附件模式仍可能需要联网下载第三方 JAR。

**模组进度**　`Mods ready [120/333]  Downloaded 45  Local 75` 表示本次需要准备的 333 个 JAR 中，120 个已通过校验并写入暂存目录。45 个在本次联网下载，75 个来自缓存、导入、已有文件或本地附件。终端逐个刷新，重定向日志逐行保留计数。失败文件不计入。已有且无需变更的 JAR 不计入分母。此阶段完成后仍需安装或检查 NeoForge。

第五包起默认最多并行下载 8 个模组，`.\install.bat --threads 4 --interactive` 可调整并发上限后交互确认。取值 1–32，1 为串行。NeoForge 自行下载的库不受此选项影响。进度包含活动数、失败数和近期实际接收速度，重试流量也计入速度。单项下载失败后继续处理其他文件，最终汇总并停止，不安装加载器或替换正式文件。保留缓存再试。

**在已安装的本地测试服预备更新**　停服后，维护者可在主工作树运行 `python -B tools/stage_local_update.py --server <测试服> --bundle <新批次目录> --known <已安装批次目录>`。批次目录指含 SHA256SUMS.txt 的可信本地构建目录，曾单独更换脚本时可重复传入 `--known`。默认只预览，追加 `--write-backup <服外新目录>` 才备份和刷新根目录引导文件及发行附件。工具拒绝不匹配的本地文件，保留 `.ctc/server-manifest.json` 和已安装内容。随后从测试服目录执行 `.\install.bat --verbose` 预览真实更新计划，实际应用仍需单独确认。批次共用版本号时以文件计划为准。

**代理与中断**　需要 HTTP 代理时，在运行安装器的同一 PowerShell 窗口设置 `$env:HTTP_PROXY = $env:HTTPS_PROXY = "http://127.0.0.1:7879"`，端口按本机调整。第四批验收包开始，安装器会为 NeoForge 的 Java 子进程设置对应代理，缺失的协议回退到 `ALL_PROXY`。Python 下载请显式设置 `HTTPS_PROXY`。仅转发无认证的 HTTP 代理，不修改开服参数。若中途停止，等安装器和 Java 退出，保留原目录的 `.ctc/`、`libraries/` 和同批清单。可从独立解压的新引导包运行 `& "$helper/install.bat" --target $live --source $source --interactive`，确认显示 `Resume installation` 及正确目录再继续。不要并行运行安装程序。

维护者可在专服源码工作树运行 `python -B tools/server_dist/check_java_proxy.py`，使用 JDK 21 检查 Java 实际选择的代理类型。加 `--system-only` 对比旧参数，加 `--expect HTTP --head` 通过所选路线请求一个 NeoForge Maven 文件头。默认不请求文件，不启动安装器或游戏。类型不符或请求未返回 200 时退出码非零。

版本来源三选一。使用 `--source` 指定本地发行目录或固定版本 HTTPS 附件目录。带 GitHub 来源的引导包也可改用 `--tag "v$v" --expect-version $v` 或 `--latest`。后者忽略随包首装版本，直接检查最新正式版。跟随最新正式版时会拒绝可识别的版本降级。接管旧服时不使用首装固定标签，建议显式选定版本。

- **新服**使用独立空目录。预览正确后执行 `& "$helper/install.bat" --target $live --source $source --expect-version $v --install-neoforge --apply`。已有相应加载器时省略 `--install-neoforge`。
- **手工旧服首次接管**若没有 `.ctc/server-manifest.json`，在预览和应用命令中都追加 `--previous "D:\CTC\releases\旧版本\server-manifest.json"`，替换为实际旧清单。没有清单时先人工核对重复 JAR，`--adopt` 会保留未知 JAR。已登记专服不要指定 `--previous`。加载器版本变化时另建目录迁移。
- **已登记旧服**先正常停服，等进程退出。备份整个专服目录，包括实际世界、玩家数据、配置、权限、启动脚本和隐藏的 `.ctc/`。外置世界或数据库需另行备份。以下示例使用普通本地目录，将备份存到专服之外。

```powershell
$backup = "$live-backup-$(Get-Date -Format yyyyMMdd-HHmmss)"
if (Test-Path -LiteralPath $backup) { throw '备份路径已存在' }
Copy-Item -LiteralPath $live -Destination $backup -Recurse -Force -ErrorAction Stop
Get-ChildItem -LiteralPath $backup -Force
& "$helper/install.bat" --target $live --source $source
```

**确认备份能恢复、停服后预览仍正确，再应用更新**。只管理清单列出的模组、配置和脚本。若提示冲突，先另存本地修改，逐项核对后移开冲突文件，重新预览，更新后按需手工合并。不要直接删掉不认识的文件。

```powershell
& "$helper/install.bat" --target $live --source $source --expect-version $v --apply
if ($LASTEXITCODE -ne 0) { throw '更新失败，先核对日志和备份' }
& "$helper/install.bat" --target $live --source $source
Get-Content -Raw -Encoding UTF8 "$live/.ctc/server-manifest.json" | ConvertFrom-Json | Select-Object version,minecraft,neoforge
```

复核显示 `Already at the target version.` 及预期版本号后，再按原方式开服并检查日志。安装记录由脚本重新序列化，核对版本和文件计划即可。若中断后出现 `.ctc/updating` 锁，先排除仍在运行的更新进程，再检查备份与安装状态。加载器安装中断按分发工具的 `pack/server/README.md` 处理。

### 专服回滚

`.ctc/backup-*/` 只保存被替换或移除的受管文件及旧清单，**不含世界**。若新版本无法使用，停服后保留故障目录和日志。确认 `$backup` 是本次更新前的完整备份，使用以下命令恢复到原路径。外置数据也要恢复到同一时间点。

```powershell
Get-ChildItem -LiteralPath $backup -Force -ErrorAction Stop
$failed = "$live-failed-$(Get-Date -Format yyyyMMdd-HHmmss)"
if (Test-Path -LiteralPath $failed) { throw '故障目录已存在' }
Move-Item -LiteralPath $live -Destination $failed -ErrorAction Stop
Copy-Item -LiteralPath $backup -Destination $live -Recurse -Force -ErrorAction Stop
```

核对旧世界、旧清单和匹配的客户端后再开服。避免只替换模组、篡改版本号或让旧版读取新版写过的世界。作者撤回有问题的发行时，保留故障版本记录，恢复已核对的上版内容，再用更高版本发布修复。
