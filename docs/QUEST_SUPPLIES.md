# 随机补给核对表

用 `python -X utf8 -B tools/quests/rewards.py --write-report` 生成。每项发奖任务抽一次补给；地面时代 419 项发奖任务另抽一次食物，单独列于下文。数量是单次命中的发放数，表内相对权重除以合计即为命中概率。

## 作者奖池

每行依次列出日常、进阶、里程碑的单次件数。只有通过前置的奖品才会入表。g_0122 必得一件随机铁工具，各占三分之一。

| 奖池 | 物品 | 日常 / 进阶 / 里程碑 | 池内权重 | 必须已完成 |
|---|---|---:|---:|---|
| 铁工具 | minecraft:iron_axe | 1 | 1 | g_1006 |
| 铁工具 | minecraft:iron_pickaxe | 1 | 1 | g_1006 |
| 铁工具 | minecraft:iron_shovel | 1 | 1 | g_1006 |
| 哈氏合金 | immersivegeology:ingot_hastelloy | 1 / 1 / 2 | 1 | ground_hast |
| 铬 | immersivegeology:ingot_chromium | 1 / 2 / 4 | 1 | g_0214 |
| 钢板金属 | immersiveengineering:sheetmetal_steel | 1 / 2 / 4 | 1 | g_0138 |
| 琥珀金 | immersiveengineering:ingot_electrum | 1 / 2 / 4 | 1 | g_0130 |
| 金 | minecraft:gold_ingot | 1 / 2 / 4 | 1 | g_0128 |
| 钢 | immersiveengineering:ingot_steel | 2 / 4 / 8 | 1 | g_0108 |
| 神圣金锭 | malum:hallowed_gold_ingot | 1 / 1 / 2 | 1 | g_0503 |
| 魂染钢锭 | malum:soul_stained_steel_ingot | 1 / 1 / 2 | 1 | g_0504 |
| 铁机械零件 | immersiveengineering:component_iron | 1 / 2 / 4 | 1 | g_0122 |
| 铜 | minecraft:copper_ingot | 2 / 4 / 8 | 1 | ground_wire |
| 铁板 | immersiveengineering:plate_iron | 2 / 4 / 8 | 1 | g_1006 |
| 防腐木棍 | immersiveengineering:stick_treated | 4 / 8 / 12 | 1 | g_1023 |
| 粗布 | farmersdelight:canvas | 1 / 2 / 4 | 1 | roots_canvas |
| 绳 | farmersdelight:rope | 2 / 4 / 8 | 1 | roots_rope |
| 耐火砖 | immersivegeology:refractory_brick | 2 / 4 / 8 | 1 | g_0110 |
| 耐火黏土 | immersivegeology:raw_fire_clay | 2 / 4 / 8 | 1 | ground_clay |
| 木板 | minecraft:oak_planks | 2 / 4 / 8 | 1 | g_0610 |
| 黏土 | minecraft:clay_ball | 2 / 4 / 8 | 1 | g_1001 |
| 沙 | minecraft:sand | 2 / 4 / 8 | 1 | g_1001 |
| 流体板 | adv_rocketry:fluid_io_circuit_board | 1 / 1 / 2 | 1 | cargo_valve |
| 物品板 | adv_rocketry:item_io_circuit_board | 1 / 1 / 2 | 1 | cargo_sort |
| 铜线圈 | adv_rocketry:copper_coil | 1 / 2 / 4 | 1 | cargo_coil |
| 精镍锭 | oritech:adamant_ingot | 1 / 2 / 4 | 1 | arc_adamant |
| 脉冲合金 | enderio:pulsating_alloy_ingot | 1 / 2 / 4 | 1 | arc_pulsating |
| 双层电容 | enderio:double_layer_capacitor | 1 / 1 / 2 | 1 | arc_double |
| 硅板 | ae2:printed_silicon | 2 / 4 / 8 | 1 | aether_silicon |
| 石英纤维 | ae2:quartz_fiber | 2 / 4 / 8 | 1 | aether_fiber |
| 高级线圈 | actuallyadditions:advanced_coil | 1 / 1 / 2 | 1 | solar_winding |
| 基础线圈 | actuallyadditions:basic_coil | 1 / 2 / 4 | 1 | solar_coil |
| 红石合金 | enderio:redstone_alloy_ingot | 2 / 4 / 8 | 1 | l_red |
| 导电合金 | enderio:conductive_alloy_ingot | 1 / 2 / 4 | 1 | arc_conductive |
| 塑料 | industrialforegoing:plastic | 2 / 4 / 8 | 1 | press_plastic |
| 压缩铁 | pneumaticcraft:ingot_iron_compressed | 2 / 4 / 8 | 1 | press_compressed |
| 量子处理器 | advanced_ae:quantum_processor | 1 / 1 / 2 | 1 | quantum_chip |
| 晶素锭 | extendedcrafting:crystaltine_ingot | 1 / 1 / 2 | 1 | c_crystaltine |
| 高级电路 | adv_rocketry:advanced_circuit | 1 / 2 / 4 | 1 | cargo_chips |
| 高级电路板 | adv_rocketry:advanced_circuit_plate | 1 / 2 / 4 | 1 | cargo_advanced_plate |
| 黑铁 | extendedcrafting:black_iron_ingot | 1 / 2 / 4 | 1 | c_black_iron |
| 恩特罗注入锭 | extendedae:entro_ingot | 1 / 2 / 4 | 1 | aether_alloy |
| 三级等线性电路 | matteroverdrive:isolinear_circuit_tier3 | 1 / 1 / 2 | 1 | matter_mk3 |
| 二级等线性电路 | matteroverdrive:isolinear_circuit_tier2 | 1 / 1 / 2 | 1 | matter_mk2 |
| 一级等线性电路 | matteroverdrive:isolinear_circuit_tier1 | 1 / 2 / 4 | 1 | matter_mk1 |
| 并行处理器 | crust_to_cosmos:parallel_processor | 1 / 1 / 2 | 1 | s_parallel |
| 精英控制电路 | mekanism:elite_control_circuit | 1 / 1 / 2 | 1 | s_elite |
| 工程处理器 | ae2:engineering_processor | 1 / 2 / 4 | 1 | s_ae |
| 运算处理器 | ae2:calculation_processor | 1 / 2 / 4 | 1 | s_ae |
| 强化合金 | mekanism:alloy_reinforced | 1 / 2 / 4 | 1 | s_reinforced |
| 高级控制电路 | mekanism:advanced_control_circuit | 1 / 2 / 4 | 1 | s_advanced |
| 灌注合金 | mekanism:alloy_infused | 2 / 4 / 8 | 1 | s_infused |
| 基础控制电路 | mekanism:basic_control_circuit | 1 / 2 / 4 | 1 | s_basic |
| 硅晶圆 | oritech:silicon_wafer | 2 / 4 / 8 | 1 | s_wafer |
| 小麦 | minecraft:wheat | 4 / 8 / 8 | 1 | 通用 |
| 矿工餐 | farmersdelight:egg_sandwich | 2 / 3 / 4 | 1 | 通用 |

合并后共 220 张补给表；另有 1 张前期食物表，见下文。

## 九个代表任务

| 阶段 | 档位 | 任务 | 钱币 | 来源及相对权重 | 等效表 |
|---|---|---|---:|---|---|
| 地面 | 日常 | g_0145 | 2 | 铜 2、铁板 2、耐火砖 2、耐火黏土 2、木板 2、黏土 2、沙 2 | 47C101FFFF0071F0 |
| 地面 | 进阶 | g_0109 | 10 | 铜 2、铁板 2、耐火砖 2、耐火黏土 2、木板 2、黏土 2、沙 2 | 47C101FFFF00B2F0 |
| 地面 | 里程碑 | ground_exit | 50 | 钢板金属 2、琥珀金 2、金 2、钢 2、神圣金锭 2、魂染钢锭 2、铁机械零件 2 | 47C101FFFF0003F0 |
| 发射 | 日常 | l_frame | 12 | 钢板金属 2、琥珀金 2、金 2、钢 2、神圣金锭 2、魂染钢锭 2、铁机械零件 2、铜 2 | 47C102FFFF00F1F0 |
| 发射 | 进阶 | l_stock | 20 | 钢板金属 2、琥珀金 2、金 2、钢 2、神圣金锭 2、魂染钢锭 2、铁机械零件 2、铜 2 | 47C102FFFF01E2F0 |
| 发射 | 里程碑 | launch_exit | 100 | 流体板 3、物品板 3、铜线圈 2、双层电容 2、硅板 2、高级线圈 2、基础线圈 2、红石合金 2 | 47C102FFFF0003F0 |
| 深空 | 日常 | s_plan | 24 | 流体板 2、物品板 2、铜线圈 2、双层电容 2、硅板 2、高级线圈 2、基础线圈 2、红石合金 2 | 47C103FFFF0011F0 |
| 深空 | 进阶 | s_contact | 40 | 流体板 2、物品板 2、铜线圈 2、双层电容 2、硅板 2、高级线圈 2、基础线圈 2、红石合金 2 | 47C103FFFF0012F0 |
| 深空 | 里程碑 | stellar_exit | 200 | 精英控制电路 3、强化合金 3、并行处理器 2、工程处理器 2、运算处理器 2、高级控制电路 2、灌注合金 2、基础控制电路 2 | 47C103FFFF0073F0 |

## 各阶段每百抽期望产量

假定该阶段每个发奖任务都领一次。每百抽按该阶段任务数折算。实际结果随领取顺序和随机抽取变化。本表只统计补给表；地面时代另有一次食物抽取，见「地面时代前期干粮表」。

| 阶段 | 任务数 | 必经币 | 选修币 | 1 或 2 件的命中概率 |
|---|---:|---:|---:|---:|
| 地面 | 419 | 918 | 850 | 70.09% |
| 发射 | 599 | 2808 | 2112 | 91.40% |
| 深空 | 647 | 8180 | 6256 | 92.35% |

| 物品 | 地面 | 发射 | 深空 |
|---|---:|---:|---:|
| actuallyadditions:advanced_coil | 0.00 | 1.74 | 2.35 |
| actuallyadditions:basic_coil | 0.00 | 2.64 | 2.16 |
| adv_rocketry:advanced_circuit | 0.00 | 0.00 | 5.43 |
| adv_rocketry:advanced_circuit_plate | 0.00 | 0.00 | 5.43 |
| adv_rocketry:copper_coil | 0.00 | 1.40 | 7.23 |
| adv_rocketry:fluid_io_circuit_board | 0.00 | 0.40 | 5.05 |
| adv_rocketry:item_io_circuit_board | 0.00 | 1.22 | 5.05 |
| advanced_ae:quantum_processor | 0.00 | 0.00 | 1.92 |
| ae2:calculation_processor | 0.00 | 0.00 | 9.54 |
| ae2:engineering_processor | 0.00 | 0.00 | 11.00 |
| ae2:printed_silicon | 0.00 | 4.97 | 9.28 |
| ae2:quartz_fiber | 0.00 | 2.78 | 0.00 |
| crust_to_cosmos:parallel_processor | 0.00 | 0.00 | 5.66 |
| enderio:conductive_alloy_ingot | 0.00 | 4.39 | 0.10 |
| enderio:double_layer_capacitor | 0.00 | 0.33 | 3.41 |
| enderio:pulsating_alloy_ingot | 0.00 | 0.53 | 2.49 |
| enderio:redstone_alloy_ingot | 0.00 | 8.06 | 3.94 |
| extendedae:entro_ingot | 0.00 | 0.00 | 4.41 |
| extendedcrafting:black_iron_ingot | 0.00 | 0.00 | 5.33 |
| extendedcrafting:crystaltine_ingot | 0.00 | 0.00 | 1.87 |
| farmersdelight:canvas | 0.37 | 0.00 | 0.00 |
| farmersdelight:egg_sandwich | 10.38 | 0.67 | 0.00 |
| farmersdelight:rope | 1.76 | 0.00 | 0.00 |
| immersiveengineering:component_iron | 12.17 | 6.33 | 0.00 |
| immersiveengineering:ingot_electrum | 5.46 | 14.69 | 0.10 |
| immersiveengineering:ingot_steel | 15.49 | 26.92 | 0.00 |
| immersiveengineering:plate_iron | 23.92 | 0.00 | 0.00 |
| immersiveengineering:sheetmetal_steel | 5.21 | 14.69 | 0.10 |
| immersiveengineering:stick_treated | 6.24 | 0.00 | 0.00 |
| immersivegeology:ingot_chromium | 1.26 | 0.00 | 0.00 |
| immersivegeology:ingot_hastelloy | 0.54 | 0.00 | 0.00 |
| immersivegeology:raw_fire_clay | 20.09 | 1.39 | 0.00 |
| immersivegeology:refractory_brick | 14.34 | 1.39 | 0.00 |
| industrialforegoing:plastic | 0.00 | 8.88 | 0.04 |
| malum:hallowed_gold_ingot | 2.95 | 10.29 | 0.00 |
| malum:soul_stained_steel_ingot | 3.20 | 9.94 | 0.00 |
| matteroverdrive:isolinear_circuit_tier1 | 0.00 | 0.00 | 6.81 |
| matteroverdrive:isolinear_circuit_tier2 | 0.00 | 0.00 | 3.93 |
| matteroverdrive:isolinear_circuit_tier3 | 0.00 | 0.00 | 0.59 |
| mekanism:advanced_control_circuit | 0.00 | 0.00 | 9.21 |
| mekanism:alloy_infused | 0.00 | 0.00 | 17.62 |
| mekanism:alloy_reinforced | 0.00 | 0.00 | 9.84 |
| mekanism:basic_control_circuit | 0.00 | 0.00 | 7.43 |
| mekanism:elite_control_circuit | 0.00 | 0.00 | 6.21 |
| minecraft:clay_ball | 20.89 | 1.39 | 0.00 |
| minecraft:copper_ingot | 21.05 | 10.42 | 0.00 |
| minecraft:gold_ingot | 8.48 | 14.42 | 0.04 |
| minecraft:iron_axe | 0.08 | 0.00 | 0.00 |
| minecraft:iron_pickaxe | 0.08 | 0.00 | 0.00 |
| minecraft:iron_shovel | 0.08 | 0.00 | 0.00 |
| minecraft:oak_planks | 29.96 | 1.39 | 0.00 |
| minecraft:sand | 20.89 | 1.39 | 0.00 |
| minecraft:wheat | 21.96 | 1.67 | 0.00 |
| oritech:adamant_ingot | 0.00 | 0.04 | 2.69 |
| oritech:silicon_wafer | 0.00 | 0.00 | 7.08 |
| pneumaticcraft:ingot_iron_compressed | 0.00 | 9.04 | 0.04 |

## 地面时代前期干粮表（额外第三项奖励）

地面时代 419 项发奖任务（含奖励阶段为地面的实用指南任务）在原有「钱币 + 随机补给」两项后，各抽一次食物，共 419 抽。表根 ID `47C1F00D00000001`，文件 `reward_tables/ctc_food_early.snbt`，与 220 张补给表分开。全部条目均为可直接食用的食物，单次发放 1 至 3 件；权重为表内相对权重，除以合计 126 即为命中概率。

| 物品 | 中文名 | 单次数量 | 权重 | 命中概率 | 每百抽期望 |
|---|---|---:|---:|---:|---:|
| minecraft:bread | 面包 | 1 | 20 | 15.87% | 15.87 |
| minecraft:baked_potato | 烤马铃薯 | 2 | 16 | 12.70% | 25.40 |
| minecraft:apple | 苹果 | 2 | 12 | 9.52% | 19.05 |
| minecraft:carrot | 胡萝卜 | 3 | 12 | 9.52% | 28.57 |
| minecraft:cooked_beef | 牛排 | 1 | 8 | 6.35% | 6.35 |
| minecraft:cooked_porkchop | 熟猪排 | 1 | 8 | 6.35% | 6.35 |
| minecraft:cooked_chicken | 熟鸡肉 | 1 | 8 | 6.35% | 6.35 |
| minecraft:cooked_mutton | 熟羊肉 | 1 | 6 | 4.76% | 4.76 |
| minecraft:cooked_rabbit | 熟兔肉 | 1 | 5 | 3.97% | 3.97 |
| minecraft:cooked_salmon | 熟鲑鱼 | 1 | 4 | 3.17% | 3.17 |
| farmersdelight:egg_sandwich | 夹蛋三明治 | 1 | 8 | 6.35% | 6.35 |
| farmersdelight:chicken_sandwich | 鸡肉三明治 | 1 | 5 | 3.97% | 3.97 |
| farmersdelight:bacon_sandwich | 培根三明治 | 1 | 4 | 3.17% | 3.17 |
| farmersdelight:stuffed_potato | 填馅马铃薯 | 1 | 4 | 3.17% | 3.17 |
| farmersdelight:beef_stew | 牛肉炖 | 1 | 3 | 2.38% | 2.38 |
| minecraft:golden_carrot | 金胡萝卜 | 1 | 2 | 1.59% | 1.59 |
| minecraft:golden_apple | 金苹果 | 1 | 1 | 0.79% | 0.79 |
| 合计 | | | 126 | 100.00% | 141.27 |

按地面 419 项任务各领一次计，每 100 抽平均得到 141.27 件食物。前期食物表不参与九个代表任务和补给品的每百抽期望统计。

## 等效表与完整任务分配

任务按作者源键列出。括号内为相对权重及命中概率。骰子只用作补给图标。

### 47C101FFFF0001F0 · 地面日常 · 11 抽

- immersiveengineering:component_iron × 1（1/7，14.29%）
- immersiveengineering:ingot_electrum × 1（1/7，14.29%）
- immersiveengineering:ingot_steel × 2（1/7，14.29%）
- immersiveengineering:plate_iron × 2（1/7，14.29%）
- immersiveengineering:sheetmetal_steel × 1（1/7，14.29%）
- minecraft:copper_ingot × 2（1/7，14.29%）
- minecraft:gold_ingot × 1（1/7，14.29%）

`g_0205`、`g_0313`、`g_0314`、`g_0328`、`g_0348`、`g_0349`、`g_0350`、`gearing_diamond`、`gearing_gold`、`gearing_iron`、
`gearing_steel`

### 47C101FFFF0002F0 · 地面进阶 · 1 抽

- farmersdelight:canvas × 2（3/15，20.00%）
- immersiveengineering:ingot_electrum × 2（2/15，13.33%）
- immersiveengineering:ingot_steel × 4（2/15，13.33%）
- immersiveengineering:sheetmetal_steel × 2（2/15，13.33%）
- malum:hallowed_gold_ingot × 1（2/15，13.33%）
- malum:soul_stained_steel_ingot × 1（2/15，13.33%）
- minecraft:gold_ingot × 2（2/15，13.33%）

`roots_pack`

### 47C101FFFF0003F0 · 地面里程碑 · 1 抽

