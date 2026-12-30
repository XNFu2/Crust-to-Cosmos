# Crust to Cosmos 主菜单与资源加载

适用版本为 Minecraft 1.21.1、NeoForge 21.1.268、FancyMenu 3.11.2、Drippy Loading Screen 3.2.1。2026-12-30 在中文主实例观察了资源加载、主菜单、旅程页和按钮返回。之后调整了旅程文字、章徽与提示音资源路径，只做静态复核。离线预览使用示例进度、替代字体和示意图标。

## 界面和交接

主菜单在左侧安排标题和四排操作，右侧展示冶炼厂、发射架和行星。单人和多人占整行，模组与选项、Realms 与退出各占一行。右上角从左到右依次为 DungeonConfig 白色齿轮、Supplementaries 配置入口、语言和辅助功能。四个按钮均为 20×20，间距 4，距上边和右边各 10 个 GUI 单位。原生按钮仍处理点击、键盘导航、语言、多人权限与不可用提示。主操作有常规、悬停和不可用三套像素描边。保留右下角版权入口，隐藏原版标题、随机标语、左下角品牌段落和 Realms 浮动通知图标。整合包版本在标题与单人游戏之间独立居中显示，Minecraft 版本和 NeoForge 名称仍在操作区下方。

布局沿用玩家 GUI 缩放。主操作区宽 175，左缘取 `round(0.18 × GUI 宽 − 48)`，以纵向中线为锚点。背景保留比例，窄屏会裁掉一部分远景。全局按钮样式、菜单音乐和世界载入逻辑保持原样。逻辑宽高分别至少 390 和 286 时显示 217×274 的深色衬底、放大标题、版本刻线及底部游戏版本。更小的窗口只保留标题、整合包版本、所有操作和版权入口。两枚模组齿轮都处于活动状态时才绘制右上衬底。若其他模组移动了活动齿轮，条件无法检测坐标偏移。

| 阶段 | 实际读取位置 | 范围 |
| --- | --- | --- |
| [早期启动](EARLY_LOADING.md) | `config/fml.toml`、`config/drippyloadingscreen/options.txt` | 独立 earlywindow JAR 绘制背景、标题和内置 FML 阶段进度条 |
| 资源加载与重载 | `config/fancymenu/customization/ctc_resources.txt` | `drippy_loading_overlay` 保留内置进度条，按 `drippy_is_game_startup_loading` 正反条件显示「正在加载资源」或「正在重新加载资源」 |
| 主菜单 | `config/fancymenu/customization/ctc_title.txt` | `title_screen` 的背景、原生控件位置与样式 |
| 旅程一览 | `config/fancymenu/custom_gui_screens.txt`、`customization/ctc_journey.txt` | 自定义页 `ctc_journey`，从标题手动打开，返回父页面 |
| 选择世界与多人 | `config/fancymenu/customization/ctc_select_world_screen.txt`、`ctc_join_multiplayer_screen.txt` | 列表页眉分别使用矿井和发射架，页脚共用细边，保留列表、搜索与按钮 |
| 窗口外观 | `config/fancymenu/options.txt` | 后期标题 Crust to Cosmos，Windows、Linux 使用 16 和 32 像素 PNG，macOS 使用 ICNS |

早期与资源加载共用 `assets/ctc/loading.apng` 和 `title.png`。标题宽高 300×84，居中上移 22。两个阶段各由 Drippy 绘制一条内置白色进度条，宽度随 GUI 尺寸变化。逻辑尺寸 800×450 时，两段的标题和进度条左上角分别为 (250,161) 和 (175,369)，进度条宽高 450×10。阶段切换可能重新计数。窗口图标只在 FancyMenu 接手后设置。

## 标题界面提示音

主菜单采用用户选定的 A 版「原调重制」。[提示音](../minecraft/config/fancymenu/assets/ctc/menu_enter_chime.wav)为 0.55 秒的双声道 WAV，32 kHz、16 位 PCM，Master 音量为 55%。[标题布局](../minecraft/config/fancymenu/customization/ctc_title.txt)用 FancyMenu 3.11.2 的 `ctc-startup-chime` 计时器在首次渲染主菜单时执行 `play_audio`。已移除每次打开都会触发的 `setopenaudio`。

`tick_mode = once_per_session` 按固定实例标识记录播放。单人游戏、多人游戏、选项、断开连接后返回标题、窗口重建和普通资源包重载均沿用这份记录。重新启动游戏后可再次播放。手动完整重载 FancyMenu 本身会发送 `ModReloadEvent` 清空计时器缓存，属于额外的编辑器操作。菜单生成器将主实例的 WAV 一并复制到候选，分发检查核对触发方式、文件摘要、播放路径、音量和声道。实际播放时机和听感待游戏内确认。

## 旅程页与列表

- [旅程素材与文案](../tools/menu_journey.py)读取任务美术的星空画布、三幅横幅和侧栏章徽，生成没有烘焙文字的图片。运行时只读菜单资产目录。新文字由 `custom_locals/zh_cn.json` 和 `en_us.json` 提供，缺少相应语言时回退英文。自定义界面的内置 `title` 留空，避免固定在顶部的标题和布局里的大字重叠。
- `ctc-route` 用 `opengui` 打开旅程页，`ctc-back` 和 `ctc-back-small` 使用 `back_to_last_screen`。页面允许 Esc，不访问存档、服务器或任务数据。常规版要求宽至少 600、高至少 420，横幅 576×84。任一不足即改用 300×52 并省去副标题。通过同一个数字条件的两段比较及反向条件实现。
- [列表生成器](../tools/menu_lists.py)只写滚动列表页眉和页脚的贴图设置。中央留白适配 320 宽度下的原版搜索框，图案在两端。列表宽度变化时允许拉伸，超宽屏的实际形状待体验确认。

