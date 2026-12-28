# 任务书章节侧栏

欢迎章保持在分组外。**实用指南**置于分组列表顶部，薄荷绿色加号下依次是「商店与野外电台」「实用工具与行装」「全厂供电图」，共 68 项任务。首章的「随身携带商店」介绍[商店合成与手持操作](SHOP_ENTRY.md)。其后依次是地面、发射、深空三个时代，分别用青蓝、暖金、紫色及罗马数字区分。

侧栏由深蓝星空底图、选中行渐变、彩色分组名和每章独立的像素图标组成。章名保留 FTB Quests 的进度颜色。[atlas.py](../tools/quests/atlas.py) 的 `GROUP_ORDER` 决定分组顺序，生成结果见 [chapter_groups.snbt](../minecraft/config/ftbquests/quests/chapter_groups.snbt)。

## 维护

在实例根目录运行，需 Python 和 Pillow。第一条只检查素材，第二条同时核对已生成的任务书。缺失、不同步或引用错误时返回非零退出码。

```powershell
python -B tools/quests/sidebar.py
python -B tools/quests/sidebar.py --check-book
```

修改 `tools/quests/sidebar.py` 的 `GLYPHS`、`COLORS` 或 `panel()` 后，用以下命令重绘。指定 `--root outputs/sidebar-v4` 可把游戏资源改写到预览目录。预览专用的字体可用 `--font` 指定。

```powershell
python -B tools/quests/sidebar.py --write --preview outputs/sidebar-v4/preview.png
```

- `minecraft/kubejs/assets/ftbquests/ftb_quests_theme.txt` 只覆盖章节面板背景及两端选中行渐变色。保留模组提供的其他主题属性。
- `minecraft/kubejs/assets/crust_to_cosmos/textures/quests/sidebar/` 存放全书共用的 `panel.png` 和按 `atlas.PAGES` 中章节键命名的 PNG。图标在 12×12 像素内绘制，区域留一行给下边缘阴影。增加章节时需补同名图案。
- `tools/quests/campaign.py` 统一生成四组标题及各章的图标物品。保留章图标的物品 ID，附加 `"ftbquests:icon": "crust_to_cosmos:textures/quests/sidebar/<key>.png"` 组件。全厂供电图随实用组配色，章节键仍为 `energy_map`。章节 ID 和旧文件名由任务书生成器维护。

## 本版本支持范围

依据实例中的 FTB Quests 2101.1.42、FTB Library 2101.1.41 和 Quest Enhance 3.21 静态核对。

| 位置 | 入口与约束 |
| --- | --- |
| 主题 | `ThemeLoader.loadTheme` 从 `ftbquests:ftb_quests_theme.txt` 的资源栈读取主题。`ChapterPanel.drawBackground` 使用 `chapter_panel_background`，面板按窗口高度和标题宽度伸缩，所以底图未画固定行分隔线。 |
| 章节按钮 | `ChapterPanel$ChapterButton.draw` 在 14 高的行内画 12×12 图标，分组内额外缩进 7。可设 `selected_chapter_highlight_1` 和 `selected_chapter_highlight_2`。灰色选框、悬停覆盖色和状态标记由原按钮绘制。 |
| 图标 | `QuestObjectBase.getIcon` 调用 `CustomIconItem.getIcon`。后者先由 `getCustomComponent` 取物品上的 `ModDataComponents.CUSTOM_ICON`，注册名为 `ftbquests:icon`，值为资源位置。 |
| 分组按钮 | `ChapterPanel$ChapterGroupButton.draw` 在 18 高的行内画折叠箭头和标题。标题经 `TextUtils.parseRawText` 与 `TextComponentParser` 解析 `&#RRGGBB`。分组行本身没有独立章徽绘制位。 |
| 扩展背景 | `ChapterSidebarBackground` 按 `BaseQuestFile` 存储 `quest_enhance_chapter_sidebar_background`，`ChapterPanelMixin` 在面板上画整张图。当前只使用 FTB Quests 主题，避免两个来源叠画。 |

离线图按单组展开模拟，字体、顶栏原物品和进度色仅供参考。窗口缩放、资源包叠加和游戏内实际显示效果未实测。渲染工具不写客户端偏好、分组折叠状态、任务进度或存档。
