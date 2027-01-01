# Crust to Cosmos

[English](README.md) | 简体中文

<img align="right" src="branding/ctc-icon-1024.png" width="128" alt="Crust to Cosmos 标志">

> [!WARNING]
> **当前项目状态声明**
>
> - **全程由 AI 开发**：本整合包从流程推演、配方与任务编排、配套模组编程、像素美术到自动化检查，**全程由 AI 开发完成**。[XNFu](https://github.com/XNFu2) 负责提出方向与需求、审阅改动与提供反馈，[gao918929](https://github.com/gao918929) 提供 ChatGPT 6.3 Astra 使用额度支持。
> - **暂无人实际游玩**：**目前暂无人进行游戏内实际游玩。** 现有版本仅完成静态校验、离线流程推演及局部启动与功能测试，尚未经过真实生存流程的完整游玩与平衡检验，实际体验中可能存在流程卡点、数值失衡、文本疏漏或兼容问题。欢迎尝鲜与反馈，游玩或升级前请务必备份存档。

Minecraft 1.21.1 · NeoForge 21.1.268 · 专家向科技整合包 · [CurseForge](https://www.curseforge.com/minecraft/modpacks/crust-to-cosmos) · [服务端安装器（GitHub Releases）](https://github.com/XNFu2/Crust-to-Cosmos/releases/latest)

一块矿样最终能把工厂带到多远？在地面追踪 Immersive Geology 的立体矿脉，架起一条能稳定供应零件的生产线。发射后，把粒子束、轨道站和跨维度物流接进工厂。最后，给矿船配好载荷，把带回的矿物分离、精炼，铸成星海铸造核心。

![从地表到深空](minecraft/config/fancymenu/assets/ctc/main.png)

## 从哪里开始

进入任务书先看欢迎页。置顶的「实用指南」收录工具、供电和商店，其余三组任务依次推进地面工业、发射和深空探索。配方可在 JEI 查询。观察沉浸多方块时，点击带有「无需获取」提示的模型可查搭建图。完成观察仍然需要找到实际结构。

自 `0.3.1-beta` 起，任务书与界面完整支持**英文**与**简体中文**本地化。`0.3.2-beta` 使用配套模组 `0.6.9`：生存模式挖沙砾有 25% 的概率额外掉落 2 片燧石碎片。备好 4 片碎片和 3 根木棍，即可在背包内做出第一把斧和镐。五种燧石工具都有 131 点耐久，每片碎片可修复 48 点。任务图可按住 Ctrl 滚动滚轮缩放。本版改动见[更新日志](changelog/0.3.2-beta.md)。

[任务奖励](docs/QUEST_ECONOMY.md)会随已完成的工序逐步开放，从铁工具、钢锭到电路板和处理器。深空阶段可以在[龙之研究聚合装置](docs/DRACONIC_EVOLUTION.md)批量制作双足飞龙核心。末章的 MekMM 复制机可用实物样品和化学 UU 补充 15 种零件与材料。

升级旧实例前请备份存档，先在副本中处理 Flint Tools - Reworked 和 Survivalist Essentials 的旧物品。开发版已移除这两个模组，旧物品不会自动转换。已有村民的报价可能保留，新研究员的四级交易移除了压印模板。请按任务指引从 AE2 陨石获取首套模板。

主手拿着[商店](docs/SHOP_ENTRY.md)对空气右击可补购已解锁的零件和工具，按住 Shift 右击可[出售余货](docs/ECONOMY_STORE.md)。对准方块右击仍会放置个人商店。[野外电台](docs/FIELD_EVENTS.md)按世界时间轮换订单。深空的两座独立多方块支持投影和装配工具，详见[配套模组](https://github.com/XNFu2/Crust-to-Cosmos-Companion)。

安装和更新[服务端](docs/PACK_UPDATE.md#服务端安装和更新)请从 [GitHub Releases](https://github.com/XNFu2/Crust-to-Cosmos/releases/latest) 下载 Windows 或 Linux x64 对应的独立安装器。程序使用英文终端行输入。服主自行提供 Java 21+，重复运行同一程序即可检查所选来源。仍可使用轻量 ZIP 脚本或在已有对应 NeoForge 环境中使用完整 ZIP。制作与复查见[发布前手动校验](docs/PACK_UPDATE.md#发布前手动校验)，需要作者侧的 Prism 模组索引和完整模组列表。

## 从源码准备开发实例

这是开发中的源码仓库。这里的游戏配置、脚本和素材可用于复现开发环境。仓库没有捆绑 Minecraft、第三方模组、启动器或存档。更新前请备份自己的存档和配置。

1. 准备独立的 Minecraft 1.21.1 实例，安装 NeoForge 21.1.268。将仓库的 `minecraft/` 作为游戏目录，或完成以下准备后将其中的内容复制到游戏目录。
2. 按 [MODS.md](MODS.md) 的文件版本，从各模组作者的分发渠道取得玩家端依赖，放到 `minecraft/mods/`。从配套仓库构建并放入一份 `crust_to_cosmos-0.6.9.jar`，搭配 Immersive Convergence b126 和 Immersive Technology b1528。列表末尾的开发工具可省略。

   配套的多方块兼容补丁只适配 Brandon’s Core `3.2.1.309`。更新该库前请复查它是否仍会把沉浸系列的定义当成龙之研究的结构读取。上游已修复时移除补丁及版本锁，否则复核方法签名和数据格式。可运行 `python -X utf8 -B tools/startup_compat_check.py` 检查当前锁和数据覆盖。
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
| [奖励表](docs/QUEST_SUPPLIES.md) | `tools/quests/supplies.py` 和 `rewards.py` | `python -B tools/quests/rewards.py --check-report` |
| 龙之研究 | `minecraft/kubejs/server_scripts/recipe/deep/draconic_evolution.js` | `python -B tools/draconic_evolution_check.py` |
| 任务对应的工艺 | `tools/quest_route.py` | `python -B tools/quest_route.py --check --summary --minimum 3000` |
| 商店与电台 | `economy_store.js`、`field_events.js` | `node tools/economy_store_check.js` 和 `node tools/field_events_check.js` |

配方核对需要本地模组、Node.js 以及原版客户端 JAR。请将环境变量 `CTC_MINECRAFT_CLIENT_JAR` 设为本机 Minecraft 1.21.1 客户端 JAR 的完整路径。位于 PrismLauncher 标准实例目录时会自动查找对应版本。生成任务时使用 `python -B tools/quests/campaign.py --write`，避免直接修改生成的章节。美术工具另需 Pillow 和 NumPy。Packwiz 的配置白名单在 `pack/sync-manifest.json`。本地调试可选用 [MC Dev Bridge](https://github.com/XNFu2/MC-Dev-Bridge)，玩家无需安装。

## 贡献者

- [XNFu](https://github.com/XNFu2) 负责项目设计、需求、评审和反馈。
- [gao918929](https://github.com/gao918929) 提供 ChatGPT 6.3 Astra 使用额度支持。

## 许可

本项目自有的代码、任务内容和美术作品采用 [MIT 许可证](LICENSE)。Minecraft、第三方模组、翻译和其他上游素材归各自权利人所有，遵循各自的许可。公开源码省略了本机使用的第三方汉化和由上游文件派生的战利品表。