- immersiveengineering:component_iron × 4（1/7，14.29%）
- immersiveengineering:ingot_electrum × 4（1/7，14.29%）
- immersiveengineering:ingot_steel × 8（1/7，14.29%）
- immersiveengineering:sheetmetal_steel × 4（1/7，14.29%）
- malum:hallowed_gold_ingot × 2（1/7，14.29%）
- malum:soul_stained_steel_ingot × 2（1/7，14.29%）
- minecraft:gold_ingot × 4（1/7，14.29%）

`ground_exit`

### 47C101FFFF0011F0 · 地面日常 · 32 抽

- immersiveengineering:component_iron × 1（1/7，14.29%）
- immersiveengineering:ingot_electrum × 1（1/7，14.29%）
- immersiveengineering:ingot_steel × 2（1/7，14.29%）
- immersiveengineering:sheetmetal_steel × 1（1/7，14.29%）
- malum:hallowed_gold_ingot × 1（1/7，14.29%）
- malum:soul_stained_steel_ingot × 1（1/7，14.29%）
- minecraft:gold_ingot × 1（1/7，14.29%）

`g_0210`、`g_0229`、`g_0231`、`g_0233`、`g_0238`、`g_0240`、`g_0322`、`g_0329`、`g_0331`、`g_0457`、
`g_0459`、`geo_al_oxide`、`geo_alum`、`geo_bed`、`geo_carbide`、`geo_carnallite`、`geo_charge`、`geo_die`、`geo_flux`、`geo_hard`、
`geo_mag`、`geo_mag_oxide`、`geo_mold`、`geo_ore_bin`、`geo_soda_mud`、`geo_w_feed`、`geo_w_powder`、`geo_wire`、`geo_z_feed`、`geo_z_oxide`、
`geo_zircon`、`ground_tungsten`

### 47C101FFFF0012F0 · 地面进阶 · 14 抽

- immersiveengineering:component_iron × 2（1/7，14.29%）
- immersiveengineering:ingot_electrum × 2（1/7，14.29%）
- immersiveengineering:ingot_steel × 4（1/7，14.29%）
- immersiveengineering:plate_iron × 4（1/7，14.29%）
- immersiveengineering:sheetmetal_steel × 2（1/7，14.29%）
- minecraft:copper_ingot × 4（1/7，14.29%）
- minecraft:gold_ingot × 2（1/7，14.29%）

`g_0132`、`g_0133`、`g_0134`、`g_0206`、`g_0207`、`g_0212`、`g_0232`、`g_0241`、`g_0303`、`g_0304`、
`g_0305`、`g_0347`、`g_0351`、`gearing_die`

### 47C101FFFF0021F0 · 地面日常 · 5 抽

- immersiveengineering:component_iron × 1（1/7，14.29%）
- immersiveengineering:ingot_electrum × 1（1/7，14.29%）
- immersiveengineering:ingot_steel × 2（1/7，14.29%）
- immersiveengineering:sheetmetal_steel × 1（1/7，14.29%）
- malum:soul_stained_steel_ingot × 1（1/7，14.29%）
- minecraft:copper_ingot × 2（1/7，14.29%）
- minecraft:gold_ingot × 1（1/7，14.29%）

`g_0408`、`g_0453`、`g_0454`、`g_0456`、`solar_energizer`

### 47C101FFFF0022F0 · 地面进阶 · 20 抽

- immersiveengineering:component_iron × 2（1/7，14.29%）
- immersiveengineering:ingot_electrum × 2（1/7，14.29%）
- immersiveengineering:ingot_steel × 4（1/7，14.29%）
- immersiveengineering:sheetmetal_steel × 2（1/7，14.29%）
- malum:hallowed_gold_ingot × 1（1/7，14.29%）
- malum:soul_stained_steel_ingot × 1（1/7，14.29%）
- minecraft:gold_ingot × 2（1/7，14.29%）

`g_0230`、`g_0234`、`g_0239`、`g_0306`、`g_0316`、`g_0330`、`g_0356`、`g_0357`、`g_0412`、`g_0413`、
`g_0458`、`g_0460`、`g_0461`、`geo_lining`、`geo_w_sheet`、`geo_wparts`、`grid_cell`、`grid_coal`、`roots_auto`、`solar_box`

### 47C101FFFF0031F0 · 地面日常 · 1 抽

- immersiveengineering:ingot_electrum × 1（1/7，14.29%）
- immersivegeology:raw_fire_clay × 2（1/7，14.29%）
- immersivegeology:refractory_brick × 2（1/7，14.29%）
- minecraft:clay_ball × 2（1/7，14.29%）
- minecraft:gold_ingot × 1（1/7，14.29%）
- minecraft:oak_planks × 2（1/7，14.29%）
- minecraft:sand × 2（1/7，14.29%）

`g_0131`

### 47C101FFFF0032F0 · 地面进阶 · 7 抽

- immersiveengineering:component_iron × 2（1/7，14.29%）
- immersiveengineering:ingot_electrum × 2（1/7，14.29%）
- immersiveengineering:ingot_steel × 4（1/7，14.29%）
- immersiveengineering:sheetmetal_steel × 2（1/7，14.29%）
- malum:soul_stained_steel_ingot × 1（1/7，14.29%）
- minecraft:copper_ingot × 4（1/7，14.29%）
- minecraft:gold_ingot × 2（1/7，14.29%）

`g_0407`、`g_0455`、`solar_double`、`solar_enervator`、`solar_lens`、`solar_single`、`solar_winding`

### 47C101FFFF0041F0 · 地面日常 · 9 抽

- immersiveengineering:ingot_electrum × 1（2/16，12.50%）
- immersiveengineering:ingot_steel × 2（2/16，12.50%）
- immersiveengineering:sheetmetal_steel × 1（2/16，12.50%）
- immersivegeology:ingot_chromium × 1（3/16，18.75%）
- immersivegeology:ingot_hastelloy × 1（3/16，18.75%）
- malum:hallowed_gold_ingot × 1（2/16，12.50%）
- minecraft:gold_ingot × 1（2/16，12.50%）

`geo_lead`、`geo_lead_silver`、`geo_liquor`、`geo_reducer`、`geo_sodium`、`geo_ti_grit`、`geo_v_plate`、`geo_vanadium`、`geo_w_liquor`

### 47C101FFFF0042F0 · 地面进阶 · 1 抽

- immersiveengineering:component_iron × 2（1/7，14.29%）
- immersiveengineering:ingot_electrum × 2（1/7，14.29%）
- immersiveengineering:ingot_steel × 4（1/7，14.29%）
- malum:hallowed_gold_ingot × 1（1/7，14.29%）
- malum:soul_stained_steel_ingot × 1（1/7，14.29%）
- minecraft:copper_ingot × 4（1/7，14.29%）
- minecraft:gold_ingot × 2（1/7，14.29%）

`g_1029`

### 47C101FFFF0051F0 · 地面日常 · 6 抽

- immersiveengineering:ingot_steel × 2（1/7，14.29%）
- immersiveengineering:plate_iron × 2（1/7，14.29%）
- immersivegeology:raw_fire_clay × 2（1/7，14.29%）
- immersivegeology:refractory_brick × 2（1/7，14.29%）
- minecraft:clay_ball × 2（1/7，14.29%）
- minecraft:oak_planks × 2（1/7，14.29%）
- minecraft:sand × 2（1/7，14.29%）

`g_0318`、`g_0323`、`g_0324`、`g_1010`、`g_1011`、`g_1020`

### 47C101FFFF0052F0 · 地面进阶 · 1 抽

- immersiveengineering:component_iron × 2（1/7，14.29%）
- immersiveengineering:plate_iron × 4（1/7，14.29%）
- immersivegeology:raw_fire_clay × 4（1/7，14.29%）
- immersivegeology:refractory_brick × 4（1/7，14.29%）
- minecraft:clay_ball × 4（1/7，14.29%）
- minecraft:oak_planks × 4（1/7，14.29%）
- minecraft:sand × 4（1/7，14.29%）

`ground_harvest`

### 47C101FFFF0061F0 · 地面日常 · 2 抽

- immersiveengineering:plate_iron × 2（1/7，14.29%）
- immersiveengineering:stick_treated × 4（1/7，14.29%）
- immersivegeology:raw_fire_clay × 2（1/7，14.29%）
- immersivegeology:refractory_brick × 2（1/7，14.29%）
- minecraft:clay_ball × 2（1/7，14.29%）
- minecraft:oak_planks × 2（1/7，14.29%）
- minecraft:sand × 2（1/7，14.29%）

`g_0141`、`g_1024`

### 47C101FFFF0062F0 · 地面进阶 · 1 抽

- immersiveengineering:component_iron × 2（2/15，13.33%）
- immersiveengineering:ingot_steel × 4（2/15，13.33%）
- immersiveengineering:plate_iron × 4（2/15，13.33%）
- immersiveengineering:stick_treated × 8（2/15，13.33%）
- malum:hallowed_gold_ingot × 1（3/15，20.00%）
- minecraft:copper_ingot × 4（2/15，13.33%）
- minecraft:gold_ingot × 2（2/15，13.33%）

`spirit_bench`

### 47C101FFFF0071F0 · 地面日常 · 12 抽

- immersiveengineering:plate_iron × 2（1/7，14.29%）
- immersivegeology:raw_fire_clay × 2（1/7，14.29%）
- immersivegeology:refractory_brick × 2（1/7，14.29%）
- minecraft:clay_ball × 2（1/7，14.29%）
- minecraft:copper_ingot × 2（1/7，14.29%）
- minecraft:oak_planks × 2（1/7，14.29%）
- minecraft:sand × 2（1/7，14.29%）

`arc_station`、`g_0145`、`g_0406`、`g_0428`、`g_0429`、`g_0432`、`g_0440`、`g_0441`、`g_0442`、`g_0443`、
`g_0444`、`g_0445`

### 47C101FFFF0072F0 · 地面进阶 · 1 抽

- immersiveengineering:ingot_electrum × 2（1/7，14.29%）
- immersivegeology:raw_fire_clay × 4（1/7，14.29%）
- immersivegeology:refractory_brick × 4（1/7，14.29%）
- minecraft:clay_ball × 4（1/7，14.29%）
- minecraft:gold_ingot × 2（1/7，14.29%）
- minecraft:oak_planks × 4（1/7，14.29%）
- minecraft:sand × 4（1/7，14.29%）

`g_0136`

### 47C101FFFF0081F0 · 地面日常 · 2 抽

- farmersdelight:canvas × 1（3/14，21.43%）
- farmersdelight:rope × 2（3/14，21.43%）
- immersivegeology:raw_fire_clay × 2（2/14，14.29%）
- minecraft:clay_ball × 2（2/14，14.29%）
- minecraft:oak_planks × 2（2/14，14.29%）
- minecraft:sand × 2（2/14，14.29%）

`roots_hide`、`roots_oil`

### 47C101FFFF0082F0 · 地面进阶 · 3 抽

- immersiveengineering:ingot_electrum × 2（2/16，12.50%）
- immersiveengineering:ingot_steel × 4（2/16，12.50%）
- immersiveengineering:sheetmetal_steel × 2（2/16，12.50%）
- immersivegeology:ingot_chromium × 2（3/16，18.75%）
- immersivegeology:ingot_hastelloy × 1（3/16，18.75%）
- malum:hallowed_gold_ingot × 1（2/16，12.50%）
- minecraft:gold_ingot × 2（2/16，12.50%）

`g_0237`、`geo_hparts`、`geo_salt`

### 47C101FFFF0091F0 · 地面日常 · 1 抽

- immersiveengineering:component_iron × 1（1/6，16.67%）
- immersiveengineering:ingot_steel × 2（1/6，16.67%）
- immersiveengineering:plate_iron × 2（1/6，16.67%）
- malum:soul_stained_steel_ingot × 1（1/6，16.67%）
- minecraft:copper_ingot × 2（1/6，16.67%）
- minecraft:gold_ingot × 1（1/6，16.67%）

`solar_cold`

### 47C101FFFF0092F0 · 地面进阶 · 2 抽

- immersiveengineering:ingot_electrum × 2（2/15，13.33%）
- immersiveengineering:ingot_steel × 4（2/15，13.33%）
- immersiveengineering:sheetmetal_steel × 2（2/15，13.33%）
- immersivegeology:ingot_chromium × 2（3/15，20.00%）
- malum:hallowed_gold_ingot × 1（2/15，13.33%）
- malum:soul_stained_steel_ingot × 1（2/15，13.33%）
- minecraft:gold_ingot × 2（2/15，13.33%）

`geo_shell`、`ground_hast`

### 47C101FFFF00A1F0 · 地面日常 · 15 抽

- immersiveengineering:plate_iron × 2（1/6，16.67%）
- immersivegeology:raw_fire_clay × 2（1/6，16.67%）
- immersivegeology:refractory_brick × 2（1/6，16.67%）
- minecraft:clay_ball × 2（1/6，16.67%）
- minecraft:oak_planks × 2（1/6，16.67%）
- minecraft:sand × 2（1/6，16.67%）

`g_0139`、`g_0148`、`g_0320`、`g_0337`、`g_0338`、`g_0403`、`g_0404`、`g_0427`、`g_0437`、`g_0463`、
`g_1004`、`roots_funnel`、`shop_block`、`workshop_cart`、`workshop_filter`

### 47C101FFFF00A2F0 · 地面进阶 · 3 抽

- immersiveengineering:ingot_steel × 4（1/7，14.29%）
- immersiveengineering:plate_iron × 4（1/7，14.29%）
- immersivegeology:raw_fire_clay × 4（1/7，14.29%）
- immersivegeology:refractory_brick × 4（1/7，14.29%）
- minecraft:clay_ball × 4（1/7，14.29%）
- minecraft:oak_planks × 4（1/7，14.29%）
- minecraft:sand × 4（1/7，14.29%）

`g_0326`、`g_0327`、`g_1012`

### 47C101FFFF00B1F0 · 地面日常 · 15 抽

- immersivegeology:raw_fire_clay × 2（1/6，16.67%）
- immersivegeology:refractory_brick × 2（1/6，16.67%）
- minecraft:clay_ball × 2（1/6，16.67%）
- minecraft:copper_ingot × 2（1/6，16.67%）
- minecraft:oak_planks × 2（1/6，16.67%）
- minecraft:sand × 2（1/6，16.67%）

`arc_dispenser`、`arc_dropper`、`arc_meter`、`arc_observer`、`arc_sticky`、`g_0430`、`roots_accumulator`、`roots_amber`、`roots_cast`、`roots_cell`、
`roots_drop`、`roots_forest`、`roots_heater`、`roots_melter`、`roots_receiver`

### 47C101FFFF00B2F0 · 地面进阶 · 6 抽

- immersiveengineering:plate_iron × 4（1/7，14.29%）
- immersivegeology:raw_fire_clay × 4（1/7，14.29%）
- immersivegeology:refractory_brick × 4（1/7，14.29%）
- minecraft:clay_ball × 4（1/7，14.29%）
- minecraft:copper_ingot × 4（1/7，14.29%）
- minecraft:oak_planks × 4（1/7，14.29%）
- minecraft:sand × 4（1/7，14.29%）

`arc_crafter`、`g_0109`、`g_0140`、`g_0405`、`grid_relay`、`ground_relay`

### 47C101FFFF00C1F0 · 地面日常 · 2 抽

- immersivegeology:raw_fire_clay × 2（1/6，16.67%）
- immersivegeology:refractory_brick × 2（1/6，16.67%）
- minecraft:clay_ball × 2（1/6，16.67%）
- minecraft:gold_ingot × 1（1/6，16.67%）
- minecraft:oak_planks × 2（1/6，16.67%）
- minecraft:sand × 2（1/6，16.67%）

`g_0512`、`ritual_faraday`

### 47C101FFFF00C2F0 · 地面进阶 · 2 抽

- immersivegeology:raw_fire_clay × 4（1/7，14.29%）
- immersivegeology:refractory_brick × 4（1/7，14.29%）
- minecraft:clay_ball × 4（1/7，14.29%）
- minecraft:copper_ingot × 4（1/7，14.29%）
- minecraft:gold_ingot × 2（1/7，14.29%）
- minecraft:oak_planks × 4（1/7，14.29%）
- minecraft:sand × 4（1/7，14.29%）

`g_0503`、`spirit_spool`

### 47C101FFFF00D1F0 · 地面日常 · 1 抽

- farmersdelight:canvas × 1（3/11，27.27%）
- immersivegeology:raw_fire_clay × 2（2/11，18.18%）
- minecraft:clay_ball × 2（2/11，18.18%）
- minecraft:oak_planks × 2（2/11，18.18%）
- minecraft:sand × 2（2/11，18.18%）

`roots_belt`

### 47C101FFFF00D2F0 · 地面进阶 · 1 抽

- farmersdelight:canvas × 2（3/14，21.43%）
- farmersdelight:rope × 4（3/14，21.43%）
- immersivegeology:raw_fire_clay × 4（2/14，14.29%）
- minecraft:clay_ball × 4（2/14，14.29%）
- minecraft:oak_planks × 4（2/14，14.29%）
- minecraft:sand × 4（2/14，14.29%）

`roots_press`

### 47C101FFFF00E1F0 · 地面日常 · 4 抽

- farmersdelight:rope × 2（1/5，20.00%）
- immersivegeology:raw_fire_clay × 2（1/5，20.00%）
- minecraft:clay_ball × 2（1/5，20.00%）
- minecraft:oak_planks × 2（1/5，20.00%）
- minecraft:sand × 2（1/5，20.00%）

`workshop_barrel`、`workshop_iron_rod`、`workshop_rod`、`workshop_tackle_box`

### 47C101FFFF00E2F0 · 地面进阶 · 1 抽

- immersiveengineering:component_iron × 2（1/6，16.67%）
- immersiveengineering:ingot_electrum × 2（1/6，16.67%）
- immersiveengineering:plate_iron × 4（1/6，16.67%）
- immersiveengineering:stick_treated × 8（1/6，16.67%）
- minecraft:copper_ingot × 4（1/6，16.67%）
- minecraft:gold_ingot × 2（1/6，16.67%）

`g_0113`

### 47C101FFFF00F1F0 · 地面日常 · 4 抽

- farmersdelight:rope × 2（3/11，27.27%）
- immersivegeology:raw_fire_clay × 2（2/11，18.18%）
- minecraft:clay_ball × 2（2/11，18.18%）
- minecraft:oak_planks × 2（2/11，18.18%）
- minecraft:sand × 2（2/11，18.18%）

`roots_cask`、`roots_generator`、`roots_net`、`roots_reservoir`

### 47C101FFFF00F2F0 · 地面进阶 · 1 抽

- immersiveengineering:component_iron × 2（1/6，16.67%）
- immersiveengineering:ingot_steel × 4（1/6，16.67%）
- immersiveengineering:plate_iron × 4（1/6，16.67%）
- immersiveengineering:stick_treated × 8（1/6，16.67%）
- malum:soul_stained_steel_ingot × 1（1/6，16.67%）
- minecraft:gold_ingot × 2（1/6，16.67%）