## 背景动效

主菜单使用 `main.apng`，启动窗口与资源加载使用 `loading.apng`。两张背景沿用原画的 640×360 像素网格，每轮 34 帧、5.71 秒。星光、塔灯、流星和炉口火星依次出现，标题、版本行、按钮和原生进度条保持独立。早期窗口和资源加载接手时可能从首帧重新播放。

加载背景在合成火星后统一压低炉口亮度，PNG 与动图首帧按像素网格比对。主菜单保留原炉光。白条检测按等比居中铺满计算源图坐标，取每个 GUI 像素中心最近的像素，计算白色与背景的 sRGB 相对亮度对比度。12 种尺寸 × 34 帧最低 6.1309∶1，800×450 下最低 6.4786∶1。内部下限 4.5∶1，仅用于背景回归检查。

FancyMenu 的 `fallback_path` 保留原有同名 PNG。早期 Drippy 只配置一条贴图路径。要改回静态背景，将早期选项和两份布局的背景路径改回对应 PNG。生成器也要同步改回静态配置，避免下次重生成覆盖选择。

## 整合包版本

[pack/pack.toml](../pack/pack.toml) 顶层的 `version` 是唯一来源。[版本工具](../tools/pack_version.py)和[菜单生成器](../tools/menu_v4.py)共用读取与校验逻辑。版本为 `0.3.0-beta` 时，标题下显示 `CTC v0.3.0-beta`。新 Beta 使用 `X.Y.Z-beta`，正式版使用 `X.Y.Z`。版本串最多 20 个 ASCII 字符，不计前缀 `CTC v`。主菜单没有读取配套模组的版本号。

`ctc_title.txt` 中的 `ctc-pack-version` 是不可交互的 `text_v2` 元素，使用 `^^^%n%…%n%^^^` 标记让文字居中。版本行和单人按钮共用水平定位，纵向占用中线以上第 57 至第 45 个 GUI 单位，宽 175，字号倍率 1.0。按 1.21.1 默认 ASCII 位图字符估算，带前缀最长 25 个字符，所需宽度不超过 150。第三方字体和强制 Unicode 显示效果仍需另行确认。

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
- `WindowHandler` 分别处理 PNG 和 ICNS。Drippy 早期路径以游戏目录为根，FancyMenu 布局内的图片路径另带 `[source:local]`。Packwiz 应包含 `fml.toml`、`drippyloadingscreen/options.txt`、`fancymenu/{customizablemenus,options,custom_gui_screens}.txt`、`fancymenu/customization/**` 和 `fancymenu/assets/**`。翻译只放行 `fancymenu/custom_locals/en_us.json` 和 `fancymenu/custom_locals/zh_cn.json`。不分发用户变量、编辑器记录或启动统计。

## 离线生成和复核

在整合包根目录运行，依赖 Python 3.11+、Pillow 和 NumPy。预览用 Windows 微软雅黑。以下命令只写专项 `outputs/` 下的候选，不会把候选安装到游戏中。若保留多批候选，改用未占用的目录名。

```powershell
$out = python -B -c "import sys,pathlib; sys.path.insert(0,'tools'); from ctc_paths import outputs; print(outputs(pathlib.Path.cwd()))"
$art = Join-Path $out 'brand-v4'
$menu = Join-Path $out 'menu-v4'
python -B tools/brand_art.py --out $art --write
python -B tools/menu_motion.py --out $art --write
python -B tools/menu_motion.py --out $art
python -B tools/menu_v4.py --brand $art --stage $menu --write
python -B tools/menu_v4.py --brand $art --stage $menu --staged
python -B tools/check_client_menu.py --game $menu
```

- [美术生成器](../tools/brand_art.py)产出 `outputs/brand-v4/`。 [早期窗口工具](../tools/ctc_early_loading.py)独立生成 Drippy 选项和示意图。
- [动效工具](../tools/menu_motion.py)指定 `--out` 时从候选目录读取 PNG、在同目录写入或核对 APNG。无参数逐帧核对已安装动效。
- [菜单生成器](../tools/menu_v4.py)将 58 份配置和资产写到候选的 `config/fancymenu/`。可查看标题、资源、旅程三页的 `*-preview.png` 与 `*-small.png`，还有 `journey-en.png` 和 `reload-preview.png`。候选需同时提供两份动图及静态回退图。
- `--staged` 核对文件、图片引用、JAR 标识、列表装饰与三页各 30 种尺寸，覆盖两组阈值的前后一个单位。额外检查加载文字互斥、缺任一齿轮、原生进度条和可点击区域。非交互装饰允许与文字重叠。无参数核对主实例。
- [分发检查](../tools/check_client_menu.py)无参数核对主实例和 Packwiz 镜像，包含上述 58 份及 Drippy 选项。加 `--game` 检查候选，跳过镜像比对。加 `--archive <客户端 ZIP>` 比对已有客户端的 `overrides/config/` 门面子树。检查五份布局、入口和两种返回动作、翻译键、静态引用、Git 与分发白名单。返回 0 表示通过，1 表示差异，2 表示参数或输入错误。
- 工具不验证运行时资源加载顺序、菜单间转场、实际字宽、渲染器兼容或原生控件交互。极小窗口、强制 Unicode 和其他模组修改过的菜单可能与示意图有差异。

## 回退

更换前保留主实例和镜像的原文件、摘要及新增清单。退出游戏后按批次还原，遇到后续改动先核对差异。旅程入口、注册、页面、文字与素材有相互引用，恢复旧版应按同一批配置执行，避免只移除页面或语言文件。加载图按 PNG、APNG 和生成逻辑共同还原。分发白名单只撤回相应条目，保留其他工作。已有版本和配套 JAR 不随门面回退。
