# Crust to Cosmos 主菜单与资源加载

适用版本为 Minecraft 1.21.1、NeoForge 21.1.268、FancyMenu 3.11.2、Drippy Loading Screen 3.2.1。2026-12-28 按本地 JAR、NeoForge 源码补丁和配置做静态核对。离线预览使用示例进度、替代字体和示意图标，未启动游戏。

## 界面和交接

主菜单在左侧安排标题和四排操作，右侧展示冶炼厂、发射架和行星。单人和多人占整行，模组与选项、Realms 与退出各占一行。右上角保留 Supplementaries 的配置入口、语言和辅助功能。原生按钮仍处理点击、键盘导航、语言、多人权限与不可用提示。主操作有常规、悬停和不可用三套像素描边。保留右下角版权入口，隐藏原版标题、随机标语、左下角品牌段落和 Realms 浮动通知图标。版本简写置于操作区下方。

布局沿用玩家 GUI 缩放。主操作区宽 175，左缘取 `round(0.18 × GUI 宽 − 48)`，以纵向中线为锚点。背景保留比例，窄屏会裁掉一部分远景。没有改动全局按钮样式、菜单音乐、世界载入或资源包。

| 阶段 | 实际读取位置 | 范围 |
| --- | --- | --- |
| [早期启动](EARLY_LOADING.md) | `config/fml.toml`、`config/drippyloadingscreen/options.txt` | 独立 earlywindow JAR 绘制启动消息、标题和 FML 阶段进度 |
| 资源加载与重载 | `config/fancymenu/customization/ctc_resources.txt` | `drippy_loading_overlay` 的标题与进度条，显示“正在加载资源”和实时报数 |
| 主菜单 | `config/fancymenu/customization/ctc_title.txt` | `title_screen` 的背景、原生控件位置与样式 |
| 窗口外观 | `config/fancymenu/options.txt` | 后期标题 Crust to Cosmos，Windows、Linux 使用 16 和 32 像素 PNG，macOS 使用 ICNS |

早期与资源加载共用 `assets/ctc/loading.png` 和 `title.png`。标题宽高 300×84，居中上移 22。进度框宽高 244×8，中心纵坐标为 `floor(0.8325 × GUI 高) − 43`，填充内缩 2。逻辑尺寸 800×450 时，两段的标题和进度框左上角分别为 (250,161) 和 (278,327)。早期使用 Drippy 的 `{progress}`，后期条形与中文说明读取同一个 `game_loading_progress`。阶段切换可能重新计数。窗口图标只在 FancyMenu 接手后设置。

## 本地核对依据

开始时本实例的 `fancymenu/assets` 和 `customization` 均为空，`customizablemenus.txt` 只登记了 Drippy，`options.txt` 显示编辑浮层且未设图标。生成器保留无关选项，补登记 `net.minecraft.client.gui.screens.TitleScreen` 并保留 `de.keksuccino.drippyloadingscreen.customization.DrippyOverlayScreen`，打开整合包模式、关闭编辑浮层。旧实例的同版本布局只用于核对配置语法和原生控件标识。

- FancyMenu 的 `TitleScreenWidgetIdentificationContext` 把 `menu.singleplayer` 等翻译键映射到 `mc_titlescreen_*_button`，把 `fml.menu.mods` 映射到 `titlescreen_mods_button`。`WidgetIdentifierMigration.CURRENT_REVISION` 为 2。`VanillaWidgetElementBuilder` 继承按钮的背景属性，`MixinTitleScreen` 提供原版标题等控件标识。
- `ScreenWidgetDiscoverer` 在 1000×1000 逻辑屏幕上拼接横纵坐标形成数字标识。NeoForge 的 `TitleScreen.java.patch` 使模组按钮位于 (400,354)，宽 200。Supplementaries 4.1.8 的 `ConfigButton.findFreeSpotNextTo` 首选其右侧 4 格，默认为 (604,354)，对应 `604354`。用户若改过配置偏移或关闭按钮，或其他模组先占用该位置，右上角的齿轮可能移动或缺席。
- `DrippyOverlayScreen` 提供 `mojang_logo` 与 `progress_bar` 原生控件，后期布局隐藏二者。`GameLoadingProgressPercentPlaceholder` 提供资源进度。`ProgressBarElementBuilder` 使用 `direction = right` 和 `value_mode = percentage`。`CalculatorPlaceholder` 在 `decimal=false` 时取最近整数，进度框的公式额外减去 0.5 来对齐早期向下取整。
- `WindowHandler` 分别处理 PNG 和 ICNS。Drippy 早期路径以游戏目录为根，FancyMenu 布局内的图片路径另带 `[source:local]`。Packwiz 应包含 `fml.toml`、`drippyloadingscreen/options.txt`、`fancymenu/{customizablemenus,options}.txt`、`fancymenu/customization/**` 和 `fancymenu/assets/**`。无需分发用户变量、布局编辑器状态或启动统计。

## 离线生成和复核

在整合包根目录运行，依赖 Python 3.11+、Pillow 和 NumPy。预览用 Windows 微软雅黑。仅带写入选项的命令会生成文件，目标始终为 `outputs/` 下的独立目录。

```powershell
python -B tools/brand_art.py --write
python -B tools/ctc_early_loading.py --write
python -B tools/ctc_early_loading.py --preview
python -B tools/menu_v4.py --write
python -B tools/menu_v4.py --staged
```

- [美术生成器](../tools/brand_art.py)产出 `outputs/brand-v4/`。 [早期窗口工具](../tools/ctc_early_loading.py)独立生成 Drippy 选项和示意图。
- [菜单生成器](../tools/menu_v4.py)将 29 份配置或资产写到 `outputs/menu-v4/config/fancymenu/`。同级预览目录 `outputs/menu-v4/` 里的 `title-preview.png`、`loading-preview.png` 为 800×450 逻辑尺寸，`title-small.png`、`loading-small.png` 为 320×240，主菜单小图展示单人按钮悬停。
- `--staged` 检查生成结果与预制文件、图片引用、JAR 标识和两份布局各 12 种尺寸的元素边界及相交情况。进度填充与外框允许嵌套。无参数检查 `minecraft/config/fancymenu/` 中的配置和图片，以已安装的品牌素材为输入。返回 0 表示静态核对通过。
- 工具不验证运行时资源加载顺序、菜单间转场、实际字宽、渲染器兼容或原生控件交互。极小窗口、强制 Unicode 和其他模组修改过的菜单可能与示意图有差异。
