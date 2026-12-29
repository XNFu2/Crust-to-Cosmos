# Crust to Cosmos 主菜单与资源加载

适用版本为 Minecraft 1.21.1、NeoForge 21.1.268、FancyMenu 3.11.2、Drippy Loading Screen 3.2.1。2026-12-28 按本地 JAR、NeoForge 源码补丁和配置做静态核对。离线预览使用示例进度、替代字体和示意图标，未启动游戏。

## 界面和交接

主菜单在左侧安排标题和四排操作，右侧展示冶炼厂、发射架和行星。单人和多人占整行，模组与选项、Realms 与退出各占一行。右上角从左到右依次为 DungeonConfig 白色齿轮、Supplementaries 配置入口、语言和辅助功能。四个按钮均为 20×20，间距 4，距上边和右边各 10 个 GUI 单位。原生按钮仍处理点击、键盘导航、语言、多人权限与不可用提示。主操作有常规、悬停和不可用三套像素描边。保留右下角版权入口，隐藏原版标题、随机标语、左下角品牌段落和 Realms 浮动通知图标。整合包版本在标题与单人游戏之间独立居中显示，Minecraft 版本和 NeoForge 名称仍在操作区下方。

布局沿用玩家 GUI 缩放。主操作区宽 175，左缘取 `round(0.18 × GUI 宽 − 48)`，以纵向中线为锚点。背景保留比例，窄屏会裁掉一部分远景。全局按钮样式、菜单音乐和世界载入逻辑保持原样，标题布局另有一次打开提示音。

| 阶段 | 实际读取位置 | 范围 |
| --- | --- | --- |
| [早期启动](EARLY_LOADING.md) | `config/fml.toml`、`config/drippyloadingscreen/options.txt` | 独立 earlywindow JAR 绘制背景、标题和内置 FML 阶段进度条 |
| 资源加载与重载 | `config/fancymenu/customization/ctc_resources.txt` | `drippy_loading_overlay` 自定义背景和标题，保留内置进度条 |
| 主菜单 | `config/fancymenu/customization/ctc_title.txt` | `title_screen` 的背景、原生控件位置与样式 |
| 窗口外观 | `config/fancymenu/options.txt` | 后期标题 Crust to Cosmos，Windows、Linux 使用 16 和 32 像素 PNG，macOS 使用 ICNS |

早期与资源加载共用 `assets/ctc/loading.apng` 和 `title.png`。标题宽高 300×84，居中上移 22。两个阶段各由 Drippy 绘制一条内置白色进度条，宽度随 GUI 尺寸变化。逻辑尺寸 800×450 时，两段的标题和进度条左上角分别为 (250,161) 和 (175,369)，进度条宽高 450×10。阶段切换可能重新计数。窗口图标只在 FancyMenu 接手后设置。

## 标题界面提示音

主菜单布局使用 FancyMenu 的屏幕打开音频设置，在 `title_screen` 初始化完成后播放原版 `minecraft:block/note_block/pling.ogg`，音量为 75%，声道为 Master。资源来自 Minecraft 内置资源，不增加随包音频文件，也不修改配套模组。

这项设置只覆盖标题界面打开时机。早期 Drippy 窗口和资源加载覆盖层不播放该提示音。`tools/menu_v4.py` 会生成并校验这段布局配置。静态工具不能证明实际听感，仍需在一次冷启动中确认声音可听见且没有重复播放。

## 背景动效

主菜单使用 `main.apng`，启动窗口与资源加载使用 `loading.apng`。两张背景沿用原画的 640×360 像素网格，每轮 34 帧、5.71 秒。星光、塔灯、流星和炉口火星依次出现，标题、版本行、按钮和原生进度条保持独立。早期窗口和资源加载接手时可能从首帧重新播放。

FancyMenu 的 `fallback_path` 保留原有同名 PNG。早期 Drippy 只配置一条贴图路径。要改回静态背景，将早期选项和两份布局的背景路径改回对应 PNG。生成器也要同步改回静态配置，避免下次重生成覆盖选择。

## 整合包版本

[pack/pack.toml](../pack/pack.toml) 顶层的 `version` 是唯一来源。[版本工具](../tools/pack_version.py)和[菜单生成器](../tools/menu_v4.py)共用读取与校验逻辑。版本为 `0.1.0` 时，标题下显示 `CTC v0.1.0`。正式版和预发布版均支持，例如 `1.2.3` 和 `1.2.3-rc.1`。版本串最多 20 个 ASCII 字符，不计前缀 `CTC v`。主菜单没有读取配套模组的版本号。

`ctc_title.txt` 中的 `ctc-pack-version` 是不可交互的 `text_v2` 元素，使用 `^^^%n%…%n%^^^` 标记让文字居中。版本行与标题、单人按钮共用水平定位，纵向占用中线以上第 44 至第 32 个 GUI 单位，宽 175，字号倍率 1.0。按 1.21.1 默认 ASCII 位图字符估算，带前缀最长 25 个字符，所需宽度不超过 150。第三方字体和强制 Unicode 显示效果仍需另行确认。

在整合包根目录运行以下命令，第一条只核对版本是否一致，第二条检查已安装布局并将常规与最小窗口示意图写入 `outputs/pack-version/title-preview.png` 和 `title-small.png`。单独变更版本使用版本工具，保留既有按钮和美术素材。

