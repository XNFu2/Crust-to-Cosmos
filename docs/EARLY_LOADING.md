# Crust to Cosmos 启动窗口

适用版本为 Minecraft 1.21.1、NeoForge 21.1.268、FML 4.0.45、Drippy Loading Screen 3.2.1 与 FancyMenu 3.11.2。以下依据本机 JAR 静态核对。旧启动日志可证明加载顺序，新配置的实际视觉效果尚未运行验证。

## 窗口交接

1. NeoForge 从 `config/fml.toml` 读取 `earlyWindowControl = true` 和 `earlyWindowProvider = "drippy_early_window"`。独立的 Drippy earlywindow JAR 通过 `GraphicsBootstrapper` 与 `ImmediateWindowProvider` 提供早期窗口。默认提供者为 `fmlearlywindow` 时，Drippy 引导器会选择自己的提供者，并保留其他显式选择。
2. `DrippyEarlyWindowProvider` 创建窗口时读取 `config/drippyloadingscreen/options.txt` 中的标题、贴图等。传给窗口的标题为 `Crust to Cosmos`。早期贴图路径以游戏目录为根，使用 `/config/fancymenu/assets/ctc/loading.png` 和 `/config/fancymenu/assets/ctc/title.png`。背景等比铺满，超出窗口的部分居中裁切。
3. Minecraft 接手窗口时可重新设置标题。早期渲染会延续到 Drippy 接手并注册 `drippy_loading_overlay`。后期布局由 `config/fancymenu/customization/` 提供，窗口标题及图标由 `config/fancymenu/options.txt` 控制。

早期 Drippy 3.2.1 的窗口配置未提供图标键，早期 JAR 未发现 `glfwSetWindowIcon` 调用。FancyMenu 的 `WindowHandler` 在后期可为 GLFW 窗口设置 16×16、32×32 图标。启动器实例、Java 可执行文件和操作系统任务管理器的图标不在这组配置的控制范围内。交接期间可能短暂显示默认标题或图标。

## 进度与布局

`EarlyWindowLoadingStatus` 读取 FML 的进度计和启动通知。进度条及其下方的 `{progress}%` 使用 Drippy 平滑后的阶段进度。后期资源重载有独立进度，两段百分比可能重新计数。保留左下角最多六行原生启动消息，未触碰错误处理机制。

布局使用 Minecraft GUI 缩放后的宽高。以 1600×900 窗口、缩放 2 为例，逻辑尺寸为 800×450。标题 300×84，居中上移 22。进度条 244×8，水平居中，中心纵坐标为 `floor(0.8325 × 高度) − 43`。常规最小逻辑尺寸 320×240 下，标题下缘为 140，进度条从 152 开始，百分比下缘为 171，六行消息最早从 176 开始。强制 Unicode 字体、极小窗口及特别长的消息需另行确认。

## 静态复核

在整合包根目录使用 Python 3.11+ 和 Pillow 10.1+。默认只读，返回 0 表示通过，非零表示配置、资产、布局或调用参数存在问题。

```powershell
python -B tools/ctc_early_loading.py --write
python -B tools/ctc_early_loading.py --staged
python -B tools/ctc_early_loading.py --preview
python -B tools/ctc_early_loading.py
```

- `--write` 读取现有配置，仅生成 `outputs/early-v4/config/drippyloadingscreen/options.txt`。保留后期参数，要求早期布局版本为 2。
- `--staged` 比对预制配置，检查 `outputs/brand-v4/` 的背景、透明标题、尺寸及常见逻辑尺寸下的排版。
- `--preview` 执行预制检查并生成 `outputs/early-v4/early-preview.png`。静态示意使用示例进度和替代字体，实际的百分比、消息、滤镜及字体由游戏渲染。
- 无参数时核对 `minecraft/` 内的配置和贴图。可用 `--game` 指定其他只读游戏目录。工具不启动游戏，不写入实例。

Packwiz 的 `pack/sync-manifest.json` 已包含 `fml.toml`、Drippy 选项、FancyMenu 选项、布局及资产。分发时还需包含两个 Drippy JAR。升级后应重新核对提供者、布局版本、贴图路径、缩放与进度逻辑。

本机 2026-12-28 的既有 `minecraft/logs/latest.log` 在 15:02:05 记录了 `Loading ImmediateWindowProvider drippy_early_window`，15:03:12 记录了早期渲染结束及后期布局注册。Sodium 0.8.15 此前已有读取 Drippy 窗口字段时的类型警告，当次日志随后仍进入后期加载。本配置不修改驱动规避措施及 Sodium 行为。
