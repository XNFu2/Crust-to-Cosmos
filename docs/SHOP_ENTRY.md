# 从物品栏打开商城

打开物品栏，在 FTB 侧栏找红白条纹雨棚的 ![商城图标](../minecraft/kubejs/assets/ctc_shop/textures/icons/shop.png) **商城**。侧栏默认在左上角。新装时商城排在任务书之后，已有布局以玩家的侧栏设置为准。金币图标打开的是「FTB 经济设置」。

| 操作 | 用途 | 聊天栏命令 |
| --- | --- | --- |
| 左键点击商城 | 打开工厂补给 | `/shop` |
| 按住 Shift 再左键点击商城 | 打开物资收购 | `/shop sell` |
| 悬停查看命令 | 打开 ME 无限元件商店 | `/shop cells` |
| 按住 Shift 悬停查看命令 | 查询余额 | `/ftbeconomy balance` |

前两项只打开商店。后两项需要在聊天栏输入命令。商品和交易方式见[商店说明](ECONOMY_STORE.md)。

## 调整位置或找回按钮

- 右键点击任意侧栏按钮进入编辑模式，把商城拖到想要的格子，再次右键退出。
- 如果曾隐藏商城，进入编辑模式，点「+」，把「商城」拖回侧栏。
- 要移动整组按钮，打开 FTB Library 客户端设置，调整侧栏位置。若整个侧栏都看不到，可用 `/ftblibrary clientconfig` 检查是否已启用侧栏。

## 维护与静态检查

FTB Library `2101.1.41` 从客户端资源读取[按钮定义](../minecraft/kubejs/assets/ctc_shop/sidebar_buttons/shop.json)。保留按钮 ID `ctc_shop:shop`，让 FTB 继续使用玩家保存的位置和启用状态。初始排序值为任务书 575、商城 580、区块地图 600。FTB 会按可见按钮整理网格，实际行列随个人布局和权限变化。

图标与中英文文本在 [ctc_shop](../minecraft/kubejs/assets/ctc_shop/) 下，由 Packwiz 现有的 `kubejs/` 同步规则分发。无需分发或覆盖 `ftblibrary-client.snbt`。更新时需让客户端加载新资源，服务端也需载入对应的[商店命令](../minecraft/kubejs/server_scripts/economy_store.js)。

在整合包根目录运行 `python -B tools/shop_entry.py`。脚本需要 Pillow 和本地 FTB Quests、FTB Chunks JAR，检查默认排序、点击命令、语言键和图标像素。加 `--write` 仅重新生成商城图标。退出码 0 表示静态检查通过，不代表游戏内已完成点击或交易验证。
