"""Author-defined supply pools and the compiler for a single weighted FTB draw."""
from collections import Counter, defaultdict
from fractions import Fraction
from functools import cache
from math import gcd, lcm
from pathlib import Path
import re

if __package__:
    from . import food
else:
    import food

# (item, mandatory prior quest, daily / advanced / milestone quantities).
# Order within each stage is newest first. Only unlocked materials compete.
STOCK = {
    1: {
        "哈氏合金": ("immersivegeology:ingot_hastelloy", "ground_hast", (1, 1, 2)),
        "铬": ("immersivegeology:ingot_chromium", "g_0214", (1, 2, 4)),
        "钢板金属": ("immersiveengineering:sheetmetal_steel", "g_0138", (1, 2, 4)),
        "琥珀金": ("immersiveengineering:ingot_electrum", "g_0130", (1, 2, 4)),
        "金": ("minecraft:gold_ingot", "g_0128", (1, 2, 4)),
        "钢": ("immersiveengineering:ingot_steel", "g_0108", (2, 4, 8)),
        "神圣金锭": ("malum:hallowed_gold_ingot", "g_0503", (1, 1, 2)),
        "魂染钢锭": ("malum:soul_stained_steel_ingot", "g_0504", (1, 1, 2)),
        "铁机械零件": ("immersiveengineering:component_iron", "g_0122", (1, 2, 4)),
        "铜": ("minecraft:copper_ingot", "ground_wire", (2, 4, 8)),
        "铁板": ("immersiveengineering:plate_iron", "g_1006", (2, 4, 8)),
        "防腐木棍": ("immersiveengineering:stick_treated", "g_1023", (4, 8, 12)),
        "粗布": ("farmersdelight:canvas", "roots_canvas", (1, 2, 4)),
        "绳": ("farmersdelight:rope", "roots_rope", (2, 4, 8)),
        "耐火砖": ("immersivegeology:refractory_brick", "g_0110", (2, 4, 8)),
        "耐火黏土": ("immersivegeology:raw_fire_clay", "ground_clay", (2, 4, 8)),
        "木板": ("minecraft:oak_planks", "g_0610", (2, 4, 8)),
        "黏土": ("minecraft:clay_ball", "g_1001", (2, 4, 8)),
        "沙": ("minecraft:sand", "g_1001", (2, 4, 8)),
    },
    2: {
        "流体板": ("adv_rocketry:fluid_io_circuit_board", "cargo_valve", (1, 1, 2)),
        "物品板": ("adv_rocketry:item_io_circuit_board", "cargo_sort", (1, 1, 2)),
        "铜线圈": ("adv_rocketry:copper_coil", "cargo_coil", (1, 2, 4)),
        "精镍锭": ("oritech:adamant_ingot", "arc_adamant", (1, 2, 4)),
        "脉冲合金": ("enderio:pulsating_alloy_ingot", "arc_pulsating", (1, 2, 4)),
        "双层电容": ("enderio:double_layer_capacitor", "arc_double", (1, 1, 2)),
        "硅板": ("ae2:printed_silicon", "aether_silicon", (2, 4, 8)),
        "石英纤维": ("ae2:quartz_fiber", "aether_fiber", (2, 4, 8)),
        "高级线圈": ("actuallyadditions:advanced_coil", "solar_winding", (1, 1, 2)),
        "基础线圈": ("actuallyadditions:basic_coil", "solar_coil", (1, 2, 4)),
        "红石合金": ("enderio:redstone_alloy_ingot", "l_red", (2, 4, 8)),
        "导电合金": ("enderio:conductive_alloy_ingot", "arc_conductive", (1, 2, 4)),
        "塑料": ("industrialforegoing:plastic", "press_plastic", (2, 4, 8)),
        "压缩铁": ("pneumaticcraft:ingot_iron_compressed", "press_compressed", (2, 4, 8)),
    },
    3: {
        "量子处理器": ("advanced_ae:quantum_processor", "quantum_chip", (1, 1, 2)),
        "晶素锭": ("extendedcrafting:crystaltine_ingot", "c_crystaltine", (1, 1, 2)),
        "高级电路": ("adv_rocketry:advanced_circuit", "cargo_chips", (1, 2, 4)),
        "高级电路板": ("adv_rocketry:advanced_circuit_plate", "cargo_advanced_plate", (1, 2, 4)),
        "黑铁": ("extendedcrafting:black_iron_ingot", "c_black_iron", (1, 2, 4)),
        "恩特罗注入锭": ("extendedae:entro_ingot", "aether_alloy", (1, 2, 4)),
        "三级等线性电路": ("matteroverdrive:isolinear_circuit_tier3", "matter_mk3", (1, 1, 2)),
        "二级等线性电路": ("matteroverdrive:isolinear_circuit_tier2", "matter_mk2", (1, 1, 2)),
        "一级等线性电路": ("matteroverdrive:isolinear_circuit_tier1", "matter_mk1", (1, 2, 4)),
        "并行处理器": ("crust_to_cosmos:parallel_processor", "s_parallel", (1, 1, 2)),
        "精英控制电路": ("mekanism:elite_control_circuit", "s_elite", (1, 1, 2)),
        "工程处理器": ("ae2:engineering_processor", "s_ae", (1, 2, 4)),
        "运算处理器": ("ae2:calculation_processor", "s_ae", (1, 2, 4)),
        "强化合金": ("mekanism:alloy_reinforced", "s_reinforced", (1, 2, 4)),
        "高级控制电路": ("mekanism:advanced_control_circuit", "s_advanced", (1, 2, 4)),
        "灌注合金": ("mekanism:alloy_infused", "s_infused", (2, 4, 8)),
        "基础控制电路": ("mekanism:basic_control_circuit", "s_basic", (1, 2, 4)),
        "硅晶圆": ("oritech:silicon_wafer", "s_wafer", (2, 4, 8)),
    },
}
TAG_TARGETS = {
    "minecraft:oak_planks": "minecraft:planks",
    "immersiveengineering:ingot_electrum": "c:ingots/electrum",
    "minecraft:gold_ingot": "c:ingots/gold",
    "immersiveengineering:ingot_steel": "c:ingots/steel",
    "minecraft:copper_ingot": "c:ingots/copper",
    "immersiveengineering:plate_iron": "c:plates/iron",
}
# Only before industrial stock is available. Wheat is also used for packed mud.
START = {
    "小麦": ("minecraft:wheat", (4, 8, 8)),
    "矿工餐": ("farmersdelight:egg_sandwich", (2, 3, 4)),
}
TOOLS = {"minecraft:iron_pickaxe", "minecraft:iron_axe", "minecraft:iron_shovel"}
POOLS = {"铁工具": tuple((item, 1, 1) for item in sorted(TOOLS))}
GATES = {item: "g_1006" for item in TOOLS}
for stock in STOCK.values():
    for name, (item, gate, counts) in stock.items():
        GATES[item] = gate
        POOLS[name] = ((item, counts, 1),)
