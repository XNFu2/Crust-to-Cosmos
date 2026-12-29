# Crust to Cosmos 版本更新与回滚

## 给玩家和服主

| 文件 | 用途 |
|---|---|
| `Crust-to-Cosmos-<版本>.zip` | 普通客户端。导入启动器后按清单补齐第三方模组 |
| `Crust-to-Cosmos-<版本>-Client-Full.zip` | QQ 群内测的全模组客户端。仍需匹配的游戏、加载器和 Java 环境 |
| `Crust-to-Cosmos-<版本>-Server.zip` | 常规服务端包，解压后直接得到 `mods/`、`config/`、`kubejs/` |
| `SHA256SUMS.txt` | 与所在目录中的 ZIP 对应，用于核对传输完整性 |

同版本客户端任选其一。专属中文资源包由作者单独提供，可按个人需要启用。

## 服务端安装和更新

1. 准备独立的 Minecraft 1.21.1、NeoForge 21.1.268 服务端和 Java 21 环境。核对包版本、来源及 SHA-256。压缩包只提供整合包内容，基础服务端和启动脚本由服主准备。
2. 初次使用时，把服务端 ZIP 的三个目录解压到服务端根目录。检查没有多套一层文件夹。由服主阅读并决定是否接受 Minecraft EULA，再按 NeoForge 的常规方式启动。
3. 更新前停服，完整备份旧服目录。在干净的新目录准备同版基础服务端并解压新包，按需迁移世界副本、白名单和经审核的服主设置。不要把旧模组、旧脚本和新版本混放。保留旧服与原始备份，先验证副本。
4. 恢复时停服，整套换回更新前的服务端和对应存档。避免用旧模组直接加载已升级的世界。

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

双端构建从主实例复制白名单输入到临时目录，在那里生成任务书、导出客户端并制作服务端。独立复核会比对主实例、客户端和服务端的实际文件，检查模组分类、版本、摘要、清单、任务书、ServerCore YAML 和菜单资源。服务端 `config/fml.toml` 使用 FML 自带的早期窗口。全模组客户端另从已校验的普通客户端和主实例 JAR 生成。工具不启动游戏、不上传或发布。

## 客户端更新与回滚

保留原实例及其存档和个人设置。将新包导入独立实例，先在副本上检查资源包、控制设置和任务进度。需要回退时使用版本匹配的旧实例和旧存档。按玩家选择单独启用中文资源包。
