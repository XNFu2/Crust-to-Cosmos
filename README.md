# Crust to Cosmos

English | [简体中文](README.zh-CN.md)

<img align="right" src="branding/ctc-icon-1024.png" width="128" alt="Crust to Cosmos logo">

> [!WARNING]
> **Project Status Notice**
>
> - **100% AI-Developed**: From progression design, recipe and quest engineering, and companion mod programming to pixel art and automated verification, this modpack is **developed end-to-end by AI**. [XNFu](https://github.com/XNFu2) directs design, requirements, review, and feedback, and [gao918929](https://github.com/gao918929) provides ChatGPT 6.3 Astra usage quota support.
> - **Not Yet Playtested In-Game**: **No one has actually played through this modpack in-game yet.** Current builds have only undergone static verification, offline progression simulation, and isolated launch and feature checks—not a full survival playthrough or long-term balance test. Expect potential progression bottlenecks, balance issues, text rough edges, or compatibility quirks. Always back up your world before playing or updating.

Minecraft 1.21.1 · NeoForge 21.1.268 · Expert Tech Modpack · [CurseForge](https://www.curseforge.com/minecraft/modpacks/crust-to-cosmos) · [Server Installer (GitHub Releases)](https://github.com/XNFu2/Crust-to-Cosmos/releases/latest)

How far can a single ore sample take a factory? On the ground, trace Immersive Geology's 3D physical ore veins and build a production line that reliably supplies parts. After launch, integrate particle beams, orbital stations, and cross-dimensional logistics into your factory. Finally, outfit your mining rockets with custom payloads, separate and refine the ores they bring back, and forge the Stellar Foundry Core.

![From Surface to Deep Space](minecraft/config/fancymenu/assets/ctc/main.png)

## Where to Start

Open the quest book and begin on the welcome page. The pinned Utility Guide covers tools, power, and the shop, while the remaining three progression groups lead through ground industry, launch and orbit, and deep-space exploration. Look up custom recipes in JEI. When observing Immersive multiblocks, click models marked as not required to obtain to preview their build layout—completing the observation task still requires locating the actual structure.

Starting with `0.3.1-beta`, the quest book and UI include full **English** and **Simplified Chinese** localization. `0.3.2-beta` uses companion mod `0.6.9`: mining gravel in survival has a 25% chance to drop 2 extra flint shards. With 4 shards and 3 sticks, you can craft your first axe and pickaxe directly in your inventory. All five flint tools have 131 durability, and each shard restores 48 durability. Hold `Ctrl` and scroll the mouse wheel to zoom the quest graph. See the [changelog](changelog/0.3.2-beta.md) for changes in this version.

[Quest rewards](docs/QUEST_ECONOMY.md) unlock progressively as you complete milestones—from iron tools and steel ingots to circuit boards and processors. In deep space, batch-craft Wyvern Cores with the [Draconic Evolution fusion setup](docs/DRACONIC_EVOLUTION.md). In the final chapter, the MekMM Replicator can duplicate 15 parts and materials using physical samples and chemical UU.

Back up your save before upgrading an existing instance, and deal with legacy items from Flint Tools - Reworked and Survivalist Essentials on a copy first. Both mods have been removed and old items do not convert automatically. Existing villager trades may persist, while newly generated Researcher villagers no longer sell inscriber presses at level 4—follow the quest guide to obtain your first set of presses from AE2 meteorites.

Hold the [Shop](docs/SHOP_ENTRY.md) in your main hand and right-click air to buy unlocked parts and tools; Shift-right-click to [sell surplus items](docs/ECONOMY_STORE.md). Right-clicking a block still places the personal shop. The [Field Radio](docs/FIELD_EVENTS.md) rotates orders on world time. The two standalone deep-space multiblocks support in-world projections and an assembly tool; see [Crust to Cosmos Companion](https://github.com/XNFu2/Crust-to-Cosmos-Companion) for details.

For installing and updating a [dedicated server](docs/PACK_UPDATE.md#服务端安装和更新), download the standalone Windows or Linux x64 installer from [GitHub Releases](https://github.com/XNFu2/Crust-to-Cosmos/releases/latest). The installer uses English line-based terminal prompts and requires 64-bit Java 21+; re-run the same executable anytime to check for updates. Lightweight ZIP scripts and full server ZIPs (for an existing matching NeoForge environment) remain available as fallbacks. See [pre-release manual checks](docs/PACK_UPDATE.md#发布前手动校验) for building and auditing releases (requires the author-side Prism mod index and full mod list).

## Preparing a Dev Instance from Source

This is an active development source repository. The configs, scripts, and assets here can be used to reproduce the development environment. Minecraft, third-party mods, launchers, and saves are not bundled. Always back up your saves and configs before updating.

1. Prepare a standalone Minecraft 1.21.1 instance with NeoForge 21.1.268. Use this repository's `minecraft/` as the game directory, or copy its contents into your game directory after completing the steps below.
2. Obtain the client-side dependencies listed in [MODS.md](MODS.md) from their respective authors' official distribution channels and place them in `minecraft/mods/`. Build and place a single `crust_to_cosmos-0.6.9.jar` from the companion repository alongside Immersive Convergence b126 and Immersive Technology b1528. Development-only tools at the bottom of the list can be omitted.

   The companion multiblock compatibility patch specifically targets Brandon's Core `3.2.1.309`. Before upgrading that library, verify whether it still attempts to parse Immersive multiblock definitions as Draconic Evolution structures. If fixed upstream, remove the patch and version pin; otherwise re-verify method signatures and data formats. Run `python -X utf8 -B tools/startup_compat_check.py` to check the current pin and data coverage.
3. Run the following commands from the repository root with Python 3.11 or newer. The script reads your local Matter Overdrive 0.9.3 table, verifies its version and digest, and replaces six loot item IDs. Complete this before launching so the original table cannot bypass progression gates.

```sh
python -B tools/prepare_sources.py --write
python -B tools/prepare_sources.py
```

4. Keep the directory structure of `config/`, `configureddefaults/`, and `kubejs/` intact, and test loading in a separate test world. Full survival playtesting is still pending; verify multiblock and quest migrations on a copy of any existing world first.

## Editing Workflow & Regression Checks

| Area | Source of Truth | Read-Only Check |
| --- | --- | --- |
| Industrial recipes | `tools/industry/`, `minecraft/kubejs/server_scripts/` | `python -B tools/industry_build.py --check --min-active 3000` |
| Quests and chapters | JSON and generators under `tools/quests/` | `python -B tools/quests/campaign.py` |
| [Reward tables](docs/QUEST_SUPPLIES.md) | `tools/quests/supplies.py` and `rewards.py` | `python -B tools/quests/rewards.py --check-report` |
| Draconic Evolution | `minecraft/kubejs/server_scripts/recipe/deep/draconic_evolution.js` | `python -B tools/draconic_evolution_check.py` |
| Quest-aligned routes | `tools/quest_route.py` | `python -B tools/quest_route.py --check --summary --minimum 3000` |
| Shop and radio | `economy_store.js`, `field_events.js` | `node tools/economy_store_check.js` and `node tools/field_events_check.js` |

Recipe checks require local mods, Node.js, and the vanilla client JAR. Set `CTC_MINECRAFT_CLIENT_JAR` to the full path of your local Minecraft 1.21.1 client JAR (automatically detected inside standard PrismLauncher instance directories). Regenerate quests with `python -B tools/quests/campaign.py --write` rather than editing generated chapter files directly. Art scripts additionally require Pillow and NumPy. The Packwiz config allowlist lives in `pack/sync-manifest.json`. Local debugging can optionally use [MC Dev Bridge](https://github.com/XNFu2/MC-Dev-Bridge); players do not need to install it.

## Contributors

- [XNFu](https://github.com/XNFu2) — Project design, requirements, review, and feedback.
- [gao918929](https://github.com/gao918929) — ChatGPT 6.3 Astra usage quota support.

## License

Original code, quest content, and artwork in this project are licensed under the [MIT License](LICENSE). Minecraft, third-party mods, translations, and other upstream assets remain the property of their respective rights holders under their own licenses. The public source tree omits local third-party Chinese translations and loot tables derived from upstream mod files.