for name, (item, counts) in START.items():
    POOLS[name] = ((item, counts, 1),)

def check(value, message):
    if not value:
        raise ValueError(message)


def conflicts():
    """Do not pay out goods accepted by factory buybacks or radio shipments."""
    folder = Path(__file__).resolve().parents[2] / "minecraft/kubejs/server_scripts"
    items = set()
    for path, name in (("economy_store.js", "ctcFactoryOrders"), ("field_events.js", "ctcRadio")):
        script = (folder / path).read_text("utf8")
        block = re.search(r"let\s+" + name + r"\s*=\s*\[(.*?)^\]", script, re.M | re.S)
        check(block, f"Missing order list {name}")
        entries = re.findall(r"""["']([a-z0-9_.-]+:[a-z0-9_./-]+)["']""", block[1])
        check(len(entries) >= 12, f"Incomplete order list {name}")
        items.update(entries)
    return items


def validate(nodes, pools):
    targets = defaultdict(set)
    for key, q in nodes.items():
        for item in re.findall(r"[a-z0-9_.-]+:[a-z0-9_./-]+", str(q["items"])):
            targets[item].add(key)
    blocked = conflicts()
    required = {}
    for name, entries in pools.items():
        check(entries, f"Empty pool {name}")
        needs = set()
        for item, counts, weight in entries:
            check(item not in blocked and not item.startswith("factory_blocks:")
                  and item not in {"minecraft:arrow", "minecraft:ladder", "enderio:industrial_insulation"},
                  f"Unsuitable supply {item}")
            gate = GATES.get(item)
            if item in TOOLS:
                check(counts == 1 and not targets[item], f"Invalid spare tool {item}")
                needs.update({gate, "g_0105"})
                continue
            check((gate or any(row[0] == item for row in START.values()))
                  and isinstance(counts, tuple) and len(counts) == 3 and all(type(n) is int and 1 <= n <= 16 for n in counts),
                  f"Invalid stack {item}: {counts}")
            check(type(weight) is int and weight > 0, f"Weight for {item}")
            target = TAG_TARGETS.get(item, item)
            check(not ((targets[item] | targets[target]) - {gate}), f"Supply overlaps another target {item}")
            if gate:
                first = nodes[gate]
                objectives = [x[0] if isinstance(x, list) else x for x in first["items"]]
                if item in TAG_TARGETS:
                    match = any(isinstance(x, dict) and x.get("raw", {}).get("item", {}).get(
                        "components", {}).get("ftbfiltersystem:filter") == f"item_tag({target})"
                        for x in objectives)
                else:
                    match = item in objectives
                check(match and first.get("min", len(objectives)) == len(objectives),
                      f"First item must be required unconditionally: {gate} / {item}")
                needs.add(gate)
        required[name] = needs
    check(["minecraft:iron_ingot", 4] in nodes["g_0105"]["items"], "Missing iron tool gate")
    return required


