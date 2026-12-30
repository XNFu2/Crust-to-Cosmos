# 观察任务中的搭建图

在任务目标栏点击标有“点击查看……搭建图（无需获取）”的机型物品，打开 JEI 配方。搭建图和材料清单在 JEI Multiblocks 的多方块页。如果出现多个分类，选工程师锤图标。玩家仍须在世界内观察成型机器，模型物品无需取得，也不会被消耗。点击只查配方，模型项可以保持未完成。

## 生成与进度

[campaign.py](../tools/quests/campaign.py) 输出所有原目标后，调用 [observe_models.task_rows](../tools/quests/observe_models.py) 追加机型物品目标。模型单独使用 `<任务键>/model/<机型物品 ID>` 派生 ID，原任务、观察、奖励的 ID 和原目标顺序保留。模型不进入源数据的 `items`，奖励仍按真实目标计算。机型物品与观察方块同名，只有观察串带末尾的 `{}`。

| 字段 | 对应逻辑 |
| --- | --- |
| `optional_task: true` | FTB Quests 2101.1.42 的 `Task.readData` 读取该标志。`Task.onCompleted` 调用 `Quest.isCompletedRaw`，默认由 `QuestObject.isCompletedRaw` 经 `isOptionalForProgression` 跳过未完成的可选项。单独持有模型时，原观察未完成，整项仍不能完成。 |
| `consume_items: false` 与一个明确的物品栈 | `TaskButton` 调用 `ItemTask.onButtonClicked`。单一非空展示栈、不消耗物品且配方查看器可用时，调用 `RecipeModHelper.showRecipes`。FTB XMod Compat 21.1.15 的 `JEIRecipeHelper` 通过 `FTBQuestsJEIIntegration` 按输出物品查配方。 |
| 省略 `quest_enhance_minimum_tasks` | Quest Enhance 3.21 的 `QuestMixin` 在最低目标数为正时改用 `QuestTaskRequirement` 计数，连可选项也计入。生成器拒绝这类组合，避免模型替代观察。 |

JEI Multiblocks 1.0.7 的 `MultiblockUtils` 从 IE 的 `MultiblockHandler` 读取 `TemplateMultiblock`。`JeiModPlugin` 注册模型，`MultiblockRecipeCategory.setRecipe` 将 `getBlock()` 的物品栈列为 `jeimultiblocks:multiblock` 的输出。该分类 ID 不等于单台机器的配方 ID。普通物品按钮查询该物品全部配方，不限定默认标签页。

## 已核对的 33 台机器

以下为观察方块与物品共用的路径。搭建模板位于各自 JAR 的 `data/<命名空间>/structure/multiblocks/`。

| 命名空间 | 机型 |
| --- | --- |
| `immersiveengineering`（13） | `advanced_blast_furnace`、`alloy_smelter`、`arc_furnace`、`blast_furnace`、`coke_oven`、`crusher`、`diesel_generator`、`fermenter`、`metal_press`、`mixer`、`refinery`、`silo`、`tank` |
| `immersivegeology`（6） | `ballmill`、`bloomery`、`gravity_separator`、`pelletizer`、`reverberation_furnace`、`small_chemical_reactor` |
| `immersivetechnology`（5） | `advanced_coke_oven`、`alternator`、`boiler_tank`、`distiller`、`steam_turbine` |
| `immersivepetroleum`（4） | `derrick`、`distillation_tower`、`hydrotreater`、`pumpjack` |
| `crust_to_cosmos`（5） | `heavy_metal_press`、`hv_capacitor_bank`、`ore_processor`、`precision_assembler`、`universal_processor` |

IE 的改良高炉、电弧炉、流体储罐和 IP 蒸馏塔分别使用 `improved_blast_furnace.nbt`、`arcfurnace.nbt`、`sheetmetal_tank.nbt`、`distillationtower.nbt`。文件名只用于查模板。

IT 3.0.0-b1527-alpha 通过 Immersive Convergence 2.0.0-b125 的 `IEMultiblockBridge.TemplateAdapter` 接入 IE 模板。示例 `immersivetechnology:electrolytic_crucible_battery` 具有相应物品模型和结构，但当前任务源没有该观察目标。若以后加入观察，会自动生成模型项。

IE 的 `dynamo` 是单方块。配套模组 0.3.0 的 `electromagnetic_separator` 与 `plasma_refining_tower` 使用独立成型逻辑，虽有 NBT，但未作为 IE 模板注册。三者均保留原观察。新增同命名空间的机器时须复核注册逻辑，独立结构应加入 `EXCLUDED`。

## 只读复核

在整合包根目录运行下列命令。

```powershell
python -B tools/quests/observe_models.py
python -B tools/quests/campaign.py
& .\tools\quests\check.ps1
```

第一条在内存生成章节，核对观察与可选机型配对、标题及实例 JAR 的方块状态、物品模型与结构资源。第二条比较生成物与磁盘配置。第三条用 FTB Library 静态解析 SNBT。检查不涉及运行中的 JEI、第三方任务触发、完成、领奖或截图。