`ritual_armor`

### 47C101FFFF0101F0 · 地面日常 · 1 抽

- immersiveengineering:component_iron × 1（1/5，20.00%）
- immersiveengineering:plate_iron × 2（1/5，20.00%）
- malum:hallowed_gold_ingot × 1（1/5，20.00%）
- minecraft:copper_ingot × 2（1/5，20.00%）
- minecraft:gold_ingot × 1（1/5，20.00%）

`g_0147`

### 47C101FFFF0102F0 · 地面进阶 · 11 抽

- immersiveengineering:component_iron × 2（1/6，16.67%）
- immersiveengineering:ingot_steel × 4（1/6，16.67%）
- immersiveengineering:plate_iron × 4（1/6，16.67%）
- malum:soul_stained_steel_ingot × 1（1/6，16.67%）
- minecraft:copper_ingot × 4（1/6，16.67%）
- minecraft:gold_ingot × 2（1/6，16.67%）

`g_0321`、`g_0410`、`g_1014`、`ground_crystal`、`ritual_sack`、`ritual_void`、`solar_breaker`、`solar_coil`、`solar_drill_core`、`solar_item`、
`solar_placer`

### 47C101FFFF0111F0 · 地面日常 · 19 抽

- immersivegeology:raw_fire_clay × 2（1/5，20.00%）
- immersivegeology:refractory_brick × 2（1/5，20.00%）
- minecraft:clay_ball × 2（1/5，20.00%）
- minecraft:oak_planks × 2（1/5，20.00%）
- minecraft:sand × 2（1/5，20.00%）

`g_0124`、`g_0209`、`g_0224`、`g_0226`、`g_0227`、`g_0228`、`g_0325`、`g_0411`、`g_0438`、`g_0451`、
`g_0620`、`g_1006`、`g_1007`、`geo_molyslag`、`geo_nickel`、`matter_crate`、`matter_glass`、`matter_vent`、`matter_wrench`

### 47C101FFFF0112F0 · 地面进阶 · 9 抽

- immersiveengineering:plate_iron × 4（1/6，16.67%）
- immersivegeology:raw_fire_clay × 4（1/6，16.67%）
- immersivegeology:refractory_brick × 4（1/6，16.67%）
- minecraft:clay_ball × 4（1/6，16.67%）
- minecraft:oak_planks × 4（1/6，16.67%）
- minecraft:sand × 4（1/6，16.67%）

`g_0107`、`g_0108`、`g_0319`、`g_0352`、`g_0353`、`g_0462`、`g_1023`、`ground_hopper`、`roots_irrigate`

### 47C101FFFF0121F0 · 地面日常 · 1 抽

- immersiveengineering:component_iron × 1（1/4，25.00%）
- immersiveengineering:ingot_steel × 2（1/4，25.00%）
- immersiveengineering:plate_iron × 2（1/4，25.00%）
- immersiveengineering:stick_treated × 4（1/4，25.00%）

`g_0138`

### 47C101FFFF0122F0 · 地面进阶 · 4 抽

- immersivegeology:raw_fire_clay × 4（1/6，16.67%）
- immersivegeology:refractory_brick × 4（1/6，16.67%）
- minecraft:clay_ball × 4（1/6，16.67%）
- minecraft:copper_ingot × 4（1/6，16.67%）
- minecraft:oak_planks × 4（1/6，16.67%）
- minecraft:sand × 4（1/6，16.67%）

`arc_comparator`、`arc_repeater`、`roots_enrich`、`solar_filter`

### 47C101FFFF0131F0 · 地面日常 · 3 抽

- immersiveengineering:component_iron × 1（2/9，22.22%）
- immersiveengineering:plate_iron × 2（2/9，22.22%）
- immersivegeology:ingot_chromium × 1（3/9，33.33%）
- minecraft:copper_ingot × 2（2/9，22.22%）

`g_0219`、`g_0220`、`ground_steel`

### 47C101FFFF0132F0 · 地面进阶 · 8 抽

- immersivegeology:raw_fire_clay × 4（1/6，16.67%）
- immersivegeology:refractory_brick × 4（1/6，16.67%）
- minecraft:clay_ball × 4（1/6，16.67%）
- minecraft:gold_ingot × 2（1/6，16.67%）
- minecraft:oak_planks × 4（1/6，16.67%）
- minecraft:sand × 4（1/6，16.67%）

`g_0130`、`g_0502`、`g_0513`、`g_0516`、`grid_faraday`、`ritual_rocks`、`spirit_calx`、`spirit_silk`

### 47C101FFFF0141F0 · 地面日常 · 2 抽

- immersiveengineering:ingot_steel × 2（2/9，22.22%）
- immersiveengineering:plate_iron × 2（2/9，22.22%）
- malum:soul_stained_steel_ingot × 1（3/9，33.33%）
- minecraft:gold_ingot × 1（2/9，22.22%）

`ritual_nugget`、`ritual_plate`

### 47C101FFFF0142F0 · 地面进阶 · 1 抽

- farmersdelight:rope × 4（1/5，20.00%）
- immersivegeology:raw_fire_clay × 4（1/5，20.00%）
- minecraft:clay_ball × 4（1/5，20.00%）
- minecraft:oak_planks × 4（1/5，20.00%）
- minecraft:sand × 4（1/5，20.00%）

`workshop_tackle`

### 47C101FFFF0151F0 · 地面日常 · 28 抽

- immersivegeology:raw_fire_clay × 2（1/4，25.00%）
- minecraft:clay_ball × 2（1/4，25.00%）
- minecraft:oak_planks × 2（1/4，25.00%）
- minecraft:sand × 2（1/4，25.00%）

`g_0431`、`g_0509`、`g_0510`、`g_0616`、`ritual_air`、`ritual_arcane`、`ritual_earthen`、`ritual_sacred`、`ritual_water`、`ritual_wicked`、
`roots_bio`、`roots_canvas`、`roots_compost`、`roots_fuel`、`roots_mill`、`roots_peat`、`roots_rich`、`roots_rope`、`roots_soil`、`roots_straw`、
`workshop_compost`、`workshop_drying`、`workshop_harness`、`workshop_hive`、`workshop_hopper`、`workshop_saddle`、`workshop_shears`、`workshop_worms`

### 47C101FFFF0152F0 · 地面进阶 · 1 抽

- farmersdelight:rope × 4（3/11，27.27%）
- immersivegeology:raw_fire_clay × 4（2/11，18.18%）
- minecraft:clay_ball × 4（2/11，18.18%）
- minecraft:oak_planks × 4（2/11，18.18%）
- minecraft:sand × 4（2/11，18.18%）

`roots_horse`

### 47C101FFFF0161F0 · 地面日常 · 32 抽

- farmersdelight:egg_sandwich × 2（1/4，25.00%）
- minecraft:oak_planks × 2（2/4，50.00%）
- minecraft:wheat × 4（1/4，25.00%）

`arc_plate`、`g_0103`、`g_0104`、`g_0142`、`g_0143`、`g_0144`、`g_0201`、`g_0221`、`g_0222`、`g_0401`、
`g_0402`、`g_0414`、`g_0415`、`g_0416`、`g_0417`、`g_0420`、`g_0421`、`g_0422`、`g_0423`、`g_0425`、
`g_0426`、`g_0434`、`g_0435`、`g_0439`、`g_0446`、`g_0447`、`g_0448`、`g_0449`、`g_0450`、`g_0464`、
`g_0611`、`g_1017`

### 47C101FFFF0162F0 · 地面进阶 · 1 抽

- immersiveengineering:component_iron × 2（1/5，20.00%）
- immersiveengineering:ingot_steel × 4（1/5，20.00%）
- immersiveengineering:plate_iron × 4（1/5，20.00%）
- immersiveengineering:stick_treated × 8（1/5，20.00%）
- minecraft:copper_ingot × 4（1/5，20.00%）

`grid_insulation`

### 47C101FFFF0171F0 · 地面日常 · 2 抽

- immersiveengineering:component_iron × 1（1/3，33.33%）
- immersiveengineering:plate_iron × 2（1/3，33.33%）
- immersiveengineering:stick_treated × 4（1/3，33.33%）

`workshop_manifold`、`workshop_track`

### 47C101FFFF0172F0 · 地面进阶 · 3 抽

- immersiveengineering:component_iron × 2（1/5，20.00%）
- immersiveengineering:plate_iron × 4（1/5，20.00%）
- malum:hallowed_gold_ingot × 1（1/5，20.00%）
- minecraft:copper_ingot × 4（1/5，20.00%）
- minecraft:gold_ingot × 2（1/5，20.00%）

`g_0146`、`g_0301`、`grid_sail`

### 47C101FFFF0181F0 · 地面日常 · 18 抽

- immersiveengineering:component_iron × 1（1/3，33.33%）
- immersiveengineering:plate_iron × 2（1/3，33.33%）
- minecraft:copper_ingot × 2（1/3，33.33%）

`g_0203`、`g_0208`、`g_0211`、`g_0214`、`g_0216`、`g_0302`、`g_0307`、`g_0308`、`g_0309`、`g_0310`、
`g_0315`、`g_0317`、`g_0334`、`g_0335`、`g_0336`、`g_0339`、`g_0344`、`g_0346`

### 47C101FFFF0182F0 · 地面进阶 · 18 抽

- immersivegeology:raw_fire_clay × 4（1/5，20.00%）
- immersivegeology:refractory_brick × 4（1/5，20.00%）
- minecraft:clay_ball × 4（1/5，20.00%）
- minecraft:oak_planks × 4（1/5，20.00%）
- minecraft:sand × 4（1/5，20.00%）

`g_0105`、`g_0118`、`g_0119`、`g_0120`、`g_0121`、`g_0128`、`g_0129`、`g_0137`、`g_0223`、`g_0433`、
`g_0501`、`g_1005`、`g_1026`、`ground_roast`、`ground_wire`、`matter_ingot`、`matter_plate`、`ritual_fire`

### 47C101FFFF0191F0 · 地面日常 · 1 抽

- malum:hallowed_gold_ingot × 1（1/3，33.33%）
- minecraft:copper_ingot × 2（1/3，33.33%）
- minecraft:gold_ingot × 1（1/3，33.33%）

`ritual_meter`

### 47C101FFFF0192F0 · 地面进阶 · 3 抽

- immersiveengineering:component_iron × 2（1/4，25.00%）
- immersiveengineering:ingot_steel × 4（1/4，25.00%）
- immersiveengineering:plate_iron × 4（1/4，25.00%）
- immersiveengineering:stick_treated × 8（1/4，25.00%）

`g_0111`、`g_0127`、`ritual_stock`

### 47C101FFFF01A1F0 · 地面日常 · 3 抽

- malum:hallowed_gold_ingot × 1（3/7，42.86%）
- minecraft:copper_ingot × 2（2/7，28.57%）
- minecraft:gold_ingot × 1（2/7，28.57%）

`g_0514`、`g_0515`、`ritual_gold`

### 47C101FFFF01A2F0 · 地面进阶 · 1 抽

- immersiveengineering:component_iron × 2（1/4，25.00%）
- immersiveengineering:plate_iron × 4（1/4，25.00%）
- immersiveengineering:stick_treated × 8（1/4，25.00%）
- minecraft:copper_ingot × 4（1/4，25.00%）

`utility_assembly`

### 47C101FFFF01B1F0 · 地面日常 · 20 抽

- farmersdelight:egg_sandwich × 2（1/2，50.00%）
- minecraft:wheat × 4（1/2，50.00%）

`g_0101`、`g_0102`、`g_0418`、`g_0419`、`g_0424`、`g_0436`、`g_0452`、`g_0511`、`g_0601`、`g_0602`、
`g_0603`、`g_0605`、`g_0606`、`g_0607`、`g_0608`、`g_0609`、`g_0610`、`g_0617`、`g_0618`、`g_1003`

### 47C101FFFF01B2F0 · 地面进阶 · 1 抽

- immersiveengineering:component_iron × 2（2/9，22.22%）
- immersiveengineering:plate_iron × 4（2/9，22.22%）
- immersivegeology:ingot_chromium × 2（3/9，33.33%）
- minecraft:copper_ingot × 4（2/9，22.22%）

`g_0217`

### 47C101FFFF01C1F0 · 地面日常 · 2 抽

- minecraft:clay_ball × 2（1/2，50.00%）
- minecraft:sand × 2（1/2，50.00%）

`g_1002`、`g_1028`

### 47C101FFFF01C2F0 · 地面进阶 · 1 抽

- immersiveengineering:ingot_steel × 4（1/4，25.00%）
- immersiveengineering:plate_iron × 4（1/4，25.00%）
- malum:soul_stained_steel_ingot × 1（1/4，25.00%）
- minecraft:gold_ingot × 2（1/4，25.00%）

`g_1013`

### 47C101FFFF01D2F0 · 地面进阶 · 1 抽

- immersiveengineering:ingot_steel × 4（2/9，22.22%）
- immersiveengineering:plate_iron × 4（2/9，22.22%）
- malum:soul_stained_steel_ingot × 1（3/9，33.33%）
- minecraft:gold_ingot × 2（2/9，22.22%）

`g_0505`

### 47C101FFFF01E2F0 · 地面进阶 · 4 抽

- immersivegeology:raw_fire_clay × 4（1/4，25.00%）
- minecraft:clay_ball × 4（1/4，25.00%）
- minecraft:oak_planks × 4（1/4，25.00%）
- minecraft:sand × 4（1/4，25.00%）

`g_0110`、`g_0615`、`ritual_charcoal`、`workshop_board`

### 47C101FFFF01F2F0 · 地面进阶 · 4 抽

- farmersdelight:egg_sandwich × 3（1/4，25.00%）
- minecraft:oak_planks × 4（2/4，50.00%）
- minecraft:wheat × 8（1/4，25.00%）

`g_0115`、`g_0116`、`g_0135`、`g_1009`

### 47C101FFFF0202F0 · 地面进阶 · 3 抽

- immersiveengineering:component_iron × 2（1/3，33.33%）
- immersiveengineering:plate_iron × 4（1/3，33.33%）
- immersiveengineering:stick_treated × 8（1/3，33.33%）

`g_0123`、`g_0126`、`ground_components`

### 47C101FFFF0212F0 · 地面进阶 · 19 抽

- immersiveengineering:component_iron × 2（1/3，33.33%）
- immersiveengineering:plate_iron × 4（1/3，33.33%）
- minecraft:copper_ingot × 4（1/3，33.33%）

`g_0149`、`g_0202`、`g_0204`、`g_0213`、`g_0215`、`g_0242`、`g_0243`、`g_0311`、`g_0312`、`g_0332`、
`g_0333`、`g_0340`、`g_0341`、`g_0342`、`g_0343`、`g_0345`、`g_0354`、`g_0355`、`g_1016`

### 47C101FFFF0222F0 · 地面进阶 · 1 抽

- immersiveengineering:ingot_steel × 4（1/3，33.33%）
- immersiveengineering:plate_iron × 4（1/3，33.33%）
- minecraft:gold_ingot × 2（1/3，33.33%）

`g_0504`

### 47C101FFFF0232F0 · 地面进阶 · 1 抽

- minecraft:clay_ball × 4（1/3，33.33%）
- minecraft:oak_planks × 4（1/3，33.33%）
- minecraft:sand × 4（1/3，33.33%）

`ground_clay`

### 47C101FFFF0242F0 · 地面进阶 · 1 抽

- minecraft:iron_axe × 1（1/3，33.33%）
- minecraft:iron_pickaxe × 1（1/3，33.33%）
- minecraft:iron_shovel × 1（1/3，33.33%）

`g_0122`

### 47C101FFFF0252F0 · 地面进阶 · 3 抽

- farmersdelight:egg_sandwich × 3（1/2，50.00%）
- minecraft:wheat × 8（1/2，50.00%）

`g_0604`、`g_0613`、`g_1001`

### 47C102FFFF0001F0 · 发射日常 · 2 抽

- actuallyadditions:advanced_coil × 1（2/18，11.11%）
- actuallyadditions:basic_coil × 1（2/18，11.11%）
- adv_rocketry:copper_coil × 1（2/18，11.11%）
- adv_rocketry:fluid_io_circuit_board × 1（3/18，16.67%）
- adv_rocketry:item_io_circuit_board × 1（3/18，16.67%）
- ae2:printed_silicon × 2（2/18，11.11%）
- enderio:double_layer_capacitor × 1（2/18，11.11%）
- enderio:redstone_alloy_ingot × 2（2/18，11.11%）

`l_sample`、`l_upgrade`

### 47C102FFFF0002F0 · 发射进阶 · 1 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- actuallyadditions:basic_coil × 2（1/8，12.50%）
- adv_rocketry:copper_coil × 2（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:ingot_steel × 4（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）

`l_servo`

### 47C102FFFF0003F0 · 发射里程碑 · 1 抽

- actuallyadditions:advanced_coil × 2（2/18，11.11%）
- actuallyadditions:basic_coil × 4（2/18，11.11%）
- adv_rocketry:copper_coil × 4（2/18，11.11%）
- adv_rocketry:fluid_io_circuit_board × 2（3/18，16.67%）
- adv_rocketry:item_io_circuit_board × 2（3/18，16.67%）
- ae2:printed_silicon × 8（2/18，11.11%）
- enderio:double_layer_capacitor × 2（2/18，11.11%）
- enderio:redstone_alloy_ingot × 8（2/18，11.11%）

`launch_exit`

### 47C102FFFF0011F0 · 发射日常 · 4 抽

- actuallyadditions:advanced_coil × 1（3/18，16.67%）
- actuallyadditions:basic_coil × 1（3/18，16.67%）
- enderio:pulsating_alloy_ingot × 1（2/18，11.11%）
- immersiveengineering:ingot_electrum × 1（2/18，11.11%）
- immersiveengineering:ingot_steel × 2（2/18，11.11%）
- immersiveengineering:sheetmetal_steel × 1（2/18，11.11%）
- malum:hallowed_gold_ingot × 1（2/18，11.11%）
- minecraft:gold_ingot × 1（2/18，11.11%）

`solar_ender_cell`、`solar_mixer`、`solar_paradox`、`solar_time_fluid`

### 47C102FFFF0012F0 · 发射进阶 · 3 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- actuallyadditions:basic_coil × 2（1/8，12.50%）
- enderio:conductive_alloy_ingot × 2（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:redstone_alloy_ingot × 4（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）

`arc_octadic`、`beam_crystal`、`beam_interlock`

### 47C102FFFF0021F0 · 发射日常 · 25 抽