# An unclaimed reward can outlive a change of prerequisites. Reconstruct both
# supported older books and use only prerequisites common to all three graphs.
PRE_FLINT = {
    "g_0602": ("g_0601",),
    "g_0604": ("g_0602", "g_0603"),
    "g_0607": ("g_0606",),
    "g_0608": ("g_0606",),
}
PRE_FLOW = {
    "orbital_dilithium": ("cargo_grow",),
    "quantum_sing": ("aether_reactor", "s_parallel"),
    "quantum_shard": ("quantum_sing",),
}


def ancestry(nodes, previous=None):
    previous = previous or {}

    @cache
    def before(key):
        parents = set(previous.get(key, nodes[key]["needs"]))
        return parents.union(*(before(parent) for parent in parents))
    return before


def eligible_before(nodes):
    current = ancestry(nodes)
    pre_flint = ancestry(nodes, PRE_FLINT)
    pre_flow = ancestry(nodes, PRE_FLINT | PRE_FLOW)
    return lambda key: current(key) & pre_flint(key) & pre_flow(key)


# Branch priorities never replace the gate check. Limit the tool roll to one
# non-repeatable quest after the iron objective. Remaining slots follow progression.
FOCUS = {
    "ritual": ("神圣金锭", "魂染钢锭"), "minerals": ("哈氏合金", "铬"),
    "roots": ("粗布", "绳"), "pneumatic": ("塑料", "压缩铁"),
    "network": ("硅板", "石英纤维"), "solar": ("高级线圈", "基础线圈"),
    "logic": ("双层电容", "导电合金"), "launch": ("流体板", "物品板"),
    "atom": ("精英控制电路", "强化合金"), "quantum": ("量子处理器", "工程处理器"),
    "matter": ("三级等线性电路", "二级等线性电路"),
    "astro": ("高级电路", "高级电路板"), "cosmos": ("黑铁", "晶素锭"),
}


def choose(key, page, stage, tier, ancestors, required):
    focus = FOCUS.get(page, ())
    available = [name for s in range(stage, 0, -1) for name in STOCK[s]
                 if required[name] <= ancestors]
    available.sort(key=lambda name: name not in focus)
    # Drop basic construction stock when enough process materials exist.
    industrial = [name for name in available if name not in {"木板", "黏土", "沙", "耐火黏土", "耐火砖"}]
    names = (industrial if len(industrial) >= 3 else available)[:(7 if stage == 1 else 8)]
    if len(names) < 2:
        names.extend(START)
    mix = [(name, 3 if name in focus else 2 if name in available else 1) for name in names]
    if key == "g_0122":
        return (("铁工具", 1),)
    return tuple(mix)


