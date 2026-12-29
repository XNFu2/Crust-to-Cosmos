# Crust to Cosmos 版本更新与回滚

## 给玩家和服主

| 文件 | 用途 |
|---|---|
| `Crust-to-Cosmos-<版本>.zip` | 普通客户端。导入启动器后按清单补齐第三方模组 |
| `Crust-to-Cosmos-<版本>-Client-Full.zip` | QQ 群内测的全模组客户端。仍需匹配的游戏、加载器和 Java 环境 |
| `Crust-to-Cosmos-<版本>-Server-Installer.zip` | 服务端轻量安装包，首次安装可下载 NeoForge 和第三方模组，已有服务端可增量更新 |
| `Crust-to-Cosmos-<版本>-Server.zip` | 同一服务端的完整游戏文件，解压后直接得到 `mods/`、`config/`、`kubejs/` |
| `SHA256SUMS.txt` | 与所在目录中的 ZIP 对应，用于核对传输完整性 |

同版本客户端任选其一。专属中文资源包由作者单独提供，可按个人需要启用。

## 服务端安装和更新

两种方式使用同一份游戏文件，任选一种。核对来源、版本和 SHA-256。使用 Minecraft 1.21.1、NeoForge 21.1.268 和 64 位 Java 21。接受 Minecraft EULA 和启动游戏由服主自行决定。

### 首次安装

准备 Python 3.11+，将轻量安装包解压到空目录，双击 `install.bat` 或执行 `sh install.sh`。核对目录及版本并确认，脚本会安装 NeoForge、校验并补齐整合包文件。完成后用 `run.bat` 或 `sh run.sh` 开服。已有对应版本的空白 NeoForge 服务端时，也可直接将完整 ZIP 的三个目录解压到其根目录。

### 从 Beta.1 更新

先停服，完整备份旧服及世界，保留 `.ctc/server-manifest.json`。把新版轻量安装包解压到单独目录，在该目录打开终端并将下方示例路径换成旧服根目录。删除 `--interactive` 参数可只预览。

```powershell
.\install.bat --target "D:\CTC-Server" --interactive
```

```sh
sh install.sh --target "/srv/ctc" --interactive
```

确认目标版本和差异后输入 `y`。未变化的模组直接复用。若旧服自行生成过不同的 `config/servercore/optimizations.yml`，脚本会报冲突，先备份、核对并移开冲突文件，重试后按需合并设置。脚本的自动备份只覆盖被替换或删除的受管文件和原清单。回滚需停服并恢复同一时间点的完整备份。

### 更新来源

群包默认读取随附清单。Beta.1 原脚本可用 `--source` 指向新版轻量包的解压目录，直接双击旧脚本仍会读旧清单。升级后请用新版脚本。Beta.2 起也可把 `--source` 指向新版轻量 ZIP。需要在每次运行时自动检查固定来源，可在脚本旁的 `source.txt` 写入受信任的绝对路径或 HTTPS 更新目录。仅推送源码不会改变更新源。详见轻量包里的 `README.md`。

### QQ 群 Beta 和正式版

Beta 只在 QQ 群内测。服务端随包提供 `mods/mc_dev_bridge_data-0.3.1.jar` 和 `kubejs/server_scripts/mcdb_recipes.js`。使用在线认证，只给受信任的管理者 OP 权限。数据变更入口要求已认证、在 OP 名单内且权限等级至少为 2。此权限可影响持久化数据。完整开发桥不随包分发，客户端也不含接收端和适配脚本。

作者和群友实际游玩、根据反馈修改且决定正式上架 CurseForge 后，再制作正式版。正式版服务端包排除上述两项。旧 Beta 服切换时按上文在新目录部署，确认两个文件均不存在。已写入世界的数据仍需在副本中单独核对。制作本地候选、交付 QQ 群与公开发布分别确认。

## 发布前手动校验

在 Prism 主实例根目录运行，需 Python 3.11+、PowerShell 7、Packwiz，以及相应检查所需的 Java、Node 和本地模组。下文示例版本为 `0.2.0-beta.2`。任一步返回非零时，查明该步原因再继续。新建目标目录须由命令创建，避免覆盖旧包。