```powershell
python -B tools/pack_version.py
python -B tools/menu_v4.py --preview-title
```

## 本地核对依据

开始时本实例的 `fancymenu/assets` 和 `customization` 均为空，`customizablemenus.txt` 只登记了 Drippy，`options.txt` 显示编辑浮层且未设图标。生成器保留无关选项，补登记 `net.minecraft.client.gui.screens.TitleScreen` 并保留 `de.keksuccino.drippyloadingscreen.customization.DrippyOverlayScreen`，打开整合包模式、关闭编辑浮层。旧实例的同版本布局只用于核对配置语法和原生控件标识。

- FancyMenu 的 `TitleScreenWidgetIdentificationContext` 把 `menu.singleplayer` 等翻译键映射到 `mc_titlescreen_*_button`，把 `fml.menu.mods` 映射到 `titlescreen_mods_button`。`WidgetIdentifierMigration.CURRENT_REVISION` 为 2。`VanillaWidgetElementBuilder` 继承按钮的背景属性，`MixinTitleScreen` 提供原版标题等控件标识。
- `ScreenWidgetDiscoverer` 在 1000×1000 逻辑屏幕上拼接横纵坐标形成数字标识。Almanac 1.26.11.1 内嵌的 DungeonConfig 同版本 `TitleScreenMixin` 在单人游戏按钮 (400,282) 右侧留 4 格添加白色齿轮，对应 `604282`。玩家提供的 1600×900、GUI 缩放 2 截图中，原位置 (504,144) 的图标缩回 20×20 后与 `dungeonconfig:config_button` 贴图逐像素相同。新布局将此控件锚定到右上角，偏移 (−102,10)，此尺寸下位于 (698,10)。
- NeoForge 的 `TitleScreen.java.patch` 使模组按钮位于 (400,354)，宽 200。Supplementaries 4.1.8 的 `ConfigButton.findFreeSpotNextTo` 首选其右侧 4 格，默认为 (604,354)，对应 `604354`。两枚齿轮均沿用模组自己的贴图和点击处理。用户若改过配置偏移或关闭按钮，或其他模组先占用该位置，右上角的齿轮可能移动或缺席。
- `DrippyOverlayScreen` 提供 `mojang_logo` 与 `progress_bar` 原生控件，后期布局只隐藏前者。`buildProgressBarWidget` 使用窗口的 GUI 缩放尺寸，加载期间通过 `getCurrentProgressDrippy` 获取进度。布局不再指定进度条的位置、贴图、外框和报数。早期内置条采用相同的尺寸规则，详情见[启动窗口](EARLY_LOADING.md)。
- `WindowHandler` 分别处理 PNG 和 ICNS。Drippy 早期路径以游戏目录为根，FancyMenu 布局内的图片路径另带 `[source:local]`。Packwiz 应包含 `fml.toml`、`drippyloadingscreen/options.txt`、`fancymenu/{customizablemenus,options}.txt`、`fancymenu/customization/**` 和 `fancymenu/assets/**`。无需分发用户变量、布局编辑器状态或启动统计。

## 离线生成和复核

在整合包根目录运行，依赖 Python 3.11+、Pillow 和 NumPy。预览用 Windows 微软雅黑。仅带写入选项的命令会生成文件，目标始终为 `outputs/` 下的独立目录。

```powershell
python -B tools/brand_art.py --write
python -B tools/menu_motion.py --write
python -B tools/ctc_early_loading.py --write
python -B tools/ctc_early_loading.py --preview
python -B tools/menu_v4.py --write
python -B tools/menu_v4.py --staged
```

- [美术生成器](../tools/brand_art.py)产出 `outputs/brand-v4/`。 [早期窗口工具](../tools/ctc_early_loading.py)独立生成 Drippy 选项和示意图。
- [动效工具](../tools/menu_motion.py)读取 `minecraft/config/fancymenu/assets/ctc/` 的两张正式 PNG，带 `--write` 只更新 `outputs/brand-v4/` 的两张 APNG，无参数逐帧核对已安装动效。如果更换了画稿，先确保静态图与暂存稿对应，再生成动画。
- [菜单生成器](../tools/menu_v4.py)将 30 份配置或资产写到 `outputs/menu-v4/config/fancymenu/`。同级预览目录 `outputs/menu-v4/` 里的 `title-preview.png`、`loading-preview.png` 为 800×450 逻辑尺寸，`title-small.png`、`loading-small.png` 为 320×240，主菜单小图展示单人按钮悬停。
- `--staged` 检查生成结果与预制文件、图片引用、JAR 标识和两份布局各 12 种尺寸的元素边界及相交情况。离线工具按内置条尺寸检查标题重叠，并拒绝加载布局再次覆盖进度条。无参数检查 `minecraft/config/fancymenu/` 中的配置和图片，以已安装的品牌素材为输入。返回 0 表示静态核对通过。
- 工具不验证运行时资源加载顺序、菜单间转场、实际字宽、渲染器兼容或原生控件交互。极小窗口、强制 Unicode 和其他模组修改过的菜单可能与示意图有差异。