def flatten(mix, pools, ancestors, required, tier=1):
    """Relative outer weights × normalized inner weights, exactly, even on duplicate stacks."""
    check(mix, "Empty mix")
    totals = Counter()
    for name, weight in mix:
        check(type(weight) is int and weight > 0 and name in pools, f"Invalid pool weight {name} {weight}")
        check(required[name] <= ancestors, f"Premature supply {name}: {required[name] - ancestors}")
        rows = pools[name]
        divisor = sum(row[2] for row in rows)
        for item, counts, inner in rows:
            count = counts[tier - 1] if isinstance(counts, tuple) else counts
            totals[item, count] += Fraction(weight * inner, divisor)
    check(0 < len(totals) <= 254, "Invalid table size")
    factor = lcm(*(n.denominator for n in totals.values()))
    units = {stack: int(n * factor) for stack, n in totals.items()}
    scale = gcd(*units.values())
    check(scale > 0 and sum(units.values()) // scale <= 2**31 - 1, "Unsafe draw weight")
    return tuple((item, count, n // scale) for (item, count), n in sorted(units.items()))


def report(payouts, tables, stages, tiers):
    """All calculations are exact up to display rounding. Every paid quest is listed once."""
    ground_tasks = sum(1 for payout in payouts.values() if payout.stage == 1)
    rows = ["# 随机补给核对表", "",
            "用 `python -X utf8 -B tools/quests/rewards.py --write-report` 生成。"
            f"每项发奖任务抽一次补给；地面时代 {ground_tasks} 项发奖任务另抽一次食物，单独列于下文。"
            "数量是单次命中的发放数，表内相对权重除以合计即为命中概率。", "",
            "## 作者奖池", "",
            "每行依次列出日常、进阶、里程碑的单次件数。只有通过前置的奖品才会入表。"
            "g_0122 必得一件随机铁工具，各占三分之一。", "",
            "| 奖池 | 物品 | 日常 / 进阶 / 里程碑 | 池内权重 | 必须已完成 |", "|---|---|---:|---:|---|"]
    for pool, entries in POOLS.items():
        for item, counts, weight in entries:
            count = "1" if item in TOOLS else " / ".join(map(str, counts))
            gate = GATES.get(item, "通用")
            rows.append(f"| {pool} | {item} | {count} | {weight} | {gate} |")
    rows += ["", f"合并后共 {len(tables)} 张补给表；另有 1 张前期食物表，见下文。", "", "## 九个代表任务", "",
             "| 阶段 | 档位 | 任务 | 钱币 | 来源及相对权重 | 等效表 |",
             "|---|---|---|---:|---|---|"]
    for stage, label in stages.items():
        for tier, (kind, _) in tiers.items():
            tasks = [(key, p) for key, p in payouts.items() if p.stage == stage and p.tier == tier]
            key, p = max(tasks, key=lambda kp: len(kp[1].mix))
            mix = "、".join(f"{name} {w}" for name, w in p.mix)
            rows.append(f"| {label} | {kind} | {key} | {p.amount} | {mix} | {p.table} |")
    rows += ["", "## 各阶段每百抽期望产量", "",
             "假定该阶段每个发奖任务都领一次。每百抽按该阶段任务数折算。实际结果随领取顺序和随机抽取变化。"
             "本表只统计补给表；地面时代另有一次食物抽取，见「地面时代前期干粮表」。", "",
             "| 阶段 | 任务数 | 必经币 | 选修币 | 1 或 2 件的命中概率 |",
             "|---|---:|---:|---:|---:|"]
    yields = defaultdict(Counter)
    grouped = defaultdict(list)
    for key, p in payouts.items():
        grouped[p.table].append(key)
    for stage, label in stages.items():
        tasks = [p for p in payouts.values() if p.stage == stage]
        coins = Counter()
        chance = Fraction()
        for p in tasks:
            coins[p.optional] += p.amount
            total = sum(w for _, _, w in tables[p.table])
            for item, count, weight in tables[p.table]:
                prob = Fraction(weight, total * len(tasks))
                if count in (1, 2):
                    chance += prob
                yields[item][stage] += prob * count * 100
        rows.append(f"| {label} | {len(tasks)} | {coins[False]} | {coins[True]} | {float(chance):.2%} |")
    rows += ["", "| 物品 | 地面 | 发射 | 深空 |", "|---|---:|---:|---:|"]
    for item in sorted(yields):
        rows.append(f"| {item} | " + " | ".join(f"{float(yields[item][s]):.2f}" for s in stages) + " |")
    rows += food.report_lines(ground_tasks, len(tables))
    rows += ["", "## 等效表与完整任务分配", "",
             "任务按作者源键列出。括号内为相对权重及命中概率。骰子只用作补给图标。"]
    for table in sorted(tables):
        tasks = grouped[table]
        stage, tier = int(table[5]), int(table[13])
        rows += ["", f"### {table} · {stages[stage]}{tiers[tier][0]} · {len(tasks)} 抽", ""]
        total = sum(w for _, _, w in tables[table])
        for item, count, weight in tables[table]:
            rows.append(f"- {item} × {count}（{weight}/{total}，{weight / total:.2%}）")
        rows.append("")
        for index in range(0, len(tasks), 10):
            rows.append("、".join(f"`{k}`" for k in sorted(tasks)[index:index + 10])
                        + ("、" if index + 10 < len(tasks) else ""))
    return "\n".join(rows) + "\n"