- actuallyadditions:advanced_coil × 1（3/18，16.67%）
- actuallyadditions:basic_coil × 1（3/18，16.67%）
- immersiveengineering:ingot_electrum × 1（2/18，11.11%）
- immersiveengineering:ingot_steel × 2（2/18，11.11%）
- immersiveengineering:sheetmetal_steel × 1（2/18，11.11%）
- malum:hallowed_gold_ingot × 1（2/18，11.11%）
- malum:soul_stained_steel_ingot × 1（2/18，11.11%）
- minecraft:gold_ingot × 1（2/18，11.11%）

`solar_coal2`、`solar_coal3`、`solar_coal4`、`solar_eclipse`、`solar_efficiency`、`solar_fluid_gen`、`solar_fuel`、`solar_fuel3`、`solar_fuel4`、`solar_gem`、
`solar_gold`、`solar_goo2`、`solar_goo3`、`solar_heat`、`solar_hotblue`、`solar_hotiron`、`solar_hotred`、`solar_hotvoid`、`solar_nitro`、`solar_oil`、
`solar_polymorph`、`solar_portal`、`solar_reforge`、`solar_seed`、`solar_stand`

### 47C102FFFF0022F0 · 发射进阶 · 1 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- actuallyadditions:basic_coil × 2（1/8，12.50%）
- enderio:conductive_alloy_ingot × 2（1/8，12.50%）
- enderio:redstone_alloy_ingot × 4（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:ingot_steel × 4（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）

`arc_wireless`

### 47C102FFFF0031F0 · 发射日常 · 2 抽

- adv_rocketry:copper_coil × 1（1/8，12.50%）
- enderio:conductive_alloy_ingot × 1（1/8，12.50%）
- enderio:redstone_alloy_ingot × 2（1/8，12.50%）
- immersiveengineering:ingot_electrum × 1（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 1（1/8，12.50%）
- industrialforegoing:plastic × 2（1/8，12.50%）
- minecraft:gold_ingot × 1（1/8，12.50%）
- pneumaticcraft:ingot_iron_compressed × 2（1/8，12.50%）

`l_pressure`、`l_sheets`

### 47C102FFFF0032F0 · 发射进阶 · 1 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- actuallyadditions:basic_coil × 2（1/8，12.50%）
- enderio:conductive_alloy_ingot × 2（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:ingot_steel × 4（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）

`arc_wired`

### 47C102FFFF0041F0 · 发射日常 · 1 抽

- adv_rocketry:copper_coil × 1（1/8，12.50%）
- immersiveengineering:component_iron × 1（1/8，12.50%）
- immersiveengineering:ingot_electrum × 1（1/8，12.50%）
- immersiveengineering:ingot_steel × 2（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 1（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- malum:soul_stained_steel_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 1（1/8，12.50%）

`cargo_advanced_motor`

### 47C102FFFF0042F0 · 发射进阶 · 4 抽

- actuallyadditions:advanced_coil × 1（2/18，11.11%）
- actuallyadditions:basic_coil × 2（2/18，11.11%）
- adv_rocketry:copper_coil × 2（2/18，11.11%）
- adv_rocketry:fluid_io_circuit_board × 1（3/18，16.67%）
- adv_rocketry:item_io_circuit_board × 1（3/18，16.67%）
- ae2:printed_silicon × 4（2/18，11.11%）
- enderio:double_layer_capacitor × 1（2/18，11.11%）
- enderio:redstone_alloy_ingot × 4（2/18，11.11%）

`l_launch`、`l_luna`、`l_relaunch`、`l_return`

### 47C102FFFF0051F0 · 发射日常 · 24 抽

- adv_rocketry:copper_coil × 1（2/17，11.76%）
- adv_rocketry:item_io_circuit_board × 1（3/17，17.65%）
- enderio:conductive_alloy_ingot × 1（2/17，11.76%）
- enderio:redstone_alloy_ingot × 2（2/17，11.76%）
- immersiveengineering:ingot_electrum × 1（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 1（2/17，11.76%）
- industrialforegoing:plastic × 2（2/17，11.76%）
- pneumaticcraft:ingot_iron_compressed × 2（2/17，11.76%）

`cargo_access`、`cargo_advanced_plate`、`cargo_arc`、`cargo_blade`、`cargo_boule`、`cargo_bricks`、`cargo_carbon`、`cargo_check`、`cargo_chips`、`cargo_crucible`、
`cargo_filter`、`cargo_grow`、`cargo_land`、`cargo_liquid`、`cargo_load`、`cargo_lock`、`cargo_probe`、`cargo_saw`、`cargo_scrub`、`cargo_seal`、
`cargo_thermite`、`l_titanium`、`l_track`、`l_whole`

### 47C102FFFF0052F0 · 发射进阶 · 1 抽

- actuallyadditions:advanced_coil × 1（2/17，11.76%）
- actuallyadditions:basic_coil × 2（2/17，11.76%）
- adv_rocketry:copper_coil × 2（2/17，11.76%）
- adv_rocketry:item_io_circuit_board × 1（3/17，17.65%）
- ae2:printed_silicon × 4（2/17，11.76%）
- enderio:conductive_alloy_ingot × 2（2/17，11.76%）
- enderio:double_layer_capacitor × 1（2/17，11.76%）
- enderio:redstone_alloy_ingot × 4（2/17，11.76%）

`l_nav`

### 47C102FFFF0061F0 · 发射日常 · 2 抽

- adv_rocketry:fluid_io_circuit_board × 1（3/17，17.65%）
- enderio:conductive_alloy_ingot × 1（2/17，11.76%）
- enderio:redstone_alloy_ingot × 2（2/17，11.76%）
- immersiveengineering:ingot_electrum × 1（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 1（2/17，11.76%）
- industrialforegoing:plastic × 2（2/17，11.76%）
- minecraft:gold_ingot × 1（2/17，11.76%）
- pneumaticcraft:ingot_iron_compressed × 2（2/17，11.76%）

`l_light`、`l_reactor`

### 47C102FFFF0062F0 · 发射进阶 · 1 抽

- actuallyadditions:advanced_coil × 1（2/17，11.76%）
- actuallyadditions:basic_coil × 2（2/17，11.76%）
- adv_rocketry:copper_coil × 2（2/17，11.76%）
- adv_rocketry:item_io_circuit_board × 1（3/17，17.65%）
- enderio:conductive_alloy_ingot × 2（2/17，11.76%）
- enderio:double_layer_capacitor × 1（2/17，11.76%）
- enderio:redstone_alloy_ingot × 4（2/17，11.76%）
- industrialforegoing:plastic × 4（2/17，11.76%）

`l_inertial`

### 47C102FFFF0071F0 · 发射日常 · 1 抽

- adv_rocketry:item_io_circuit_board × 1（3/17，17.65%）
- immersiveengineering:ingot_electrum × 1（2/17，11.76%）
- immersiveengineering:ingot_steel × 2（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 1（2/17，11.76%）
- industrialforegoing:plastic × 2（2/17，11.76%）
- malum:hallowed_gold_ingot × 1（2/17，11.76%）
- minecraft:gold_ingot × 1（2/17，11.76%）
- pneumaticcraft:ingot_iron_compressed × 2（2/17，11.76%）

`cargo_lathe`

### 47C102FFFF0072F0 · 发射进阶 · 1 抽

- actuallyadditions:advanced_coil × 1（2/17，11.76%）
- actuallyadditions:basic_coil × 2（2/17，11.76%）
- adv_rocketry:copper_coil × 2（2/17，11.76%）
- adv_rocketry:item_io_circuit_board × 1（3/17，17.65%）
- enderio:conductive_alloy_ingot × 2（2/17，11.76%）
- enderio:redstone_alloy_ingot × 4（2/17，11.76%）
- industrialforegoing:plastic × 4（2/17，11.76%）
- pneumaticcraft:ingot_iron_compressed × 4（2/17，11.76%）

`l_engine`

### 47C102FFFF0081F0 · 发射日常 · 40 抽

- ae2:printed_silicon × 2（3/18，16.67%）
- ae2:quartz_fiber × 2（3/18，16.67%）
- immersiveengineering:ingot_electrum × 1（2/18，11.11%）
- immersiveengineering:ingot_steel × 2（2/18，11.11%）
- immersiveengineering:sheetmetal_steel × 1（2/18，11.11%）
- malum:hallowed_gold_ingot × 1（2/18，11.11%）
- malum:soul_stained_steel_ingot × 1（2/18，11.11%）
- minecraft:gold_ingot × 1（2/18，11.11%）

`aether_accelerate`、`aether_access`、`aether_accessor`、`aether_alloy`、`aether_ap`、`aether_array`、`aether_assembler`、`aether_basic`、`aether_bench`、`aether_blank`、
`aether_buffer`、`aether_cell`、`aether_chest`、`aether_condenser`、`aether_controller`、`aether_cpu`、`aether_craft`、`aether_craftcard`、`aether_densecell`、`aether_fluid`、
`aether_fluidcase`、`aether_frame`、`aether_growth`、`aether_hard`、`aether_housing`、`aether_item`、`aether_memory`、`aether_port`、`aether_power`、`aether_provider`、
`aether_reactor`、`aether_receiver`、`aether_red`、`aether_red_charge`、`aether_red_print`、`aether_small`、`aether_storage`、`aether_tool`、`aether_void`、`aether_wireless`

### 47C102FFFF0082F0 · 发射进阶 · 1 抽

- actuallyadditions:advanced_coil × 1（2/17，11.76%）
- actuallyadditions:basic_coil × 2（2/17，11.76%）
- enderio:conductive_alloy_ingot × 2（3/17，17.65%）
- enderio:pulsating_alloy_ingot × 2（2/17，11.76%）
- enderio:redstone_alloy_ingot × 4（2/17，11.76%）
- immersiveengineering:ingot_electrum × 2（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 2（2/17，11.76%）
- minecraft:gold_ingot × 2（2/17，11.76%）

`arc_monitor`

### 47C102FFFF0091F0 · 发射日常 · 19 抽

- ae2:printed_silicon × 2（3/17，17.65%）
- immersiveengineering:component_iron × 1（2/17，11.76%）
- immersiveengineering:ingot_electrum × 1（2/17，11.76%）
- immersiveengineering:ingot_steel × 2（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 1（2/17，11.76%）
- malum:hallowed_gold_ingot × 1（2/17，11.76%）
- malum:soul_stained_steel_ingot × 1（2/17，11.76%）
- minecraft:gold_ingot × 1（2/17，11.76%）

`aether_annihilate`、`aether_charge`、`aether_charger`、`aether_dense`、`aether_dust`、`aether_emitter`、`aether_export`、`aether_fiber`、`aether_fluix`、`aether_glass`、
`aether_gold`、`aether_import`、`aether_interface`、`aether_monitor`、`aether_p2p`、`aether_printed_calc`、`aether_printed_eng`、`aether_smart`、`aether_threshold`

### 47C102FFFF0092F0 · 发射进阶 · 2 抽

- actuallyadditions:advanced_coil × 1（3/18，16.67%）
- actuallyadditions:basic_coil × 2（3/18，16.67%）
- enderio:conductive_alloy_ingot × 2（2/18，11.11%）
- enderio:double_layer_capacitor × 1（2/18，11.11%）
- enderio:redstone_alloy_ingot × 4（2/18，11.11%）
- immersiveengineering:ingot_electrum × 2（2/18，11.11%）
- immersiveengineering:sheetmetal_steel × 2（2/18，11.11%）
- minecraft:gold_ingot × 2（2/18，11.11%）

`solar_hybrid`、`solar_niotic_cap`

### 47C102FFFF00A1F0 · 发射日常 · 2 抽

- enderio:conductive_alloy_ingot × 1（1/8，12.50%）
- enderio:redstone_alloy_ingot × 2（1/8，12.50%）
- immersiveengineering:ingot_electrum × 1（1/8，12.50%）
- immersiveengineering:ingot_steel × 2（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 1（1/8，12.50%）
- industrialforegoing:plastic × 2（1/8，12.50%）
- minecraft:gold_ingot × 1（1/8，12.50%）
- pneumaticcraft:ingot_iron_compressed × 2（1/8，12.50%）

`l_fueling`、`l_seat`

### 47C102FFFF00A2F0 · 发射进阶 · 5 抽

- actuallyadditions:advanced_coil × 1（3/18，16.67%）
- actuallyadditions:basic_coil × 2（3/18，16.67%）
- enderio:pulsating_alloy_ingot × 2（2/18，11.11%）
- immersiveengineering:ingot_electrum × 2（2/18，11.11%）
- immersiveengineering:ingot_steel × 4（2/18，11.11%）
- immersiveengineering:sheetmetal_steel × 2（2/18，11.11%）
- malum:hallowed_gold_ingot × 1（2/18，11.11%）
- minecraft:gold_ingot × 2（2/18，11.11%）

`solar_ender_core`、`solar_energy`、`solar_gate`、`solar_swap`、`solar_time`

### 47C102FFFF00B1F0 · 发射日常 · 31 抽

- enderio:conductive_alloy_ingot × 1（1/8，12.50%）
- enderio:redstone_alloy_ingot × 2（1/8，12.50%）
- immersiveengineering:ingot_electrum × 1（1/8，12.50%）
- immersiveengineering:ingot_steel × 2（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 1（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- malum:soul_stained_steel_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 1（1/8，12.50%）

`arc_bound`、`arc_chain`、`arc_chassis`、`arc_electrode`、`arc_engine`、`arc_farm`、`arc_hot`、`arc_logic`、`arc_resonator`、`arc_slice`、
`arc_soul`、`arc_spawn`、`arc_vial`、`forge_pack`、`l_board`、`spirit_base`、`spirit_capture`、`spirit_cell`、`spirit_copper`、`spirit_dust`、
`spirit_enchant_liquid`、`spirit_fluid`、`spirit_fuel`、`spirit_guide`、`spirit_infuser`、`spirit_plates`、`spirit_press`、`spirit_prism`、`spirit_shape`、`spirit_shards`、
`spirit_tears`

### 47C102FFFF00B2F0 · 发射进阶 · 14 抽

- actuallyadditions:advanced_coil × 1（3/18，16.67%）
- actuallyadditions:basic_coil × 2（3/18，16.67%）
- immersiveengineering:ingot_electrum × 2（2/18，11.11%）
- immersiveengineering:ingot_steel × 4（2/18，11.11%）
- immersiveengineering:sheetmetal_steel × 2（2/18，11.11%）
- malum:hallowed_gold_ingot × 1（2/18，11.11%）
- malum:soul_stained_steel_ingot × 1（2/18，11.11%）
- minecraft:gold_ingot × 2（2/18，11.11%）

`solar_advanced`、`solar_blazing`、`solar_catalyst`、`solar_empowerer`、`solar_generator`、`solar_goo4`、`solar_hardened`、`solar_hotdiamond`、`solar_hotgreen`、`solar_large`、
`solar_niotic`、`solar_rod`、`solar_spirit`、`solar_steel`

### 47C102FFFF00C1F0 · 发射日常 · 9 抽

- enderio:conductive_alloy_ingot × 1（1/8，12.50%）
- immersiveengineering:component_iron × 1（1/8，12.50%）
- immersiveengineering:ingot_electrum × 1（1/8，12.50%）
- immersiveengineering:ingot_steel × 2（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 1（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- malum:soul_stained_steel_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 1（1/8，12.50%）

`arc_batch`、`arc_binder`、`arc_bio`、`arc_biosteel`、`arc_construction`、`arc_crude`、`arc_energy`、`arc_insulation`、`arc_smelt_upgrade`

### 47C102FFFF00C2F0 · 发射进阶 · 1 抽

- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- enderio:conductive_alloy_ingot × 2（1/8，12.50%）
- enderio:redstone_alloy_ingot × 4（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- industrialforegoing:plastic × 4（1/8，12.50%）
- pneumaticcraft:ingot_iron_compressed × 4（1/8，12.50%）

`matter_alloy`

### 47C102FFFF00D1F0 · 发射日常 · 6 抽

- enderio:conductive_alloy_ingot × 1（3/17，17.65%）
- enderio:redstone_alloy_ingot × 2（2/17，11.76%）
- immersiveengineering:ingot_electrum × 1（2/17，11.76%）
- immersiveengineering:ingot_steel × 2（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 1（2/17，11.76%）
- malum:hallowed_gold_ingot × 1（2/17，11.76%）
- malum:soul_stained_steel_ingot × 1（2/17，11.76%）
- minecraft:gold_ingot × 1（2/17，11.76%）

`arc_base`、`arc_bundle`、`arc_mux`、`arc_post`、`arc_solder`、`arc_wire`

### 47C102FFFF00D2F0 · 发射进阶 · 3 抽

- adv_rocketry:copper_coil × 2（1/8，12.50%）
- enderio:conductive_alloy_ingot × 2（1/8，12.50%）
- enderio:redstone_alloy_ingot × 4（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- industrialforegoing:plastic × 4（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）
- pneumaticcraft:ingot_iron_compressed × 4（1/8，12.50%）

`l_oxygen`、`l_rolling`、`l_tanks`

### 47C102FFFF00E1F0 · 发射日常 · 3 抽

- enderio:pulsating_alloy_ingot × 1（1/8，12.50%）
- immersiveengineering:component_iron × 1（1/8，12.50%）
- immersiveengineering:ingot_electrum × 1（1/8，12.50%）
- immersiveengineering:ingot_steel × 2（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 1（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- malum:soul_stained_steel_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 1（1/8，12.50%）

`arc_adamant`、`arc_gem`、`roots_remote`

### 47C102FFFF00E2F0 · 发射进阶 · 1 抽

- adv_rocketry:copper_coil × 2（1/8，12.50%）
- immersiveengineering:component_iron × 2（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:ingot_steel × 4（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- malum:soul_stained_steel_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）

`cargo_motor`

### 47C102FFFF00F1F0 · 发射日常 · 149 抽

- immersiveengineering:component_iron × 1（1/8，12.50%）
- immersiveengineering:ingot_electrum × 1（1/8，12.50%）
- immersiveengineering:ingot_steel × 2（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 1（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- malum:soul_stained_steel_ingot × 1（1/8，12.50%）
- minecraft:copper_ingot × 2（1/8，12.50%）
- minecraft:gold_ingot × 1（1/8，12.50%）

