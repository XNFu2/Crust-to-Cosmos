# Crust to Cosmos — Packwiz 打包工具与命令手册

本机设置了 `.ctc-local.json` 时，导出目录为专项目录下的 dist/。隔离构建和未设置本机路径的源码副本仍用 pack/dist/。制作服务端、QQ 群 Beta 及完整双端复查请按[双端制作说明](../docs/PACK_UPDATE.md)。

本目录（`pack/`）托管 `Crust to Cosmos`（MC `1.21.1` · NeoForge `21.1.268`）的 Packwiz 整合包工程、白名单同步脚本与交互式 TUI 工具。

> **核心原则**：**无需手动复制任何文件进 `pack/`**，也不要直接编辑 `pack/mods/`、`pack/config/`、`pack/kubejs/`、`pack/configureddefaults/`（它们会在每次同步时自动与 `minecraft/` 镜像对齐）。平时照常在 Prism Launcher 中开发即可。

---

## 一、交互式 TUI 菜单

需要在 PATH 中提供 Python 3.11 或更高版本的 `python`，同步索引或导出还需要 Packwiz。支持 Windows PowerShell 5.1 和 PowerShell 7。直接双击 **[pack-menu.bat](./pack-menu.bat)**，或在实例根目录终端运行下列脚本。

```powershell
.\pack\pack-tui.ps1
```

可用方向键和 Enter 选择，或直接按下对应键。顶部显示当前整合包版本、MC 和 NeoForge 版本、启用模组数、白名单规则数量及最近的 ZIP。

| 按键 | 用途 |
| --- | --- |
| **V** | 只操作版本。输入 `0.2.0`、`0.2.0-rc.1`，或用 `patch`、`minor`、`major` 递增版本。输入 `sync` 按 `pack.toml` 修复主菜单版本。预览后输入 `y` 或 `yes` 才写入，不打包。 |
| **1 / 2 / 3** | 按当前版本导出 CurseForge 包、输入并确认新版本后导出 CurseForge 包、按当前版本同时导出 ZIP 和 MRPACK。 |
| **4 / 5** | 同步并刷新索引，或只读预演并列出白名单命中项。 |
| **6 / 7** | 检查默认客户端配置差异，或对照当前版本校验最新 ZIP 并列出内部结构。 |
| **8 / 9** | 编辑 `sync-manifest.json`，或打开导出目录。 |
| **0 / Q / Esc** | 退出。 |

### 版本和归档校验

[pack.toml](./pack.toml) 顶层 `version` 是整合包版本的唯一来源，支持单引号或双引号。[版本工具](../tools/pack_version.py)同步正式 FancyMenu 布局 `ctc_title.txt` 中的 `ctc-pack-version`。版本号最长 20 个小写 ASCII 字符，不含显示前缀 `CTC v`。主菜单与源版本不一致时，普通同步、预演和导出会在改动镜像前停止。按 **V** 输入 `sync` 可修复已有的版本行。详见[更新说明](../docs/PACK_UPDATE.md)。

脚本在 `dist/` 下的临时子目录生成同名归档，核对文件名、归档清单和归档中主菜单的版本，打印 SHA-256。请求的全部格式通过后才逐个替换目标文件。若导出或校验失败，旧归档保留。已确认的源版本修改和文件同步会保留，可修复问题后按当前版本重试。若最后替换时目标被占用，可能已有一个格式更新，请检查每个格式的成功回显。

---

## 二、快捷批处理（双击运行）

| 文件 | 作用 | 等价命令 |
| --- | --- | --- |
| `pack\pack-menu.bat` | 打开交互式 TUI 菜单（推荐） | `.\pack\pack-tui.ps1` |
| `pack\export.bat` | 一键同步 + 刷新索引 + 导出 CurseForge `.zip` | `.\pack\sync-and-export.ps1 -Export` |
| `pack\sync.bat` | 仅同步文件 + 刷新 `index.toml`（不打包） | `.\pack\sync-and-export.ps1` |

---

## 三、`sync-and-export.ps1` 常用命令与完整参数表

下列命令在包含 `minecraft/` 和 `pack/` 的实例根目录运行。

### 常用命令速查

```powershell
# 1. 一键同步并导出 CurseForge 客户端包（输出到 dist\）
.\pack\sync-and-export.ps1 -Export

# 2. 先预览，确认后执行第二行。第二行会更新整合包和主菜单版本并导出
.\pack\sync-and-export.ps1 -Version 0.2.0 -Export -DryRun
.\pack\sync-and-export.ps1 -Version 0.2.0 -Export

# 3. 仅同步并刷新 packwiz index.toml（不打包，方便提交 Git 前看 diff）
.\pack\sync-and-export.ps1

# 4. 预览模式：只打印白名单命中的 config/ 清单，不写入任何文件
.\pack\sync-and-export.ps1 -DryRun

# 5. 同时导出 CurseForge (.zip) 与 Modrinth (.mrpack) 两种格式
.\pack\sync-and-export.ps1 -Export -ExportModrinth

# 6. 仅导出 Modrinth (.mrpack)
.\pack\sync-and-export.ps1 -ExportModrinth

# 7. 从实例根目录预检双端与服务端模组分类
python -B tools/release_bundle.py
```

