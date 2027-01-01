"""Shared early-game food table for every ground-era payout quest.

All entries are ready-to-eat foods. Edit FOODS together with the matching
FOOD_ITEMS and title checks in QuestCheck.java, then regenerate the book,
the supply report and the tests.
"""
from fractions import Fraction
import json
import re

TABLE_ID = "47C1F00D00000001"
FILE_NAME = "ctc_food_early.snbt"
TITLE_ZH = "前期干粮（随机一份）"
TITLE_EN = "Early Rations (Random 1)"
ICON_ITEM = "minecraft:bread"
ICON_NAME = "前期干粮"
ICON_LORE = "随机一份食物，补充早期探索所需的体力。"
REWARD_SUFFIX = "93"
ENTRY_PREFIX = "47C1F00D000001"

# (item id, Chinese display name, single-draw count, integer weight).
# Staples carry the highest weights, cooked meats sit in the middle, and
# prepared Farmer's Delight dishes and golden treats are rarer.
FOODS = (
    ("minecraft:bread", "面包", 1, 20),
    ("minecraft:baked_potato", "烤马铃薯", 2, 16),
    ("minecraft:apple", "苹果", 2, 12),
    ("minecraft:carrot", "胡萝卜", 3, 12),
    ("minecraft:cooked_beef", "牛排", 1, 8),
    ("minecraft:cooked_porkchop", "熟猪排", 1, 8),
    ("minecraft:cooked_chicken", "熟鸡肉", 1, 8),
    ("minecraft:cooked_mutton", "熟羊肉", 1, 6),
    ("minecraft:cooked_rabbit", "熟兔肉", 1, 5),
    ("minecraft:cooked_salmon", "熟鲑鱼", 1, 4),
    ("farmersdelight:egg_sandwich", "夹蛋三明治", 1, 8),
    ("farmersdelight:chicken_sandwich", "鸡肉三明治", 1, 5),
    ("farmersdelight:bacon_sandwich", "培根三明治", 1, 4),
    ("farmersdelight:stuffed_potato", "填馅马铃薯", 1, 4),
    ("farmersdelight:beef_stew", "牛肉炖", 1, 3),
    ("minecraft:golden_carrot", "金胡萝卜", 1, 2),
    ("minecraft:golden_apple", "金苹果", 1, 1),
)


def check(value, message):
    if not value:
        raise ValueError(message)


def total_weight():
    return sum(weight for _, _, _, weight in FOODS)


def reward_id(code):
    """Third reward slot: keep the old 91/92 slots and use the next suffix."""
    check(re.fullmatch(r"47C10[123][0-9A-F]{8}00", code), f"Unknown quest ID layout {code}")
    return code[:-2] + REWARD_SUFFIX


def slot_code(slot):
    if type(slot) is not int or not 1 <= slot <= 254:
        raise ValueError(f"Invalid food slot {slot}")
    return ENTRY_PREFIX + f"{slot:02X}"


def validate():
    check(re.fullmatch(r"[0-9A-F]{16}", TABLE_ID) and int(TABLE_ID, 16) < 2**63,
          f"Invalid food table ID {TABLE_ID}")
    check(TABLE_ID == "47C1F00D00000001" and FILE_NAME == "ctc_food_early.snbt",
          "QuestCheck.java expects the fixed food table ID and filename")
    check(TITLE_ZH.strip() == TITLE_ZH and TITLE_EN.strip() == TITLE_EN,
          "Food table titles must be trimmed")
    check(ICON_NAME.strip() and ICON_LORE.strip(), "Food table icon needs a name and lore")
    check(1 <= len(FOODS) <= 254, "Invalid food table size")
    items, stacks, ids, total = set(), set(), {TABLE_ID}, 0
    for slot, row in enumerate(FOODS, 1):
        check(len(row) == 4, f"Invalid food row {row}")
        item, label, count, weight = row
        check(re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_./-]+", item), f"Invalid food item {item}")
        check(type(label) is str and label.strip() == label and label, f"Invalid food label for {item}")
        check(type(count) is int and 1 <= count <= 3, f"Invalid food count {item}: {count}")
        check(type(weight) is int and weight > 0, f"Invalid food weight {item}: {weight}")
        check(item not in items and (item, count) not in stacks, f"Duplicate food stack {item}/{count}")
        code = slot_code(slot)
        check(code not in ids, f"Duplicate food table ID {code}")
        items.add(item)
        stacks.add((item, count))
        ids.add(code)
        total += weight
    check(ICON_ITEM in items, f"Food icon must be one of the table foods: {ICON_ITEM}")
    check(total <= 2**31 - 1, "Unsafe food table weight")
    return total


def icon_snbt():
    components = {
        "minecraft:custom_name": json.dumps({"text": ICON_NAME, "italic": False}, ensure_ascii=False),
        "minecraft:lore": [json.dumps({"text": ICON_LORE, "color": "gray", "italic": False}, ensure_ascii=False)],
        "minecraft:hide_additional_tooltip": {},
    }
    return f'{{ id: "{ICON_ITEM}", count: 1, components: {json.dumps(components, ensure_ascii=False)} }}'


def snbt(order_index):
    validate()
    check(type(order_index) is int and order_index >= 0, f"Invalid food table order {order_index}")
    lines = [
        "{", f'\tid: "{TABLE_ID}"', f"\torder_index: {order_index}",
        f"\ticon: {icon_snbt()}", "\tuse_title: true", "\tloot_size: 1", "\trewards: [",
    ]
    for slot, (item, _, count, weight) in enumerate(FOODS, 1):
        lines.append(
            f'\t\t{{ id: "{slot_code(slot)}", type: "item", '
            f'item: {{ id: "{item}", count: 1 }}, count: {count}, weight: {weight} }}'
        )
    return "\n".join(lines + ["\t]", "}", ""])


def report_lines(ground_tasks, supply_tables):
    total = validate()
    expected = sum((Fraction(weight * count, total) for _, _, count, weight in FOODS), Fraction())
    lines = [
        "", "## 地面时代前期干粮表（额外第三项奖励）", "",
        f"地面时代 {ground_tasks} 项发奖任务（含奖励阶段为地面的实用指南任务）在原有"
        f"「钱币 + 随机补给」两项后，各抽一次食物，共 {ground_tasks} 抽。"
        f"表根 ID `{TABLE_ID}`，文件 `reward_tables/{FILE_NAME}`，与 {supply_tables} 张补给表分开。"
        "全部条目均为可直接食用的食物，单次发放 1 至 3 件；权重为表内相对权重，"
        f"除以合计 {total} 即为命中概率。", "",
        "| 物品 | 中文名 | 单次数量 | 权重 | 命中概率 | 每百抽期望 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for item, label, count, weight in FOODS:
        probability = Fraction(weight, total)
        per_hundred = probability * count * 100
        lines.append(
            f"| {item} | {label} | {count} | {weight} | {float(probability):.2%} | {float(per_hundred):.2f} |"
        )
    lines += [
        f"| 合计 | | | {total} | 100.00% | {float(expected * 100):.2f} |", "",
        f"按地面 {ground_tasks} 项任务各领一次计，每 100 抽平均得到 {float(expected * 100):.2f} 件食物。"
        "前期食物表不参与九个代表任务和补给品的每百抽期望统计。",
    ]
    return lines