`aether_silicon`、`arc_battery`、`arc_coil`、`arc_composite`、`arc_conductive`、`arc_crush`、`arc_enderic`、`arc_foundry`、`arc_itempipe`、`arc_pipe`、
`arc_plating`、`arc_pulsating`、`arc_pump`、`arc_ref_module`、`arc_refinery`、`arc_sheet`、`arc_support`、`arc_tank`、`cargo_coil`、`cargo_concrete`、
`cargo_fan`、`cargo_lens`、`cargo_linker`、`cargo_monitor`、`cargo_photocell`、`cargo_sensor`、`cargo_solar`、`cargo_sun`、`forge_aerial`、`forge_batch`、
`forge_benzol`、`forge_bundle`、`forge_cable`、`forge_coal`、`forge_core`、`forge_cut`、`forge_disk`、`forge_frame`、`forge_fuel`、`forge_graphite`、
`forge_grip`、`forge_hook`、`forge_hopper`、`forge_hot`、`forge_interface`、`forge_kiln`、`forge_kit`、`forge_latch`、`forge_lube`、`forge_melt`、
`forge_meter`、`forge_mw`、`forge_panel`、`forge_petcoke`、`forge_power`、`forge_probe`、`forge_processor`、`forge_rad`、`forge_salt`、`forge_seal`、
`forge_shield`、`forge_siren`、`forge_slurry`、`forge_span`、`forge_switch`、`forge_table`、`forge_timer`、`forge_tube`、`forge_water`、`grid_cable`、
`grid_config`、`grid_controller`、`l_ferricore`、`l_fibre`、`l_frame`、`l_goo`、`l_grains`、`l_plastic`、`l_resin`、`l_sag`、
`l_smelter`、`l_solar`、`logic_analog`、`logic_battery`、`logic_bench`、`logic_blanks`、`logic_cabinet`、`logic_cards`、`logic_collector`、`logic_compact`、
`logic_counter`、`logic_counter_module`、`logic_cpu`、`logic_crystal`、`logic_destination`、`logic_drawer`、`logic_ender`、`logic_filter`、`logic_filtering`、`logic_fluid_port`、
`logic_fluid_reader`、`logic_fluid_receive`、`logic_fluid_send`、`logic_hopper`、`logic_inv`、`logic_item_port`、`logic_item_reader`、`logic_level`、`logic_memory`、`logic_panel`、
`logic_pipe`、`logic_program`、`logic_receive`、`logic_recipe`、`logic_sequencer`、`logic_storage`、`logic_terminal`、`logic_variables`、`logic_wire`、`matter_crystal`、
`press_compressed`、`press_extract`、`press_frame`、`press_latex`、`press_plastic`、`press_rubber`、`roots_power`、`roots_pump`、`solar_array`、`solar_blank`、
`solar_case`、`solar_coal`、`solar_pane`、`solar_rod_stock`、`solar_template`、`solar_tiny`、`spirit_chamber`、`spirit_conveyor`、`spirit_directive`、`spirit_fan`、
`spirit_hopper`、`spirit_learner`、`spirit_loot`、`spirit_model`、`spirit_mould`、`spirit_prediction`、`spirit_saw`、`spirit_spikes`、`spirit_tank`

### 47C102FFFF00F2F0 · 发射进阶 · 2 抽

- adv_rocketry:copper_coil × 2（2/17，11.76%）
- adv_rocketry:fluid_io_circuit_board × 1（3/17，17.65%）
- enderio:conductive_alloy_ingot × 2（2/17，11.76%）
- enderio:redstone_alloy_ingot × 4（2/17，11.76%）
- immersiveengineering:ingot_electrum × 2（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 2（2/17，11.76%）
- industrialforegoing:plastic × 4（2/17，11.76%）
- pneumaticcraft:ingot_iron_compressed × 4（2/17，11.76%）

`l_reserve`、`l_suit`

### 47C102FFFF0101F0 · 发射日常 · 2 抽

- immersiveengineering:component_iron × 1（2/17，11.76%）
- immersiveengineering:ingot_electrum × 1（2/17，11.76%）
- immersiveengineering:ingot_steel × 2（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 1（2/17，11.76%）
- malum:hallowed_gold_ingot × 1（2/17，11.76%）
- malum:soul_stained_steel_ingot × 1（2/17，11.76%）
- minecraft:gold_ingot × 1（2/17，11.76%）
- pneumaticcraft:ingot_iron_compressed × 2（3/17，17.65%）

`press_gauge`、`press_wall`

### 47C102FFFF0102F0 · 发射进阶 · 4 抽

- adv_rocketry:copper_coil × 2（2/17，11.76%）
- adv_rocketry:item_io_circuit_board × 1（3/17，17.65%）
- enderio:conductive_alloy_ingot × 2（2/17，11.76%）
- enderio:redstone_alloy_ingot × 4（2/17，11.76%）
- immersiveengineering:ingot_electrum × 2（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 2（2/17，11.76%）
- industrialforegoing:plastic × 4（2/17，11.76%）
- pneumaticcraft:ingot_iron_compressed × 4（2/17，11.76%）

`cargo_lensblock`、`cargo_vent`、`cargo_wafer`、`l_precise`

### 47C102FFFF0111F0 · 发射日常 · 26 抽

- immersiveengineering:ingot_electrum × 1（1/8，12.50%）
- immersiveengineering:ingot_steel × 2（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 1（1/8，12.50%）
- industrialforegoing:plastic × 2（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- malum:soul_stained_steel_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 1（1/8，12.50%）
- pneumaticcraft:ingot_iron_compressed × 2（1/8，12.50%）

`atom_air`、`atom_boiler`、`atom_driver`、`atom_dropper`、`atom_dynamic`、`atom_heat`、`atom_paxel`、`atom_tank`、`atom_tower`、`cargo_cable`、
`cargo_control`、`cargo_panel`、`l_hose`、`logic_cable`、`logic_controller`、`logic_dish`、`logic_energy`、`logic_flow`、`logic_manifold`、`logic_monitor`、
`logic_proxy`、`logic_pump`、`logic_radio`、`logic_router`、`logic_socket`、`logic_tank`

### 47C102FFFF0112F0 · 发射进阶 · 1 抽

- adv_rocketry:fluid_io_circuit_board × 1（3/17，17.65%）
- enderio:conductive_alloy_ingot × 2（2/17，11.76%）
- enderio:redstone_alloy_ingot × 4（2/17，11.76%）
- immersiveengineering:ingot_electrum × 2（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 2（2/17，11.76%）
- industrialforegoing:plastic × 4（2/17，11.76%）
- minecraft:gold_ingot × 2（2/17，11.76%）
- pneumaticcraft:ingot_iron_compressed × 4（2/17，11.76%）

`l_electro`

### 47C102FFFF0121F0 · 发射日常 · 52 抽

- immersiveengineering:ingot_electrum × 1（2/18，11.11%）
- immersiveengineering:ingot_steel × 2（2/18，11.11%）
- immersiveengineering:sheetmetal_steel × 1（2/18，11.11%）
- industrialforegoing:plastic × 2（3/18，16.67%）
- malum:hallowed_gold_ingot × 1（2/18，11.11%）
- malum:soul_stained_steel_ingot × 1（2/18，11.11%）
- minecraft:gold_ingot × 1（2/18，11.11%）
- pneumaticcraft:ingot_iron_compressed × 2（3/18，16.67%）

`press_acid`、`press_bed`、`press_bit`、`press_blade`、`press_blank`、`press_can`、`press_capacitor`、`press_cell`、`press_compost`、`press_controller`、
`press_cylinder`、`press_dissolve`、`press_drill`、`press_drillcode`、`press_drillcore`、`press_engine`、`press_etcher`、`press_feeder`、`press_fertilizer`、`press_film`、
`press_fluid`、`press_flux`、`press_frame2`、`press_fuel`、`press_gear2`、`press_harvester`、`press_heat`、`press_laser`、`press_lens`、`press_mask`、
`press_matrix`、`press_melt`、`press_meter`、`press_ore`、`press_pink`、`press_platform`、`press_precision`、`press_regulator`、`press_rotor`、`press_safety`、
`press_sculk`、`press_sewer`、`press_simple`、`press_sludge`、`press_sower`、`press_stasis`、`press_station`、`press_supreme`、`press_tank`、`press_transistor`、
`press_wafer`、`press_wither`

### 47C102FFFF0122F0 · 发射进阶 · 1 抽

- adv_rocketry:fluid_io_circuit_board × 1（3/17，17.65%）
- immersiveengineering:ingot_electrum × 2（2/17，11.76%）
- immersiveengineering:ingot_steel × 4（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 2（2/17，11.76%）
- industrialforegoing:plastic × 4（2/17，11.76%）
- malum:hallowed_gold_ingot × 1（2/17，11.76%）
- minecraft:gold_ingot × 2（2/17，11.76%）
- pneumaticcraft:ingot_iron_compressed × 4（2/17，11.76%）

`cargo_fluids`

### 47C102FFFF0131F0 · 发射日常 · 2 抽

- immersivegeology:raw_fire_clay × 2（1/6，16.67%）
- immersivegeology:refractory_brick × 2（1/6，16.67%）
- minecraft:clay_ball × 2（1/6，16.67%）
- minecraft:copper_ingot × 2（1/6，16.67%）
- minecraft:oak_planks × 2（1/6，16.67%）
- minecraft:sand × 2（1/6，16.67%）

`roots_gps`、`roots_radio`

### 47C102FFFF0132F0 · 发射进阶 · 1 抽

- adv_rocketry:item_io_circuit_board × 1（3/17，17.65%）
- immersiveengineering:ingot_electrum × 2（2/17，11.76%）
- immersiveengineering:ingot_steel × 4（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 2（2/17，11.76%）
- industrialforegoing:plastic × 4（2/17，11.76%）
- malum:hallowed_gold_ingot × 1（2/17，11.76%）
- minecraft:gold_ingot × 2（2/17，11.76%）
- pneumaticcraft:ingot_iron_compressed × 4（2/17，11.76%）

`cargo_items`

### 47C102FFFF0141F0 · 发射日常 · 13 抽

- immersivegeology:raw_fire_clay × 2（1/6，16.67%）
- immersivegeology:refractory_brick × 2（1/6，16.67%）
- minecraft:clay_ball × 2（1/6，16.67%）
- minecraft:gold_ingot × 1（1/6，16.67%）
- minecraft:oak_planks × 2（1/6，16.67%）
- minecraft:sand × 2（1/6，16.67%）

`spirit_archive`、`spirit_deep`、`spirit_diode`、`spirit_enchant`、`spirit_ether`、`spirit_flesh`、`spirit_lantern`、`spirit_lens`、`spirit_shelf`、`spirit_slate`、
`spirit_socket`、`spirit_spawner_rune`、`spirit_tissue`

### 47C102FFFF0142F0 · 发射进阶 · 5 抽

- ae2:printed_silicon × 4（3/18，16.67%）
- ae2:quartz_fiber × 4（3/18，16.67%）
- immersiveengineering:ingot_electrum × 2（2/18，11.11%）
- immersiveengineering:ingot_steel × 4（2/18，11.11%）
- immersiveengineering:sheetmetal_steel × 2（2/18，11.11%）
- malum:hallowed_gold_ingot × 1（2/18，11.11%）
- malum:soul_stained_steel_ingot × 1（2/18，11.11%）
- minecraft:gold_ingot × 2（2/18，11.11%）

`aether_cable`、`aether_drive`、`aether_encoder`、`aether_fe`、`l_me`

### 47C102FFFF0151F0 · 发射日常 · 3 抽

- immersivegeology:raw_fire_clay × 2（1/5，20.00%）
- immersivegeology:refractory_brick × 2（1/5，20.00%）
- minecraft:clay_ball × 2（1/5，20.00%）
- minecraft:oak_planks × 2（1/5，20.00%）
- minecraft:sand × 2（1/5，20.00%）

`g_0506`、`g_0517`、`g_0518`

### 47C102FFFF0152F0 · 发射进阶 · 4 抽

- ae2:printed_silicon × 4（3/17，17.65%）
- immersiveengineering:component_iron × 2（2/17，11.76%）
- immersiveengineering:ingot_electrum × 2（2/17，11.76%）
- immersiveengineering:ingot_steel × 4（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 2（2/17，11.76%）
- malum:hallowed_gold_ingot × 1（2/17，11.76%）
- malum:soul_stained_steel_ingot × 1（2/17，11.76%）
- minecraft:gold_ingot × 2（2/17，11.76%）

`aether_combo`、`aether_cores`、`aether_masks`、`l_logic`

### 47C102FFFF0161F0 · 发射日常 · 1 抽

- farmersdelight:egg_sandwich × 2（1/2，50.00%）
- minecraft:wheat × 4（1/2，50.00%）

`g_0520`

### 47C102FFFF0162F0 · 发射进阶 · 2 抽

- enderio:conductive_alloy_ingot × 2（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:redstone_alloy_ingot × 4（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:ingot_steel × 4（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）

`arc_accel_motor`、`arc_bank`

### 47C102FFFF0172F0 · 发射进阶 · 2 抽

- enderio:conductive_alloy_ingot × 2（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 2（1/8，12.50%）
- enderio:redstone_alloy_ingot × 4（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:ingot_steel × 4（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）

`matter_battery_high`、`matter_magnet`

### 47C102FFFF0182F0 · 发射进阶 · 4 抽

- enderio:conductive_alloy_ingot × 2（1/8，12.50%）
- enderio:redstone_alloy_ingot × 4（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:ingot_steel × 4（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- industrialforegoing:plastic × 4（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）
- pneumaticcraft:ingot_iron_compressed × 4（1/8，12.50%）

`l_builder`、`l_pad`、`l_projector`、`l_structure`

### 47C102FFFF0192F0 · 发射进阶 · 25 抽

- enderio:conductive_alloy_ingot × 2（1/8，12.50%）
- enderio:redstone_alloy_ingot × 4（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:ingot_steel × 4（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- malum:soul_stained_steel_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）

`arc_binder_machine`、`arc_double`、`arc_ring`、`arc_sensor`、`forge_grid`、`forge_stepup`、`l_bank`、`l_line`、`l_ore`、`l_press`、
`l_processor`、`l_vessel`、`ref_bank`、`ref_line`、`ref_ore`、`ref_press`、`ref_vessel`、`s_accelerator`、`spirit_dye`、`spirit_factory`、
`spirit_foil`、`spirit_forge`、`spirit_frame`、`spirit_ports`、`spirit_primary`

### 47C102FFFF01A2F0 · 发射进阶 · 5 抽

- enderio:conductive_alloy_ingot × 2（1/8，12.50%）
- immersiveengineering:component_iron × 2（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:ingot_steel × 4（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- malum:soul_stained_steel_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）

`arc_charger`、`arc_film`、`arc_fluid`、`beam_stock`、`l_red`

### 47C102FFFF01B2F0 · 发射进阶 · 5 抽

- enderio:conductive_alloy_ingot × 2（3/17，17.65%）
- enderio:redstone_alloy_ingot × 4（2/17，11.76%）
- immersiveengineering:ingot_electrum × 2（2/17，11.76%）
- immersiveengineering:ingot_steel × 4（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 2（2/17，11.76%）
- malum:hallowed_gold_ingot × 1（2/17，11.76%）
- malum:soul_stained_steel_ingot × 1（2/17，11.76%）
- minecraft:gold_ingot × 2（2/17，11.76%）

`arc_colored`、`arc_diode`、`arc_item_filter`、`arc_pulse`、`arc_sort`

### 47C102FFFF01C2F0 · 发射进阶 · 1 抽

- enderio:pulsating_alloy_ingot × 2（1/8，12.50%）
- immersiveengineering:component_iron × 2（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:ingot_steel × 4（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- malum:soul_stained_steel_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）

`roots_transmit`

### 47C102FFFF01D2F0 · 发射进阶 · 1 抽

- enderio:pulsating_alloy_ingot × 2（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:ingot_steel × 4（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- malum:soul_stained_steel_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）
- oritech:adamant_ingot × 2（1/8，12.50%）

`arc_lens`

### 47C102FFFF01E2F0 · 发射进阶 · 49 抽

- immersiveengineering:component_iron × 2（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:ingot_steel × 4（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- malum:soul_stained_steel_ingot × 1（1/8，12.50%）
- minecraft:copper_ingot × 4（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）

`arc_filter`、`arc_fuel`、`forge_distill`、`forge_drill`、`forge_feed`、`forge_gear`、`forge_h2`、`forge_hj`、`forge_jack`、`forge_lift`、
`forge_pump`、`forge_saw`、`forge_step`、`forge_tank`、`forge_winding`、`grid_bank`、`grid_furnator`、`grid_magmator`、`grid_thermal`、`l_cap`、
`l_flux`、`l_inscriber`、`l_machines`、`l_motor`、`l_stock`、`logic_assembler`、`logic_dispatch`、`logic_electro`、`logic_link`、`logic_manual`、
`logic_ports`、`logic_sorter`、`logic_stock`、`logic_transfer`、`matter_battery`、`matter_hull`、`roots_farm`、`solar_cable`、`solar_cap`、`solar_cell`、
`solar_orb`、`solar_panel`、`solar_paste`、`solar_rack`、`spirit_center`、`spirit_looting`、`spirit_print`、`spirit_solid`、`spirit_xp`

### 47C102FFFF01F2F0 · 发射进阶 · 1 抽

- immersiveengineering:component_iron × 2（2/17，11.76%）
- immersiveengineering:ingot_electrum × 2（2/17，11.76%）
- immersiveengineering:ingot_steel × 4（2/17，11.76%）
- immersiveengineering:sheetmetal_steel × 2（2/17，11.76%）
- malum:hallowed_gold_ingot × 1（2/17，11.76%）
- malum:soul_stained_steel_ingot × 1（2/17，11.76%）
- minecraft:gold_ingot × 2（2/17，11.76%）
- pneumaticcraft:ingot_iron_compressed × 4（3/17，17.65%）

`press_gear`

### 47C102FFFF0202F0 · 发射进阶 · 7 抽

- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:ingot_steel × 4（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- industrialforegoing:plastic × 4（1/8，12.50%）
- malum:hallowed_gold_ingot × 1（1/8，12.50%）
- malum:soul_stained_steel_ingot × 1（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）
- pneumaticcraft:ingot_iron_compressed × 4（1/8，12.50%）

`cargo_cell`、`cargo_power`、`cargo_sort`、`cargo_valve`、`l_seal`、`logic_tower`、`matter_casing`

### 47C102FFFF0212F0 · 发射进阶 · 14 抽

- immersiveengineering:ingot_electrum × 2（2/18，11.11%）
- immersiveengineering:ingot_steel × 4（2/18，11.11%）
- immersiveengineering:sheetmetal_steel × 2（2/18，11.11%）
- industrialforegoing:plastic × 4（3/18，16.67%）
- malum:hallowed_gold_ingot × 1（2/18，11.11%）
- malum:soul_stained_steel_ingot × 1（2/18，11.11%）
- minecraft:gold_ingot × 2（2/18，11.11%）
- pneumaticcraft:ingot_iron_compressed × 4（3/18，16.67%）

`press_advanced`、`press_advancedair`、`press_arms`、`press_bio`、`press_board`、`press_chamber`、`press_compressor`、`press_etched`、`press_ether`、`press_plant`、
`press_program`、`press_slaughter`、`press_tube`、`press_uv`

### 47C102FFFF0222F0 · 发射进阶 · 2 抽