### 完整参数表

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `-Export` | 开关 | `false` | 同步后执行 `packwiz curseforge export`，输出 `dist\<前缀>-<版本>.zip` |
| `-ExportModrinth` | 开关 | `false` | 同步后执行 `packwiz modrinth export`，输出 `dist\<前缀>-<版本>.mrpack` |
| `-Version <string>` | 字符串 | 省略时校验当前版本 | 显式更新 `pack.toml` 和主菜单版本，再同步或导出。无效版本和降版会被拒绝 |
| `-Side <client\|server\|both>` | 枚举 | `client` | 传给 `packwiz curseforge export --side` 的端侧过滤参数 |
| `-DryRun` | 开关 | `false` | 预览版本、计划导出路径和白名单结果。即使指定 `-Version` 也不写文件、不运行 Packwiz |

---

## 四、白名单配置（`sync-manifest.json`）说明

[sync-manifest.json](./sync-manifest.json) 是唯一需要维护的同步配置文件：

| 字段 | 说明 | 示例 |
| --- | --- | --- |
| `instanceMinecraftDir` | Prism 实例 `minecraft/` 目录（支持相对路径） | `"..\\minecraft"` |
| `exportDir` | 导出包输出子目录 | `"dist"` |
| `exportFilePrefix` | 导出包文件名前缀 | `"Crust-to-Cosmos"` |
| `syncDirectories` | 全目录镜像同步列表（当前同步 `kubejs` 与 `configureddefaults`），每项可配 `exclude` 通配符 | `[{"name":"kubejs","exclude":["logs/**"]}]` |
| `configInclude` | **强制覆盖导出**的 `config/` 白名单（支持单文件、`*` 与 `**` 通配符） | `["fml.toml", "almostunified/**", "Mekanism/tools.toml"]` |
| `configExclude` | 在 `configInclude` 命中结果中进一步排除的规则 | `["**/*.bak", "**/*.tmp", "**/*.log"]` |
| `excludeMods` | 仅开发，主实例启用，分发时排除（匹配 `.jar` 或 `.pw.toml` 文件名） | `"mc_dev_bridge*"` 等五项 |
| `disabledContent` | 主实例停用或已移出的内容，分发时也排除。仍在 mods 的停用文件以 `.jar.disabled` 结尾，规则匹配原名。已移出的文件无需放回 | `"botanypots-*.jar"` 等 |
| `modSideOverrides` | 手工覆写个别模组的 `side`（键为 `.pw.toml` 文件名或去后缀 slug） | `{"sodium": "client"}` |

### 强制配置 vs `configureddefaults` 分工原则

- **直接打包 `config/`（写入 `configInclude`）**：
  - 非客户端配置（common / server / world / startup / loader，如 `almostunified/**`、`carryon-common.toml`、`fml.toml`、`ftbchunks-world.snbt`、`Mekanism/{additions,tools}.toml`、`mekanism_unleashed-startup.toml`）
  - 整合包固定门面（`fancymenu/`、`drippyloadingscreen/options.txt`）与任务书（`ftbquests/quests/**`）
- **保留在 `minecraft/configureddefaults/`**：
  - 纯客户端默认偏好（`options.txt`、`ftbchunks-client.snbt`、`supplementaries-client.toml`、`jei-client.ini`）与托管资源包（`resourcepacks/*`），避免版本更新覆盖玩家个人设置。

---

## 五、Packwiz 原生 CLI 常用命令（参考）

在 `pack/` 目录下执行以下原生命令。若 `packwiz.exe` 未加入系统 `PATH`，请改用本机的完整安装路径。

```powershell
# 手动刷新 index.toml
packwiz refresh

# 列出当前追踪的全部模组
packwiz list

# 在 pack/ 下仍通过同步脚本导出，确保主菜单、清单与文件名一致
.\sync-and-export.ps1 -Export -ExportModrinth

# 启动本地 HTTP 索引服务（配合 packwiz-installer 联机测试）
packwiz serve
```

> **提示**：升级 Minecraft 或 NeoForge 版本时，请同步修改 [pack.toml](./pack.toml) 中 `[versions]` 下的 `minecraft` / `neoforge` 版本号。
