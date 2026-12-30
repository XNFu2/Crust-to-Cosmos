# Crust to Cosmos 启动窗口

适用版本为 Minecraft 1.21.1、NeoForge 21.1.268、FML 4.0.45、Drippy Loading Screen 3.2.1 与 FancyMenu 3.11.2。2026-12-30 日志确认早期提供者启动，中文客户端已观察到加载图局部压暗后的资源层与白条。早期窗口没有额外标题文字，资源层接手后才有[阶段提示](MENU_V4.md)。新版早期画面未另行截图。

## 窗口交接

1. NeoForge 从 `config/fml.toml` 读取 `earlyWindowControl = true` 和 `earlyWindowProvider = "drippy_early_window"`。独立的 Drippy earlywindow JAR 通过 `GraphicsBootstrapper` 与 `ImmediateWindowProvider` 提供早期窗口。默认提供者为 `fmlearlywindow` 时，Drippy 引导器会选择自己的提供者，并保留其他显式选择。
2. `DrippyEarlyWindowProvider` 创建窗口时读取 `config/drippyloadingscreen/options.txt` 中的标题、贴图等。传给窗口的标题为 `Crust to Cosmos`。早期贴图路径以游戏目录为根，使用 `/config/fancymenu/assets/ctc/loading.apng` 和 `/config/fancymenu/assets/ctc/title.png`。背景等比铺满，超出窗口的部分居中裁切。
3. Minecraft 接手窗口时可重新设置标题。早期渲染会延续到 Drippy 接手并注册 `drippy_loading_overlay`。后期布局由 `config/fancymenu/customization/` 提供，窗口标题及图标由 `config/fancymenu/options.txt` 控制。

早期 Drippy 3.2.1 的窗口配置未提供图标键，早期 JAR 未发现 `glfwSetWindowIcon` 调用。FancyMenu 的 `WindowHandler` 在后期可为 GLFW 窗口设置 16×16、32×32 图标。启动器实例、Java 可执行文件和操作系统任务管理器的图标不在这组配置的控制范围内。交接期间可能短暂显示默认标题或图标。

早期与后期共用[同一张动画背景](MENU_V4.md#背景动效)。首帧保留完整原图，动画不包含标题和进度条。早期窗口只有一个背景路径，后期由 FancyMenu 另行指定静态回退图。两个渲染器独立计时。

## 进度与布局

`EarlyWindowLoadingStatus` 读取 FML 的进度计和启动通知。Drippy 的 `EarlyLoadingRenderer.renderBar` 绘制一条内置白色进度条。保持 `early_loading_hide_bar = false`，条宽和条高均为 `-1`，偏移归零，进度贴图和底图路径留空，关闭额外的百分比文字。后期资源重载由同一模组的 `DrippyOverlayScreen` 接手，进度可能重新计数。

按本机 3.2.1 的 `EarlyLoadingLayout.computeBar` 和 `vanillaLogo`，内置条宽为 `2 × floor(min(0.75 × GUI 宽, GUI 高) / 2)`，高 10，水平居中，纵向中心为 `floor(0.8325 × GUI 高)`。这些公式只用于离线核对和预览。1600×900 窗口、缩放 2 时，逻辑尺寸为 800×450。标题 300×84，居中上移 22，进度条左上角为 (175,369)，宽 450。

在 320×240 的逻辑尺寸下，标题下缘为 140，进度条占用纵坐标区间 [194,204)。左下角最多六行启动消息在缩放 1 时可能占用 [176,236)，长消息会压住进度条。因此启用 `early_loading_hide_logger` 隐藏屏幕消息，保留日志文件和原有错误处理。

## 静态复核

在整合包根目录使用 Python 3.11+ 和 Pillow 10.1+。默认只读，返回 0 表示通过，非零表示配置、资产、布局或调用参数存在问题。

```powershell
python -B tools/menu_motion.py --write
python -B tools/ctc_early_loading.py --write
python -B tools/ctc_early_loading.py --staged
python -B tools/ctc_early_loading.py --preview
python -B tools/ctc_early_loading.py
```

- `ctc_early_loading.py --write` 读取现有配置，将选项写入 `outputs/early-v4/config/drippyloadingscreen/options.txt`，并在同一暂存目录下准备背景、静态图和标题。保留后期参数，要求早期布局版本为 2。
- `--staged` 比对预制配置，检查 `outputs/brand-v4/` 的背景、透明标题、尺寸及常见逻辑尺寸下的排版。
- `--preview` 执行预制检查并生成 `outputs/early-v4/early-preview.png`。图片用示例进度标示内置条位置，游戏运行时无需读取预览图。
- 无参数时核对 `minecraft/` 内的配置和贴图。可用 `--game` 指定其他只读游戏目录。工具不启动游戏，不写入实例。

Packwiz 的 `pack/sync-manifest.json` 已包含 `fml.toml`、Drippy 选项、FancyMenu 选项、布局及资产。分发时还需包含两个 Drippy JAR。升级后应重新核对提供者、布局版本、贴图路径、缩放与进度逻辑。

本机 2026-12-28 的既有 `minecraft/logs/latest.log` 在 15:02:05 记录了 `Loading ImmediateWindowProvider drippy_early_window`，15:03:12 记录了早期渲染结束及后期布局注册。Sodium 0.8.15 此前已有读取 Drippy 窗口字段时的类型警告，当次日志随后仍进入后期加载。本配置不修改驱动规避措施及 Sodium 行为。