- immersivegeology:raw_fire_clay × 4（1/6，16.67%）
- immersivegeology:refractory_brick × 4（1/6，16.67%）
- minecraft:clay_ball × 4（1/6，16.67%）
- minecraft:gold_ingot × 2（1/6，16.67%）
- minecraft:oak_planks × 4（1/6，16.67%）
- minecraft:sand × 4（1/6，16.67%）

`spirit_catalyzer`、`spirit_diffuser`

### 47C102FFFF0232F0 · 发射进阶 · 1 抽

- immersivegeology:raw_fire_clay × 4（1/5，20.00%）
- immersivegeology:refractory_brick × 4（1/5，20.00%）
- minecraft:clay_ball × 4（1/5，20.00%）
- minecraft:oak_planks × 4（1/5，20.00%）
- minecraft:sand × 4（1/5，20.00%）

`g_0507`

### 47C102FFFF0242F0 · 发射进阶 · 2 抽

- farmersdelight:egg_sandwich × 3（1/2，50.00%）
- minecraft:wheat × 8（1/2，50.00%）

`g_0508`、`g_0519`

### 47C103FFFF0001F0 · 深空日常 · 3 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- actuallyadditions:basic_coil × 1（1/8，12.50%）
- adv_rocketry:copper_coil × 1（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:printed_silicon × 2（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 1（1/8，12.50%）

`matter_heavy_pipe`、`matter_pipe`、`matter_plasma`

### 47C103FFFF0002F0 · 深空进阶 · 4 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- actuallyadditions:basic_coil × 2（1/8，12.50%）
- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:printed_silicon × 4（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 2（1/8，12.50%）

`matter_batch_magnets`、`matter_container`、`matter_receiver`、`shipping_radio`

### 47C103FFFF0003F0 · 深空里程碑 · 1 抽

- adv_rocketry:advanced_circuit × 4（1/8，12.50%）
- adv_rocketry:advanced_circuit_plate × 4（1/8，12.50%）
- adv_rocketry:copper_coil × 4（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 2（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 2（1/8，12.50%）
- mekanism:alloy_infused × 8（1/8，12.50%）
- mekanism:basic_control_circuit × 4（1/8，12.50%）
- oritech:silicon_wafer × 8（1/8，12.50%）

`orbital_exit`

### 47C103FFFF0011F0 · 深空日常 · 31 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- actuallyadditions:basic_coil × 1（1/8，12.50%）
- adv_rocketry:copper_coil × 1（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:printed_silicon × 2（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:redstone_alloy_ingot × 2（1/8，12.50%）

`astro_panels`、`astro_repeat`、`c_flash`、`c_frame`、`c_imbue`、`c_lens`、`c_link`、`c_litherite`、`c_modifier`、`c_panels`、
`cargo_cpu`、`cargo_diode`、`cargo_grind`、`cargo_memory`、`cargo_raw_lens`、`cargo_solar_controller`、`cargo_sun_cell`、`d_bus`、`d_chip`、`d_data`、
`d_hatch`、`d_logic`、`d_observe`、`d_terminal`、`power_strike`、`ref_melt`、`s_ingot`、`s_plan`、`shipping_copy`、`shipping_desk`、
`shipping_tank`

### 47C103FFFF0012F0 · 深空进阶 · 33 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- actuallyadditions:basic_coil × 2（1/8，12.50%）
- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:printed_silicon × 4（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:redstone_alloy_ingot × 4（1/8，12.50%）

`astro_cells`、`astro_composition`、`astro_mass`、`astro_research`、`c_assembler`、`c_erodium`、`c_laser`、`c_miner`、`c_ports`、`c_programmer`、
`d_builder`、`d_cut`、`d_link`、`d_panel`、`d_processor`、`d_shell`、`matter_batch_shell`、`matter_contract`、`matter_handle`、`matter_parts`、
`power_beam`、`power_rod`、`power_sail`、`ref_carbon`、`ref_grit`、`ref_lunar`、`ref_residue`、`ref_split`、`s_contact`、`s_gate`、
`shipping_buffer`、`shipping_pair`、`shipping_recover`

### 47C103FFFF0013F0 · 深空里程碑 · 1 抽

- adv_rocketry:advanced_circuit × 4（1/8，12.50%）
- adv_rocketry:advanced_circuit_plate × 4（1/8，12.50%）
- advanced_ae:quantum_processor × 2（1/8，12.50%）
- extendedae:entro_ingot × 4（1/8，12.50%）
- extendedcrafting:black_iron_ingot × 4（1/8，12.50%）
- extendedcrafting:crystaltine_ingot × 2（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 4（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier2 × 2（1/8，12.50%）

`deep_exit`

### 47C103FFFF0021F0 · 深空日常 · 3 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- adv_rocketry:advanced_circuit × 1（1/8，12.50%）
- adv_rocketry:advanced_circuit_plate × 1（1/8，12.50%）
- adv_rocketry:copper_coil × 1（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:printed_silicon × 2（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）

`orbital_dock`、`orbital_glass`、`orbital_pack`

### 47C103FFFF0022F0 · 深空进阶 · 1 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- actuallyadditions:basic_coil × 2（1/8，12.50%）
- enderio:conductive_alloy_ingot × 2（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 2（1/8，12.50%）
- enderio:redstone_alloy_ingot × 4（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）

`solar_quantum_part`

### 47C103FFFF0023F0 · 深空里程碑 · 1 抽

- adv_rocketry:advanced_circuit × 4（3/18，16.67%）
- adv_rocketry:advanced_circuit_plate × 4（3/18，16.67%）
- advanced_ae:quantum_processor × 2（2/18，11.11%）
- extendedae:entro_ingot × 4（2/18，11.11%）
- extendedcrafting:black_iron_ingot × 4（2/18，11.11%）
- extendedcrafting:crystaltine_ingot × 2（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier1 × 4（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier2 × 2（2/18，11.11%）

`astro_exit`

### 47C103FFFF0031F0 · 深空日常 · 2 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- adv_rocketry:copper_coil × 1（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:printed_silicon × 2（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 1（1/8，12.50%）
- oritech:adamant_ingot × 1（1/8，12.50%）

`s_basic`、`s_wafer`

### 47C103FFFF0032F0 · 深空进阶 · 1 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- actuallyadditions:basic_coil × 2（1/8，12.50%）
- enderio:conductive_alloy_ingot × 2（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:redstone_alloy_ingot × 4（1/8，12.50%）
- immersiveengineering:ingot_electrum × 2（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 2（1/8，12.50%）
- minecraft:gold_ingot × 2（1/8，12.50%）

`solar_ultimate`

### 47C103FFFF0033F0 · 深空里程碑 · 1 抽

- adv_rocketry:fluid_io_circuit_board × 2（2/17，11.76%）
- adv_rocketry:item_io_circuit_board × 2（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier1 × 4（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier2 × 2（3/17，17.65%）
- mekanism:advanced_control_circuit × 4（2/17，11.76%）
- mekanism:alloy_infused × 8（2/17，11.76%）
- mekanism:basic_control_circuit × 4（2/17，11.76%）
- oritech:silicon_wafer × 8（2/17，11.76%）

`matter_exit`

### 47C103FFFF0041F0 · 深空日常 · 7 抽

- actuallyadditions:advanced_coil × 1（2/18，11.11%）
- adv_rocketry:advanced_circuit × 1（3/18，16.67%）
- adv_rocketry:advanced_circuit_plate × 1（3/18，16.67%）
- adv_rocketry:copper_coil × 1（2/18，11.11%）
- adv_rocketry:fluid_io_circuit_board × 1（2/18，11.11%）
- adv_rocketry:item_io_circuit_board × 1（2/18，11.11%）
- ae2:printed_silicon × 2（2/18，11.11%）
- enderio:double_layer_capacitor × 1（2/18，11.11%）

`astro_chrome`、`astro_emitters`、`astro_liftkit`、`astro_optics`、`astro_pairchip`、`astro_seed`、`astro_steps`

### 47C103FFFF0042F0 · 深空进阶 · 6 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- adv_rocketry:advanced_circuit × 2（1/8，12.50%）
- adv_rocketry:advanced_circuit_plate × 2（1/8，12.50%）
- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:printed_silicon × 4（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）

`orbital_air`、`orbital_board`、`orbital_builder`、`orbital_gravity`、`orbital_hatches`、`shipping_core`

### 47C103FFFF0043F0 · 深空里程碑 · 1 抽

- advanced_ae:quantum_processor × 2（3/18，16.67%）
- ae2:engineering_processor × 4（3/18，16.67%）
- crust_to_cosmos:parallel_processor × 2（2/18，11.11%）
- extendedae:entro_ingot × 4（2/18，11.11%）
- extendedcrafting:black_iron_ingot × 4（2/18，11.11%）
- extendedcrafting:crystaltine_ingot × 2（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier1 × 4（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier2 × 2（2/18，11.11%）

`quantum_exit`

### 47C103FFFF0051F0 · 深空日常 · 20 抽

- adv_rocketry:advanced_circuit × 1（1/8，12.50%）
- adv_rocketry:advanced_circuit_plate × 1（1/8，12.50%）
- advanced_ae:quantum_processor × 1（1/8，12.50%）
- extendedae:entro_ingot × 1（1/8，12.50%）
- extendedcrafting:black_iron_ingot × 1（1/8，12.50%）
- extendedcrafting:crystaltine_ingot × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier2 × 1（1/8，12.50%）

`d_awaken`、`d_blanks`、`d_nucleo`、`d_paired`、`d_recycle`、`d_replica`、`d_seed`、`d_sps`、`finale_insert`、`finale_rotor`、
`infinity_antimatter`、`infinity_chemical_cell`、`infinity_fluid`、`infinity_fluid_cell`、`infinity_fluid_exchange`、`infinity_flux`、`infinity_grid`、`infinity_injectors`、`infinity_power_exchange`、`power_shard`

### 47C103FFFF0052F0 · 深空进阶 · 3 抽

- actuallyadditions:advanced_coil × 1（1/8，12.50%）
- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:printed_silicon × 4（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 2（1/8，12.50%）
- oritech:adamant_ingot × 2（1/8，12.50%）

`arc_speed`、`s_forge`、`s_laser`

### 47C103FFFF0053F0 · 深空里程碑 · 1 抽

- ae2:calculation_processor × 4（1/8，12.50%）
- ae2:engineering_processor × 4（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 2（1/8，12.50%）
- mekanism:advanced_control_circuit × 4（1/8，12.50%）
- mekanism:alloy_infused × 8（1/8，12.50%）
- mekanism:alloy_reinforced × 4（1/8，12.50%）
- mekanism:basic_control_circuit × 4（1/8，12.50%）
- mekanism:elite_control_circuit × 2（1/8，12.50%）

`reef_exit`

### 47C103FFFF0061F0 · 深空日常 · 5 抽

- adv_rocketry:advanced_circuit × 1（3/18，16.67%）
- adv_rocketry:advanced_circuit_plate × 1（3/18，16.67%）
- adv_rocketry:copper_coil × 1（2/18，11.11%）
- adv_rocketry:fluid_io_circuit_board × 1（2/18，11.11%）
- adv_rocketry:item_io_circuit_board × 1（2/18，11.11%）
- mekanism:alloy_infused × 2（2/18，11.11%）
- mekanism:basic_control_circuit × 1（2/18，11.11%）
- oritech:silicon_wafer × 2（2/18，11.11%）

`astro_chart`、`astro_map`、`astro_mapper`、`astro_rimekit`、`astro_sensor`

### 47C103FFFF0062F0 · 深空进阶 · 32 抽

- actuallyadditions:advanced_coil × 1（2/18，11.11%）
- adv_rocketry:advanced_circuit × 2（3/18，16.67%）
- adv_rocketry:advanced_circuit_plate × 2（3/18，16.67%）
- adv_rocketry:copper_coil × 2（2/18，11.11%）
- adv_rocketry:fluid_io_circuit_board × 1（2/18，11.11%）
- adv_rocketry:item_io_circuit_board × 1（2/18，11.11%）
- ae2:printed_silicon × 4（2/18，11.11%）
- enderio:double_layer_capacitor × 1（2/18，11.11%）

`astro_array`、`astro_banks`、`astro_barrel`、`astro_base`、`astro_breech`、`astro_bus`、`astro_control`、`astro_firstlight`、`astro_frame`、`astro_glass`、
`astro_guns`、`astro_hold`、`astro_launch`、`astro_loader`、`astro_overflow`、`astro_oxide`、`astro_pair`、`astro_ports`、`astro_power`、`astro_receiver`、
`astro_reserve`、`astro_ruby`、`astro_scrub`、`astro_service`、`astro_sort`、`astro_spare`、`astro_sun`、`astro_tank`、`astro_target`、`astro_unload`、
`astro_uplink`、`astro_wing`

### 47C103FFFF0063F0 · 深空里程碑 · 1 抽

- ae2:calculation_processor × 4（2/18，11.11%）
- ae2:engineering_processor × 4（2/18，11.11%）
- crust_to_cosmos:parallel_processor × 2（2/18，11.11%）
- extendedcrafting:black_iron_ingot × 4（3/18，16.67%）
- extendedcrafting:crystaltine_ingot × 2（3/18，16.67%）
- matteroverdrive:isolinear_circuit_tier1 × 4（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier2 × 2（2/18，11.11%）
- mekanism:elite_control_circuit × 2（2/18，11.11%）

`cosmos_exit`

### 47C103FFFF0071F0 · 深空日常 · 1 抽

- adv_rocketry:advanced_circuit × 1（3/18，16.67%）
- adv_rocketry:advanced_circuit_plate × 1（3/18，16.67%）
- advanced_ae:quantum_processor × 1（2/18，11.11%）
- extendedae:entro_ingot × 1（2/18，11.11%）
- extendedcrafting:black_iron_ingot × 1（2/18，11.11%）
- extendedcrafting:crystaltine_ingot × 1（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier1 × 1（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier2 × 1（2/18，11.11%）

`astro_drive`

### 47C103FFFF0072F0 · 深空进阶 · 2 抽

- adv_rocketry:advanced_circuit × 2（1/8，12.50%）
- adv_rocketry:advanced_circuit_plate × 2（1/8，12.50%）
- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- mekanism:alloy_infused × 4（1/8，12.50%）
- mekanism:basic_control_circuit × 2（1/8，12.50%）
- oritech:silicon_wafer × 4（1/8，12.50%）

`orbital_core`、`orbital_target`

### 47C103FFFF0073F0 · 深空里程碑 · 1 抽

- ae2:calculation_processor × 4（2/18，11.11%）
- ae2:engineering_processor × 4（2/18，11.11%）
- crust_to_cosmos:parallel_processor × 2（2/18，11.11%）
- mekanism:advanced_control_circuit × 4（2/18，11.11%）
- mekanism:alloy_infused × 8（2/18，11.11%）
- mekanism:alloy_reinforced × 4（3/18，16.67%）
- mekanism:basic_control_circuit × 4（2/18，11.11%）
- mekanism:elite_control_circuit × 2（3/18，16.67%）

`stellar_exit`

### 47C103FFFF0081F0 · 深空日常 · 1 抽

- adv_rocketry:copper_coil × 1（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:calculation_processor × 1（1/8，12.50%）
- ae2:engineering_processor × 1（1/8，12.50%）
- mekanism:alloy_infused × 2（1/8，12.50%）
- mekanism:basic_control_circuit × 1（1/8，12.50%）
- oritech:silicon_wafer × 2（1/8，12.50%）

`beam_encode`

### 47C103FFFF0082F0 · 深空进阶 · 32 抽

- adv_rocketry:advanced_circuit × 2（1/8，12.50%）
- adv_rocketry:advanced_circuit_plate × 2（1/8，12.50%）
- advanced_ae:quantum_processor × 1（1/8，12.50%）
- extendedae:entro_ingot × 2（1/8，12.50%）
- extendedcrafting:black_iron_ingot × 2（1/8，12.50%）
- extendedcrafting:crystaltine_ingot × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 2（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier2 × 1（1/8，12.50%）

`d_binary`、`d_coil`、`d_uu`、`finale_arrays`、`finale_batch`、`finale_single`、`infinity_bank`、`infinity_chemical`、`infinity_compressors`、`infinity_core`、
`infinity_power`、`infinity_pressure`、`power_chaos_cap`、`power_chaos_cell`、`power_chaos_core`、`power_chaos_injector`、`power_chaos_modules`、`power_control`、`power_dragon`、`power_dragon_cap`、
`power_dragon_io`、`power_dragon_link`、`power_dragon_module`、`power_dragon_relay`、`power_feed`、`power_frame`、`power_high_storm`、`power_reactor`、`power_ring`、`power_rings`、
`power_rotors`、`solar_photonic`

### 47C103FFFF0083F0 · 深空里程碑 · 1 抽

- ae2:calculation_processor × 4（2/17，11.76%）
- ae2:engineering_processor × 4（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier1 × 4（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier2 × 2（3/17，17.65%）
- mekanism:advanced_control_circuit × 4（2/17，11.76%）
- mekanism:alloy_infused × 8（2/17，11.76%）
- mekanism:basic_control_circuit × 4（2/17，11.76%）
- oritech:silicon_wafer × 8（2/17，11.76%）

`matter_batch_exit`

### 47C103FFFF0091F0 · 深空日常 · 11 抽

- adv_rocketry:copper_coil × 1（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:printed_silicon × 2（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 1（1/8，12.50%）
- mekanism:basic_control_circuit × 1（1/8，12.50%）
- oritech:adamant_ingot × 1（1/8，12.50%）

`atom_array`、`atom_auto`、`atom_belt`、`atom_card`、`atom_formula`、`atom_miner`、`atom_quantum`、`atom_robot`、`atom_sorter`、`atom_transport`、
`matter_mk1`

### 47C103FFFF0092F0 · 深空进阶 · 2 抽

- adv_rocketry:advanced_circuit × 2（1/8，12.50%）
- adv_rocketry:advanced_circuit_plate × 2（1/8，12.50%）
- ae2:calculation_processor × 2（1/8，12.50%）
- ae2:engineering_processor × 2（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- extendedcrafting:black_iron_ingot × 2（1/8，12.50%）
- mekanism:alloy_reinforced × 2（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`power_backup`、`power_link`

### 47C103FFFF00A1F0 · 深空日常 · 17 抽

- adv_rocketry:copper_coil × 1（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:printed_silicon × 2（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 1（1/8，12.50%）
- oritech:adamant_ingot × 1（1/8，12.50%）
- oritech:silicon_wafer × 2（1/8，12.50%）

`atom_crusher`、`atom_cube`、`atom_disperser`、`atom_electrolytic_core`、`atom_filter`、`atom_fuel`、`atom_gold`、`atom_personal`、`atom_press`、`atom_pump`、
`atom_red`、`atom_solar`、`atom_stamp`、`atom_tablet`、`s_engine`、`s_enrich`、`s_shell`

### 47C103FFFF00A2F0 · 深空进阶 · 5 抽

