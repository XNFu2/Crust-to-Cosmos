# Crust to Cosmos

<img align="right" src="branding/ctc-icon-1024.png" width="128" alt="Crust to Cosmos 标志">

**本项目主要由 AI 完成。** XNFu 负责设计方向、需求、评审和反馈。[gao918929](https://github.com/gao918929) 提供 ChatGPT 6.3 Astra 的使用额度。AI 参与流程推演、编程、任务编排、像素美术与测试。

Minecraft 1.21.1 · NeoForge 21.1.268 · 专家向科技整合包

一块矿样最终能把工厂带到多远？在地面追踪 Immersive Geology 的立体矿脉，架起一条能稳定供应零件的生产线。发射后，把粒子束、轨道站和跨维度物流接进工厂。最后，给矿船配好载荷，把带回的矿物分离、精炼，铸成星海铸造核心。

![从地表到深空](minecraft/config/fancymenu/assets/ctc/main.png)

## 从哪里开始

进入任务书先看欢迎页。置顶的「实用指南」收录工具、供电和商店，其余三组任务依次推进地面工业、发射和深空探索。配方可在 JEI 查询。观察沉浸多方块时，点击带有「无需获取」提示的模型可查搭建图。完成观察仍然需要找到实际结构。

主手拿着[商店](docs/SHOP_ENTRY.md)对空气右击可补购已解锁的零件和工具，按住 Shift 右击可[出售余货](docs/ECONOMY_STORE.md)。对准方块右击仍会放置个人商店。[野外电台](docs/FIELD_EVENTS.md)按世界时间轮换订单。深空的两座独立多方块支持投影和装配工具，详见[配套模组](https://github.com/XNFu2/Crust-to-Cosmos-Companion)。

同一版本的[服务端](docs/PACK_UPDATE.md#服务端安装和更新)有两种安装方式。轻量安装包可安装 NeoForge、下载所需模组并增量更新旧服。完整 ZIP 提供全部模组、配置和脚本，适合已有对应 NeoForge 环境的服主。制作与复查见[发布前手动校验](docs/PACK_UPDATE.md#发布前手动校验)，需要作者侧的 Prism 模组索引和完整模组列表。

## 从源码准备开发实例

这是开发中的源码仓库。这里的游戏配置、脚本和素材可用于复现开发环境。仓库没有捆绑 Minecraft、第三方模组、启动器或存档。更新前请备份自己的存档和配置。

1. 准备独立的 Minecraft 1.21.1 实例，安装 NeoForge 21.1.268。将仓库的 `minecraft/` 作为游戏目录，或完成以下准备后将其中的内容复制到游戏目录。
2. 按 [MODS.md](MODS.md) 的文件版本，从各模组作者的分发渠道取得玩家端依赖，放到 `minecraft/mods/`。从配套仓库构建并放入一份 `crust_to_cosmos-0.5.1.jar`，搭配 Immersive Convergence b126 和 Immersive Technology b1528。列表末尾的开发工具可省略。
3. 在仓库根目录使用 Python 3.11 或更新版本运行下列命令。脚本读取本地 Matter Overdrive 0.9.3 的原表，核对版本和摘要后替换六个掉落物 ID。请在启动前完成这一步，以免原表绕过进度限制。

```sh
python -B tools/prepare_sources.py --write
python -B tools/prepare_sources.py
```

4. 保持 `config/`、`configureddefaults/` 和 `kubejs/` 三个目录的层级。使用单独的测试世界检查加载情况。本版本尚待完整游玩验收，旧存档的多方块和任务迁移需先在副本验证。

## 修改流程与回归

| 内容 | 要修改的原稿 | 只读检查 |
| --- | --- | --- |
| 工业配方 | `tools/industry/`、`minecraft/kubejs/server_scripts/` | `python -B tools/industry_build.py --check --min-active 3000` |
| 任务与章节 | `tools/quests/` 下的 JSON 和生成器 | `python -B tools/quests/campaign.py` |
| 任务对应的工艺 | `tools/quest_route.py` | `python -B tools/quest_route.py --check --summary --minimum 3000` |
| 商店与电台 | `economy_store.js`、`field_events.js` | `node tools/economy_store_check.js` 和 `node tools/field_events_check.js` |

配方核对需要本地模组、Node.js 以及原版客户端 JAR。请将环境变量 `CTC_MINECRAFT_CLIENT_JAR` 设为本机 Minecraft 1.21.1 客户端 JAR 的完整路径。位于 PrismLauncher 标准实例目录时会自动查找对应版本。生成任务时使用 `python -B tools/quests/campaign.py --write`，避免直接修改生成的章节。美术工具另需 Pillow 和 NumPy。Packwiz 的配置白名单在 `pack/sync-manifest.json`。本地调试可选用 [MC Dev Bridge](https://github.com/XNFu2/MC-Dev-Bridge)，玩家无需安装。

## 贡献者

- [XNFu](https://github.com/XNFu2) 负责项目设计、需求、评审和反馈。
- [gao918929](https://github.com/gao918929) 提供 AI 使用额度。

## 许可

本项目自有的代码、任务内容和美术作品采用 [MIT 许可证](LICENSE)。Minecraft、第三方模组、翻译和其他上游素材归各自权利人所有，遵循各自的许可。公开源码省略了本机使用的第三方汉化和由上游文件派生的战利品表。