### 1. 同步原稿和主实例

- 任务书维护在 `tools/quests/`。先用 `python -B tools/quests/campaign.py` 查差异，确认游戏内手改已回写，再用 `--write` 更新生成文件并复查。工业配方检查见[根目录说明](../README.md#修改流程与回归)。
- 用 `python -B tools/prepare_sources.py` 核对掉落表。缺少时按根目录说明生成。用 `python -B tools/prepare_sources.py --mods --write` 生成 `outputs/source-v4/MODS.md`，与根目录 `MODS.md` 比较，核准后更新。模组变化时同步检查专项目录的 `server/mods.json`。
- `minecraft/` 是主实例真实内容。配置白名单和版本在 `pack/` 中维护。游戏内容镜像统一由 Packwiz 同步。版本号由整合包工具同步到主菜单，配套模组 JAR 另行管理。

### 2. 设置路径和版本

本机私有的 `.ctc-local.json` 用 `project` 指向独立的专项目录，`bridgeKit` 指向已构建的 0.3.1 data-kit ZIP。专项目录下的 `server/` 保存服务端构建代码和分类表。此私有文件不得随包导出。使用独立源码副本时，如没有本机配置，默认在根目录找 `server/`，也可为双端构建与复核命令传入 `--server <目录>`，Beta 另传 `--bridge-kit <ZIP>`。正式版不要传套件。

```powershell
$v = '0.2.0-beta.2'
$project = (Get-Content -LiteralPath .ctc-local.json -Raw -Encoding UTF8 | ConvertFrom-Json).project
$pair = Join-Path $project "dist/$v"
$full = Join-Path $project "dist/$v-Client-Full"
python -B tools/pack_version.py
python -B tools/pack_version.py --set $v
```

确认预览后用 `python -B tools/pack_version.py --set $v --write` 写入。用 `pwsh -NoProfile -File pack/sync-and-export.ps1 -DryRun` 预览镜像变化，检查将删除和覆盖的路径。确认后不带 `-DryRun` 同步。单独 Packwiz 导出只用于客户端。

### 3. 本地构建与复查

```powershell
python -B tools/release_bundle.py
python -B tools/release_bundle.py --write "$pair"
python -B tools/release_check.py "$pair"
python -B tools/release_full_client.py "$pair/Crust-to-Cosmos-$v.zip" --write "$full"
```

双端构建从主实例复制白名单输入到临时目录，在那里生成任务书、导出客户端并制作服务端。完整服务端和轻量安装包来自同一组内存中的文件。独立复核会比对主实例、客户端和服务端的实际文件，检查模组分类、版本、摘要、更新清单、下载标识、内嵌文件、任务书、ServerCore YAML 和菜单资源。服务端 `config/fml.toml` 使用 FML 自带的早期窗口。全模组客户端另从已校验的普通客户端和主实例 JAR 生成。工具不启动游戏、不上传或发布。

### 4. 隔离核对安装和升级

下面的演练用旧安装包还原受管文件，再从新版完整 ZIP 取相同摘要的第三方 JAR。需要两版第三方 JAR 均可在新包中找到。新装演练通过本地导入提供第三方文件，只验证整合包文件。演练使用临时目录，不读取真实服务端或玩家存档。工具说明和可选更新源制作见服务端构建工具目录的 `README.md`。

```powershell
python -B tools/test_release_check.py
python -B -m unittest discover -s "$project/server" -b
python -B "$project/server/rehearse_update.py" --previous "$project/history/dist/0.2.0-beta.1/Crust-to-Cosmos-0.2.0-beta.1-Server.zip" --installer "$pair/Crust-to-Cosmos-$v-Server-Installer.zip" --full "$pair/Crust-to-Cosmos-$v-Server.zip" --fresh
```

## 客户端更新与回滚

保留原实例及其存档和个人设置。将新包导入独立实例，先在副本上检查资源包、控制设置和任务进度。需要回退时使用版本匹配的旧实例和旧存档。按玩家选择单独启用中文资源包。