- adv_rocketry:advanced_circuit × 2（1/8，12.50%）
- adv_rocketry:advanced_circuit_plate × 2（1/8，12.50%）
- ae2:calculation_processor × 2（1/8，12.50%）
- ae2:engineering_processor × 2（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 2（1/8，12.50%）
- mekanism:alloy_reinforced × 2（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`power_energy`、`power_module`、`power_wyvern_io`、`power_wyvern_relay`、`shipping_motor`

### 47C103FFFF00B1F0 · 深空日常 · 3 抽

- adv_rocketry:copper_coil × 1（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 1（1/8，12.50%）
- mekanism:basic_control_circuit × 1（1/8，12.50%）
- oritech:adamant_ingot × 1（1/8，12.50%）

`matter_flash`、`matter_holo`、`matter_noise`

### 47C103FFFF00B2F0 · 深空进阶 · 14 抽

- adv_rocketry:advanced_circuit × 2（3/18，16.67%）
- adv_rocketry:advanced_circuit_plate × 2（3/18，16.67%）
- adv_rocketry:copper_coil × 2（2/18，11.11%）
- adv_rocketry:fluid_io_circuit_board × 1（2/18，11.11%）
- adv_rocketry:item_io_circuit_board × 1（2/18，11.11%）
- mekanism:alloy_infused × 4（2/18，11.11%）
- mekanism:basic_control_circuit × 2（2/18，11.11%）
- oritech:silicon_wafer × 4（2/18，11.11%）

`astro_air`、`astro_anchor`、`astro_cold`、`astro_dish`、`astro_ice`、`astro_level`、`astro_methane`、`astro_orbit`、`astro_outward`、`astro_remote`、
`astro_ride`、`astro_scan`、`astro_sea`、`astro_tether`

### 47C103FFFF00C1F0 · 深空日常 · 2 抽

- adv_rocketry:copper_coil × 1（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 1（1/8，12.50%）
- mekanism:basic_control_circuit × 1（1/8，12.50%）
- oritech:adamant_ingot × 1（1/8，12.50%）
- oritech:silicon_wafer × 2（1/8，12.50%）

`s_factory`、`s_infused`

### 47C103FFFF00C2F0 · 深空进阶 · 4 抽

- adv_rocketry:advanced_circuit × 2（3/18，16.67%）
- adv_rocketry:advanced_circuit_plate × 2（3/18，16.67%）
- advanced_ae:quantum_processor × 1（2/18，11.11%）
- extendedae:entro_ingot × 2（2/18，11.11%）
- extendedcrafting:black_iron_ingot × 2（2/18，11.11%）
- extendedcrafting:crystaltine_ingot × 1（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier1 × 2（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier2 × 1（2/18，11.11%）

`astro_cartridge`、`astro_constellation`、`astro_return`、`astro_sample`

### 47C103FFFF00D1F0 · 深空日常 · 5 抽

- adv_rocketry:copper_coil × 1（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 1（1/8，12.50%）
- mekanism:alloy_infused × 2（1/8，12.50%）
- mekanism:basic_control_circuit × 1（1/8，12.50%）
- oritech:adamant_ingot × 1（1/8，12.50%）
- oritech:silicon_wafer × 2（1/8，12.50%）

`s_advanced`、`s_manifold`、`s_me_chemical`、`s_tank`、`s_upgrade`

### 47C103FFFF00D2F0 · 深空进阶 · 1 抽

- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:calculation_processor × 2（1/8，12.50%）
- ae2:engineering_processor × 2（1/8，12.50%）
- mekanism:alloy_infused × 4（1/8，12.50%）
- mekanism:basic_control_circuit × 2（1/8，12.50%）
- oritech:silicon_wafer × 4（1/8，12.50%）

`beam_link`

### 47C103FFFF00E1F0 · 深空日常 · 11 抽

- adv_rocketry:copper_coil × 1（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 1（1/8，12.50%）
- mekanism:alloy_infused × 2（1/8，12.50%）
- mekanism:basic_control_circuit × 1（1/8，12.50%）
- oritech:adamant_ingot × 1（1/8，12.50%）
- oritech:silicon_wafer × 2（1/8，12.50%）

`atom_blade`、`atom_casing`、`atom_cell`、`atom_coil`、`atom_condenser`、`atom_hot`、`atom_joint`、`atom_lithium`、`atom_provider`、`atom_rotor`、
`atom_vent`

### 47C103FFFF00E2F0 · 深空进阶 · 2 抽

- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:printed_silicon × 4（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 2（1/8，12.50%）
- mekanism:basic_control_circuit × 2（1/8，12.50%）
- oritech:adamant_ingot × 2（1/8，12.50%）

`atom_branch`、`atom_qio`

### 47C103FFFF00F1F0 · 深空日常 · 2 抽

- adv_rocketry:copper_coil × 1（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- mekanism:alloy_infused × 2（1/8，12.50%）
- mekanism:alloy_reinforced × 1（1/8，12.50%）
- mekanism:basic_control_circuit × 1（1/8，12.50%）
- oritech:adamant_ingot × 1（1/8，12.50%）
- oritech:silicon_wafer × 2（1/8，12.50%）

`s_atomic`、`s_obsidian`

### 47C103FFFF00F2F0 · 深空进阶 · 7 抽

- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- ae2:printed_silicon × 4（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 2（1/8，12.50%）
- oritech:adamant_ingot × 2（1/8，12.50%）
- oritech:silicon_wafer × 4（1/8，12.50%）

`matter_dilithium`、`power_crate`、`power_ejector`、`power_firstlight`、`power_pack`、`power_receiver`、`s_store`

### 47C103FFFF0101F0 · 深空日常 · 1 抽

- adv_rocketry:copper_coil × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- enderio:conductive_alloy_ingot × 1（1/8，12.50%）
- enderio:redstone_alloy_ingot × 2（1/8，12.50%）
- immersiveengineering:ingot_electrum × 1（1/8，12.50%）
- immersiveengineering:sheetmetal_steel × 1（1/8，12.50%）
- industrialforegoing:plastic × 2（1/8，12.50%）
- pneumaticcraft:ingot_iron_compressed × 2（1/8，12.50%）

`orbital_dilithium`

### 47C103FFFF0102F0 · 深空进阶 · 12 抽

- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 2（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 2（1/8，12.50%）
- mekanism:basic_control_circuit × 2（1/8，12.50%）
- oritech:adamant_ingot × 2（1/8，12.50%）

`matter_base`、`matter_batch_field`、`matter_cable`、`matter_capacity`、`matter_drive`、`matter_field`、`matter_inscriber`、`matter_pad`、`matter_power`、`matter_reserve`、
`matter_security`、`matter_switch`

### 47C103FFFF0111F0 · 深空日常 · 6 抽

- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier2 × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 1（1/8，12.50%）
- mekanism:alloy_infused × 2（1/8，12.50%）
- mekanism:basic_control_circuit × 1（1/8，12.50%）
- oritech:silicon_wafer × 2（1/8，12.50%）

`mill_aluminide`、`mill_casing`、`mill_ports`、`mill_tower_ports`、`mill_tower_ring`、`mill_winding`

### 47C103FFFF0112F0 · 深空进阶 · 1 抽

- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- enderio:double_layer_capacitor × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 2（1/8，12.50%）
- mekanism:basic_control_circuit × 2（1/8，12.50%）
- oritech:adamant_ingot × 2（1/8，12.50%）
- oritech:silicon_wafer × 4（1/8，12.50%）

`s_infuser`

### 47C103FFFF0121F0 · 深空日常 · 1 抽

- adv_rocketry:fluid_io_circuit_board × 1（2/17，11.76%）
- adv_rocketry:item_io_circuit_board × 1（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier1 × 1（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier2 × 1（3/17，17.65%）
- mekanism:advanced_control_circuit × 1（2/17，11.76%）
- mekanism:alloy_infused × 2（2/17，11.76%）
- mekanism:basic_control_circuit × 1（2/17，11.76%）
- oritech:silicon_wafer × 2（2/17，11.76%）

`matter_equalizer`

### 47C103FFFF0122F0 · 深空进阶 · 13 抽

- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- enderio:pulsating_alloy_ingot × 2（1/8，12.50%）
- mekanism:alloy_infused × 4（1/8，12.50%）
- mekanism:basic_control_circuit × 2（1/8，12.50%）
- oritech:adamant_ingot × 2（1/8，12.50%）
- oritech:silicon_wafer × 4（1/8，12.50%）

`beam_wide`、`d_drill`、`d_ship`、`grid_reader`、`grid_wind`、`ref_ammonia`、`ref_chrome`、`ref_lead`、`ref_liquor`、`ref_sort`、
`ref_tin`、`s_ae`、`s_reinforced`

### 47C103FFFF0131F0 · 深空日常 · 8 抽

- advanced_ae:quantum_processor × 1（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- extendedae:entro_ingot × 1（1/8，12.50%）
- extendedcrafting:black_iron_ingot × 1（1/8，12.50%）
- extendedcrafting:crystaltine_ingot × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier2 × 1（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`d_iron`、`d_plate`、`d_prism`、`d_spectrum`、`finale_billets`、`finale_plates`、`ref_gear`、`ref_sheet`

### 47C103FFFF0132F0 · 深空进阶 · 1 抽

- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 2（1/8，12.50%）
- mekanism:advanced_control_circuit × 2（1/8，12.50%）
- mekanism:alloy_infused × 4（1/8，12.50%）
- mekanism:basic_control_circuit × 2（1/8，12.50%）
- oritech:silicon_wafer × 4（1/8，12.50%）

`matter_mk2`

### 47C103FFFF0141F0 · 深空日常 · 8 抽

- ae2:calculation_processor × 1（1/8，12.50%）
- ae2:engineering_processor × 1（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- extendedae:entro_ingot × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 1（1/8，12.50%）
- mekanism:alloy_infused × 2（1/8，12.50%）
- mekanism:alloy_reinforced × 1（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`aether_concurrent`、`aether_concurrent_press`、`aether_cutter`、`aether_ex_molecular`、`aether_ex_provider`、`aether_inscribe`、`aether_io`、`aether_rack`

### 47C103FFFF0142F0 · 深空进阶 · 3 抽

- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 2（1/8，12.50%）
- mekanism:alloy_infused × 4（1/8，12.50%）
- mekanism:alloy_reinforced × 2（1/8，12.50%）
- mekanism:basic_control_circuit × 2（1/8，12.50%）
- oritech:silicon_wafer × 4（1/8，12.50%）

`grid_elite`、`grid_large_wind`、`grid_ultimate`

### 47C103FFFF0151F0 · 深空日常 · 6 抽

- ae2:calculation_processor × 1（1/8，12.50%）
- ae2:engineering_processor × 1（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- extendedcrafting:black_iron_ingot × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier2 × 1（1/8，12.50%）
- mekanism:alloy_reinforced × 1（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`mill_billet`、`mill_duratium`、`mill_iron`、`mill_old_dust`、`mill_steel`、`mill_zinc`

### 47C103FFFF0152F0 · 深空进阶 · 5 抽

- adv_rocketry:copper_coil × 2（1/8，12.50%）
- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 2（1/8，12.50%）
- mekanism:alloy_infused × 4（1/8，12.50%）
- mekanism:basic_control_circuit × 2（1/8，12.50%）
- oritech:adamant_ingot × 2（1/8，12.50%）
- oritech:silicon_wafer × 4（1/8，12.50%）

`atom_induction`、`atom_steam`、`atom_tower_ctrl`、`atom_valve`、`power_buffer`

### 47C103FFFF0161F0 · 深空日常 · 4 抽

- ae2:calculation_processor × 1（1/8，12.50%）
- ae2:engineering_processor × 1（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- extendedcrafting:black_iron_ingot × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 1（1/8，12.50%）
- mekanism:alloy_infused × 2（1/8，12.50%）
- mekanism:alloy_reinforced × 1（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`power_aethium`、`power_ionite`、`power_three`、`power_two`

### 47C103FFFF0162F0 · 深空进阶 · 2 抽

- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- adv_rocketry:item_io_circuit_board × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 2（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier2 × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 2（1/8，12.50%）
- mekanism:alloy_infused × 4（1/8，12.50%）
- mekanism:basic_control_circuit × 2（1/8，12.50%）
- oritech:silicon_wafer × 4（1/8，12.50%）

`mill_frame`、`mill_tower_wall`

### 47C103FFFF0171F0 · 深空日常 · 4 抽

- ae2:calculation_processor × 1（1/8，12.50%）
- ae2:engineering_processor × 1（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier2 × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 1（1/8，12.50%）
- mekanism:alloy_reinforced × 1（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`mill_flux`、`mill_moly`、`mill_nickel`、`mill_wolframite`

### 47C103FFFF0172F0 · 深空进阶 · 1 抽

- adv_rocketry:fluid_io_circuit_board × 1（1/8，12.50%）
- ae2:calculation_processor × 2（1/8，12.50%）
- ae2:engineering_processor × 2（1/8，12.50%）
- mekanism:advanced_control_circuit × 2（1/8，12.50%）
- mekanism:alloy_infused × 4（1/8，12.50%）
- mekanism:alloy_reinforced × 2（1/8，12.50%）
- mekanism:basic_control_circuit × 2（1/8，12.50%）
- oritech:silicon_wafer × 4（1/8，12.50%）

`s_elite`

### 47C103FFFF0181F0 · 深空日常 · 19 抽

- ae2:calculation_processor × 1（1/8，12.50%）
- ae2:engineering_processor × 1（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 1（1/8，12.50%）
- mekanism:alloy_infused × 2（1/8，12.50%）
- mekanism:alloy_reinforced × 1（1/8，12.50%）
- mekanism:basic_control_circuit × 1（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`arc_energite`、`arc_tank_high`、`atom_tool`、`c_coil`、`c_erodium_frame`、`c_erodium_link`、`c_erodium_miner`、`c_injector`、`c_kyronite`、`power_port`、
`power_relay`、`reef_acid`、`reef_alloy`、`reef_concentrate`、`reef_dust`、`reef_iridium`、`reef_stock`、`s_drill`、`s_mass_storage`

### 47C103FFFF0182F0 · 深空进阶 · 13 抽

- adv_rocketry:fluid_io_circuit_board × 1（2/17，11.76%）
- adv_rocketry:item_io_circuit_board × 1（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier1 × 2（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier2 × 1（3/17，17.65%）
- mekanism:advanced_control_circuit × 2（2/17，11.76%）
- mekanism:alloy_infused × 4（2/17，11.76%）
- mekanism:basic_control_circuit × 2（2/17，11.76%）
- oritech:silicon_wafer × 4（2/17，11.76%）

`matter_batch_matrix`、`matter_charger`、`matter_compensator`、`matter_compensator_run`、`matter_coord`、`matter_fusion_coil`、`matter_fusion_io`、`matter_matrix`、`matter_monitor`、`matter_range`、
`matter_solar`、`matter_speed`、`matter_stabilizer`

### 47C103FFFF0191F0 · 深空日常 · 1 抽

- ae2:calculation_processor × 1（1/8，12.50%）
- ae2:engineering_processor × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 1（1/8，12.50%）
- mekanism:alloy_infused × 2（1/8，12.50%）
- mekanism:alloy_reinforced × 1（1/8，12.50%）
- mekanism:basic_control_circuit × 1（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）
- oritech:silicon_wafer × 2（1/8，12.50%）

`s_parallel`

### 47C103FFFF0192F0 · 深空进阶 · 14 抽

- advanced_ae:quantum_processor × 1（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- extendedae:entro_ingot × 2（1/8，12.50%）
- extendedcrafting:black_iron_ingot × 2（1/8，12.50%）
- extendedcrafting:crystaltine_ingot × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 2（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier2 × 1（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`astro_stock`、`d_probe`、`d_probe2`、`finale_chamber`、`mill_iridium`、`mill_meteor`、`mill_spectrum`、`power_high_sun`、`ref_iridium`、`ref_meteor`、
`ref_motor`、`ref_ti`、`solar_light`、`solar_singular`

### 47C103FFFF01A1F0 · 深空日常 · 1 抽

- ae2:calculation_processor × 1（2/18，11.11%）
- ae2:engineering_processor × 1（2/18，11.11%）
- crust_to_cosmos:parallel_processor × 1（2/18，11.11%）
- extendedcrafting:black_iron_ingot × 1（3/18，16.67%）
- extendedcrafting:crystaltine_ingot × 1（3/18，16.67%）
- mekanism:advanced_control_circuit × 1（2/18，11.11%）
- mekanism:alloy_reinforced × 1（2/18，11.11%）
- mekanism:elite_control_circuit × 1（2/18，11.11%）

`c_auto_table`

### 47C103FFFF01A2F0 · 深空进阶 · 2 抽

- advanced_ae:quantum_processor × 1（3/18，16.67%）
- ae2:calculation_processor × 2（2/18，11.11%）
- ae2:engineering_processor × 2（3/18，16.67%）
- crust_to_cosmos:parallel_processor × 1（2/18，11.11%）
- extendedae:entro_ingot × 2（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier1 × 2（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier2 × 1（2/18，11.11%）
- mekanism:elite_control_circuit × 1（2/18，11.11%）

`quantum_larger`、`quantum_shell`

### 47C103FFFF01B1F0 · 深空日常 · 14 抽

- ae2:calculation_processor × 1（2/17，11.76%）
- ae2:engineering_processor × 1（2/17，11.76%）
- crust_to_cosmos:parallel_processor × 1（2/17，11.76%）
- extendedcrafting:black_iron_ingot × 1（3/17，17.65%）
- mekanism:advanced_control_circuit × 1（2/17，11.76%）
- mekanism:alloy_infused × 2（2/17，11.76%）
- mekanism:alloy_reinforced × 1（2/17，11.76%）
- mekanism:elite_control_circuit × 1（2/17，11.76%）

`c_advanced_table`、`c_chamber`、`c_crystaltine`、`c_elite_table`、`c_kyronite_frame`、`c_pladium`、`c_wyvern_core`、`cargo_basic`、`cargo_catalyst`、`cargo_ender`、
`cargo_endpart`、`cargo_red`、`cargo_redpart`、`cargo_slate`

### 47C103FFFF01B2F0 · 深空进阶 · 7 抽

- advanced_ae:quantum_processor × 1（3/18，16.67%）
- ae2:calculation_processor × 2（2/18，11.11%）
- ae2:engineering_processor × 2（3/18，16.67%）
- crust_to_cosmos:parallel_processor × 1（2/18，11.11%）
- extendedae:entro_ingot × 2（2/18，11.11%）
- mekanism:advanced_control_circuit × 2（2/18，11.11%）
- mekanism:alloy_reinforced × 2（2/18，11.11%）
- mekanism:elite_control_circuit × 1（2/18，11.11%）

`quantum_128`、`quantum_256`、`quantum_core`、`quantum_entangler`、`quantum_remote`、`quantum_storage`、`quantum_threads`

### 47C103FFFF01C1F0 · 深空日常 · 20 抽

- ae2:calculation_processor × 1（2/18，11.11%）
- ae2:engineering_processor × 1（2/18，11.11%）
- crust_to_cosmos:parallel_processor × 1（2/18，11.11%）
- mekanism:advanced_control_circuit × 1（2/18，11.11%）
- mekanism:alloy_infused × 2（2/18，11.11%）
- mekanism:alloy_reinforced × 1（3/18，16.67%）
- mekanism:basic_control_circuit × 1（2/18，11.11%）
- mekanism:elite_control_circuit × 1（3/18，16.67%）

`atom_amplifier`、`atom_focus`、`atom_fusion`、`atom_laser`、`atom_modify`、`atom_reactor`、`atom_shield`、`atom_suit`、`s_casing`、`s_control_rod`、
`s_fluorite`、`s_fuel_rod`、`s_hdpe`、`s_isotope`、`s_logic`、`s_plutonium`、`s_polonium`、`s_ports`、`s_powder`、`s_yellow`

### 47C103FFFF01C2F0 · 深空进阶 · 1 抽

- advanced_ae:quantum_processor × 1（3/18，16.67%）
- ae2:calculation_processor × 2（2/18，11.11%）
- ae2:engineering_processor × 2（3/18，16.67%）
- crust_to_cosmos:parallel_processor × 1（2/18，11.11%）
- mekanism:advanced_control_circuit × 2（2/18，11.11%）
- mekanism:alloy_infused × 4（2/18，11.11%）
- mekanism:alloy_reinforced × 2（2/18，11.11%）
- mekanism:elite_control_circuit × 1（2/18，11.11%）

`quantum_bus`

### 47C103FFFF01D1F0 · 深空日常 · 2 抽

- ae2:calculation_processor × 1（2/18，11.11%）
- ae2:engineering_processor × 1（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier1 × 1（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier2 × 1（3/18，16.67%）
- matteroverdrive:isolinear_circuit_tier3 × 1（3/18，16.67%）
- mekanism:advanced_control_circuit × 1（2/18，11.11%）
- mekanism:alloy_reinforced × 1（2/18，11.11%）
- mekanism:elite_control_circuit × 1（2/18，11.11%）

`matter_recycler`、`matter_shield`

### 47C103FFFF01D2F0 · 深空进阶 · 1 抽

- advanced_ae:quantum_processor × 1（3/18，16.67%）
- ae2:engineering_processor × 2（3/18，16.67%）
- crust_to_cosmos:parallel_processor × 1（2/18，11.11%）
- extendedae:entro_ingot × 2（2/18，11.11%）
- extendedcrafting:black_iron_ingot × 2（2/18，11.11%）
- extendedcrafting:crystaltine_ingot × 1（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier1 × 2（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier2 × 1（2/18，11.11%）

`quantum_refit`

### 47C103FFFF01E1F0 · 深空日常 · 1 抽

- ae2:calculation_processor × 1（2/17，11.76%）
- ae2:engineering_processor × 1（3/17，17.65%）
- crust_to_cosmos:parallel_processor × 1（2/17，11.76%）
- extendedae:entro_ingot × 1（2/17，11.76%）
- mekanism:advanced_control_circuit × 1（2/17，11.76%）
- mekanism:alloy_infused × 2（2/17，11.76%）
- mekanism:alloy_reinforced × 1（2/17，11.76%）
- mekanism:elite_control_circuit × 1（2/17，11.76%）

`quantum_terminal`

### 47C103FFFF01E2F0 · 深空进阶 · 3 抽

- ae2:calculation_processor × 2（1/8，12.50%）
- ae2:engineering_processor × 2（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- extendedae:entro_ingot × 2（1/8，12.50%）
- mekanism:advanced_control_circuit × 2（1/8，12.50%）
- mekanism:alloy_infused × 4（1/8，12.50%）
- mekanism:alloy_reinforced × 2（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`aether_matrix`、`aether_modules`、`s_crystal`

### 47C103FFFF01F1F0 · 深空日常 · 4 抽

- ae2:calculation_processor × 1（2/17，11.76%）
- ae2:engineering_processor × 1（3/17，17.65%）
- crust_to_cosmos:parallel_processor × 1（2/17，11.76%）
- mekanism:advanced_control_circuit × 1（2/17，11.76%）
- mekanism:alloy_infused × 2（2/17，11.76%）
- mekanism:alloy_reinforced × 1（2/17，11.76%）
- mekanism:basic_control_circuit × 1（2/17，11.76%）
- mekanism:elite_control_circuit × 1（2/17，11.76%）

`quantum_dust`、`quantum_pair`、`quantum_portable`、`quantum_shard`

### 47C103FFFF01F2F0 · 深空进阶 · 18 抽

- ae2:calculation_processor × 2（1/8，12.50%）
- ae2:engineering_processor × 2（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- extendedcrafting:black_iron_ingot × 2（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 2（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier2 × 1（1/8，12.50%）
- mekanism:alloy_reinforced × 2（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`mill_ammonia`、`mill_bronze`、`mill_carbide`、`mill_charge`、`mill_constantan`、`mill_lead`、`mill_old_grit`、`mill_plasma`、`mill_platinum`、`mill_refractory`、
`mill_tower`、`power_hot_beam`、`power_hot_sail`、`power_meter`、`power_peak`、`power_shift`、`power_surge`、`reef_tower`

### 47C103FFFF0202F0 · 深空进阶 · 1 抽

- ae2:calculation_processor × 2（1/8，12.50%）
- ae2:engineering_processor × 2（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- extendedcrafting:black_iron_ingot × 2（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 2（1/8，12.50%）
- mekanism:advanced_control_circuit × 2（1/8，12.50%）
- mekanism:alloy_reinforced × 2（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`power_shield`

### 47C103FFFF0212F0 · 深空进阶 · 8 抽

- ae2:calculation_processor × 2（1/8，12.50%）
- ae2:engineering_processor × 2（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- extendedcrafting:black_iron_ingot × 2（1/8，12.50%）
- mekanism:advanced_control_circuit × 2（1/8，12.50%）
- mekanism:alloy_infused × 4（1/8，12.50%）
- mekanism:alloy_reinforced × 2（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`power_cap`、`power_charger`、`power_core`、`power_endmine`、`power_gate`、`power_ion_array`、`power_pladium`、`power_station`

### 47C103FFFF0222F0 · 深空进阶 · 17 抽

- ae2:calculation_processor × 2（1/8，12.50%）
- ae2:engineering_processor × 2（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 2（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier2 × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 2（1/8，12.50%）
- mekanism:alloy_reinforced × 2（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`mill_chalcocite`、`mill_chrome`、`mill_copper`、`mill_crystal`、`mill_feed`、`mill_lunar`、`mill_magnet`、`mill_meter`、`mill_precious`、`mill_primary`、
`mill_residue`、`mill_separator`、`mill_sort`、`mill_tungsten`、`reef_order`、`reef_primary`、`reef_secondary`

### 47C103FFFF0232F0 · 深空进阶 · 37 抽

- ae2:calculation_processor × 2（1/8，12.50%）
- ae2:engineering_processor × 2（1/8，12.50%）
- crust_to_cosmos:parallel_processor × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 2（1/8，12.50%）
- mekanism:alloy_infused × 4（1/8，12.50%）
- mekanism:alloy_reinforced × 2（1/8，12.50%）
- mekanism:basic_control_circuit × 2（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`arc_bus`、`arc_cell`、`arc_dubios`、`arc_ion`、`atom_hdpe`、`c_black_iron`、`c_core`、`c_dragon`、`grid_alarm`、`grid_gas`、
`power_binder`、`power_capture`、`power_erodium`、`power_fire`、`power_ignition`、`power_kyronite`、`power_manifold`、`power_particle`、`power_pumps`、`power_pylon`、
`power_reserve`、`power_stabilizer`、`power_trim`、`power_tritium`、`power_wafer`、`power_window`、`power_wireless`、`power_wyvern`、`reef_ore`、`reef_probe`、
`reef_second`、`ref_alloy`、`ref_duratium`、`s_ultimate`、`solar_quantum`、`solar_quantum_array`、`solar_spectral`

### 47C103FFFF0242F0 · 深空进阶 · 1 抽

- ae2:calculation_processor × 2（1/8，12.50%）
- ae2:engineering_processor × 2（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier1 × 2（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier2 × 1（1/8，12.50%）
- matteroverdrive:isolinear_circuit_tier3 × 1（1/8，12.50%）
- mekanism:advanced_control_circuit × 2（1/8，12.50%）
- mekanism:alloy_reinforced × 2（1/8，12.50%）
- mekanism:elite_control_circuit × 1（1/8，12.50%）

`matter_tool`

### 47C103FFFF0252F0 · 深空进阶 · 1 抽

- ae2:calculation_processor × 2（2/18，11.11%）
- ae2:engineering_processor × 2（2/18，11.11%）
- crust_to_cosmos:parallel_processor × 1（2/18，11.11%）
- extendedcrafting:black_iron_ingot × 2（3/18，16.67%）
- extendedcrafting:crystaltine_ingot × 1（3/18，16.67%）
- mekanism:advanced_control_circuit × 2（2/18，11.11%）
- mekanism:alloy_reinforced × 2（2/18，11.11%）
- mekanism:elite_control_circuit × 1（2/18，11.11%）

`c_ultimate_table`

### 47C103FFFF0262F0 · 深空进阶 · 6 抽

- ae2:calculation_processor × 2（2/17，11.76%）
- ae2:engineering_processor × 2（2/17，11.76%）
- crust_to_cosmos:parallel_processor × 1（2/17，11.76%）
- extendedcrafting:black_iron_ingot × 2（3/17，17.65%）
- mekanism:advanced_control_circuit × 2（2/17，11.76%）
- mekanism:alloy_infused × 4（2/17，11.76%）
- mekanism:alloy_reinforced × 2（2/17，11.76%）
- mekanism:elite_control_circuit × 1（2/17，11.76%）

`c_array`、`c_basic_table`、`c_kyronite_miner`、`c_wyvern`、`cargo_enderline`、`cargo_fluxline`

### 47C103FFFF0272F0 · 深空进阶 · 9 抽

- ae2:calculation_processor × 2（2/18，11.11%）
- ae2:engineering_processor × 2（2/18，11.11%）
- crust_to_cosmos:parallel_processor × 1（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier1 × 2（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier2 × 1（3/18，16.67%）
- matteroverdrive:isolinear_circuit_tier3 × 1（3/18，16.67%）
- mekanism:alloy_reinforced × 2（2/18，11.11%）
- mekanism:elite_control_circuit × 1（2/18，11.11%）

`matter_accel`、`matter_exchange`、`matter_hyper`、`matter_mk4`、`matter_reactor`、`matter_reactor_ring`、`matter_replicator`、`matter_sniper`、`matter_starmap`

### 47C103FFFF0282F0 · 深空进阶 · 16 抽

- ae2:calculation_processor × 2（2/18，11.11%）
- ae2:engineering_processor × 2（2/18，11.11%）
- crust_to_cosmos:parallel_processor × 1（2/18，11.11%）
- mekanism:advanced_control_circuit × 2（2/18，11.11%）
- mekanism:alloy_infused × 4（2/18，11.11%）
- mekanism:alloy_reinforced × 2（3/18，16.67%）
- mekanism:basic_control_circuit × 2（2/18，11.11%）
- mekanism:elite_control_circuit × 1（3/18，16.67%）

`atom_ports`、`atom_window`、`beam_matrix`、`beam_recover`、`beam_target`、`s_chamber`、`s_meter`、`s_mix`、`s_overcharged`、`s_oxidizer`、
`s_rotary`、`s_separate`、`s_solar`、`s_substrate`、`s_suit`、`s_waste`

### 47C103FFFF0292F0 · 深空进阶 · 11 抽

- ae2:calculation_processor × 2（2/18，11.11%）
- ae2:engineering_processor × 2（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier1 × 2（2/18，11.11%）
- matteroverdrive:isolinear_circuit_tier2 × 1（3/18，16.67%）
- matteroverdrive:isolinear_circuit_tier3 × 1（3/18，16.67%）
- mekanism:advanced_control_circuit × 2（2/18，11.11%）
- mekanism:alloy_reinforced × 2（2/18，11.11%）
- mekanism:elite_control_circuit × 1（2/18，11.11%）

`matter_analyzer`、`matter_android`、`matter_decomposer`、`matter_failsafe`、`matter_phaser`、`matter_pylon`、`matter_scanner`、`matter_scope`、`matter_station`、`matter_storage`、
`matter_transporter`

### 47C103FFFF02A2F0 · 深空进阶 · 1 抽

- ae2:calculation_processor × 2（2/17，11.76%）
- ae2:engineering_processor × 2（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier1 × 2（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier2 × 1（3/17，17.65%）
- mekanism:advanced_control_circuit × 2（2/17，11.76%）
- mekanism:alloy_infused × 4（2/17，11.76%）
- mekanism:alloy_reinforced × 2（2/17，11.76%）
- mekanism:elite_control_circuit × 1（2/17，11.76%）

`matter_mk3`

### 47C103FFFF02B2F0 · 深空进阶 · 2 抽

- ae2:calculation_processor × 2（2/17，11.76%）
- ae2:engineering_processor × 2（3/17，17.65%）
- crust_to_cosmos:parallel_processor × 1（2/17，11.76%）
- extendedae:entro_ingot × 2（2/17，11.76%）
- extendedcrafting:black_iron_ingot × 2（2/17，11.76%）
- extendedcrafting:crystaltine_ingot × 1（2/17，11.76%）
- mekanism:alloy_reinforced × 2（2/17，11.76%）
- mekanism:elite_control_circuit × 1（2/17，11.76%）

`quantum_ender_station`、`quantum_flux_station`

### 47C103FFFF02C2F0 · 深空进阶 · 3 抽

- ae2:calculation_processor × 2（2/17，11.76%）
- ae2:engineering_processor × 2（3/17，17.65%）
- crust_to_cosmos:parallel_processor × 1（2/17，11.76%）
- extendedae:entro_ingot × 2（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier1 × 2（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier2 × 1（2/17，11.76%）
- mekanism:alloy_reinforced × 2（2/17，11.76%）
- mekanism:elite_control_circuit × 1（2/17，11.76%）

`quantum_bridge`、`quantum_chambers`、`quantum_large_alloy`

### 47C103FFFF02D2F0 · 深空进阶 · 25 抽

- ae2:calculation_processor × 2（2/17，11.76%）
- ae2:engineering_processor × 2（3/17，17.65%）
- crust_to_cosmos:parallel_processor × 1（2/17，11.76%）
- extendedae:entro_ingot × 2（2/17，11.76%）
- mekanism:advanced_control_circuit × 2（2/17，11.76%）
- mekanism:alloy_infused × 4（2/17，11.76%）
- mekanism:alloy_reinforced × 2（2/17，11.76%）
- mekanism:elite_control_circuit × 1（2/17，11.76%）

`quantum_accel`、`quantum_accelerator`、`quantum_accum`、`quantum_card`、`quantum_casings`、`quantum_component`、`quantum_craft_term`、`quantum_crafter`、`quantum_ex_cores`、`quantum_ex_interface`、
`quantum_ex_provider`、`quantum_hand`、`quantum_mega_gas`、`quantum_mega_provider`、`quantum_mega_shell`、`quantum_mega_storage`、`quantum_mega_unit`、`quantum_monitor`、`quantum_osmium`、`quantum_radio`、
`quantum_ring`、`quantum_spatial`、`quantum_start`、`quantum_unit`、`quantum_waste`

### 47C103FFFF02E2F0 · 深空进阶 · 2 抽

- ae2:calculation_processor × 2（2/17，11.76%）
- ae2:engineering_processor × 2（3/17，17.65%）
- crust_to_cosmos:parallel_processor × 1（2/17，11.76%）
- extendedcrafting:black_iron_ingot × 2（2/17，11.76%）
- extendedcrafting:crystaltine_ingot × 1（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier1 × 2（2/17，11.76%）
- matteroverdrive:isolinear_circuit_tier2 × 1（2/17，11.76%）
- mekanism:elite_control_circuit × 1（2/17，11.76%）

`quantum_combination_station`、`quantum_ultimate`

### 47C103FFFF02F2F0 · 深空进阶 · 3 抽

- ae2:calculation_processor × 2（2/17，11.76%）
- ae2:engineering_processor × 2（3/17，17.65%）
- crust_to_cosmos:parallel_processor × 1（2/17，11.76%）
- extendedcrafting:black_iron_ingot × 2（2/17，11.76%）
- extendedcrafting:crystaltine_ingot × 1（2/17，11.76%）
- mekanism:advanced_control_circuit × 2（2/17，11.76%）
- mekanism:alloy_reinforced × 2（2/17，11.76%）
- mekanism:elite_control_circuit × 1（2/17，11.76%）

`quantum_combination`、`quantum_ender`、`quantum_flux`

### 47C103FFFF0302F0 · 深空进阶 · 4 抽

- ae2:calculation_processor × 2（2/17，11.76%）
- ae2:engineering_processor × 2（3/17，17.65%）
- crust_to_cosmos:parallel_processor × 1（2/17，11.76%）
- extendedcrafting:black_iron_ingot × 2（2/17，11.76%）
- mekanism:advanced_control_circuit × 2（2/17，11.76%）
- mekanism:alloy_infused × 4（2/17，11.76%）
- mekanism:alloy_reinforced × 2（2/17，11.76%）
- mekanism:elite_control_circuit × 1（2/17，11.76%）

`quantum_advanced`、`quantum_basic`、`quantum_elite`、`quantum_table`

### 47C103FFFF0312F0 · 深空进阶 · 21 抽

- ae2:calculation_processor × 2（2/17，11.76%）
- ae2:engineering_processor × 2（3/17，17.65%）
- crust_to_cosmos:parallel_processor × 1（2/17，11.76%）
- mekanism:advanced_control_circuit × 2（2/17，11.76%）
- mekanism:alloy_infused × 4（2/17，11.76%）
- mekanism:alloy_reinforced × 2（2/17，11.76%）
- mekanism:basic_control_circuit × 2（2/17，11.76%）
- mekanism:elite_control_circuit × 1（2/17，11.76%）

`quantum_accum_die`、`quantum_alloy`、`quantum_balls`、`quantum_bronze`、`quantum_case`、`quantum_chip`、`quantum_config`、`quantum_core5`、`quantum_die`、`quantum_dock`、
`quantum_gas`、`quantum_interface`、`quantum_large_shard`、`quantum_link`、`quantum_machine`、`quantum_magnet`、`quantum_meter`、`quantum_print`、`quantum_provider`、`quantum_sing`、
`quantum_stock`
