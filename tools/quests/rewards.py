"""Personal FTB Economy payments and one Claim All-compatible supply draw.

campaign.py owns writing the book. Run python -B tools/quests/rewards.py
to audit the source objectives and print the budget without writing files.
"""
from collections import Counter
import json
from pathlib import Path
import re


# Slots stay in this order for stable reward IDs. The last two are decorative
# Factory Blocks, not usable plates, gears, vents or electronic components.
SUPPLIES = {
    1: ("矿场", ("minecraft:torch", "farmersdelight:egg_sandwich",
                 "factory_blocks:hazard", "factory_blocks:gears")),
    2: ("发射场", ("minecraft:shroomlight", "farmersdelight:chicken_sandwich",
                  "factory_blocks:hazardo", "factory_blocks:vent")),
    3: ("深空", ("minecraft:pearlescent_froglight", "farmersdelight:hamburger",
                 "factory_blocks:large_plating", "factory_blocks:pgcircuit")),
}
# Display name, relative weights, stack sizes, base coins (optional, required).
# Each step up in era doubles the base rate. Torches come in pairs.
TIERS = {
    1: ("日常", (40, 25, 25, 10), (1, 1, 2, 2), (2, 6)),
    2: ("进阶", (35, 20, 30, 15), (2, 2, 4, 4), (4, 10)),
    3: ("里程碑", (25, 15, 35, 25), (8, 6, 16, 16), (50, 50)),
}


def reward_stage(page, q):
    """Welcome and reading checkmarks are free. Equipment keeps its source stage."""
    if page["key"] == "welcome" or q["items"] == [{"check": True}]:
        return None
    return q.get("reward_stage", page["stage"])


def terms(q, stage):
    """Return (tier, coins) using only the actual objectives."""
    if type(stage) is not int or stage not in SUPPLIES or type(q["optional"]) is not bool:
        raise ValueError(f"Invalid stage or branch for {q['id']}")
    items = q["items"]
    required = q.get("min", len(items))
    if type(required) is not int or not 1 <= required <= len(items):
        raise ValueError(f"Invalid objective count for {q['id']}")
    if q["id"].endswith("_exit"):
        tier = 3
    elif required > 1 or len(q["needs"]) > 1 or any(
        isinstance(item, dict) and ("observe" in item or "advancement" in item)
        for item in items
    ):
        tier = 2
    else:
        tier = 1
    base = TIERS[tier][3][0 if q["optional"] else 1]
    amount = 500 if q["id"] == "deep_exit" else base * 2 ** (stage - 1)
    if type(amount) is not int or not 1 <= amount < 2**63:
        raise ValueError(f"Invalid currency amount for {q['id']}")
    return tier, amount


def table_code(stage, tier):
    return f"47C10{stage}FFFF000{tier}F0"


def quest_rewards(q, stage, legacy_id):
    """Return one SNBT field. Preserve the previous XP slot's claim history."""
    code = q["_uid"]
    if not re.fullmatch(r"47C10[123][0-9A-F]{8}00", code):
        raise ValueError(f"Unknown quest ID layout {code}")
    draw_id = code[:-2] + "92"
    if not re.fullmatch(r"47C10[123][0-9A-F]{10}", legacy_id) or legacy_id in (code, draw_id):
        raise ValueError(f"Invalid prior reward {legacy_id} on {code}")
    tier, amount = terms(q, stage)
    # RandomReward.readData calls CompoundTag.getLong, not parseCodeString.
    table_id = int(table_code(stage, tier), 16)
    return (f'rewards: [{{ id: "{legacy_id}", type: "currency", amount: {amount}L }}, '
            f'{{ id: "{draw_id}", type: "random", table_id: {table_id}L }}]')


def supply_icon(title: str) -> str:
    # FTB XMod Compat copies the table icon stack into JEI's output slot.
    # Name and lore use the 1.21.1 text component codec (JSON inside SNBT strings).
    components = {
        "minecraft:custom_name": json.dumps({"text": title, "italic": False}, ensure_ascii=False),
        "minecraft:lore": [json.dumps({
            "text": "骰子仅作标记，领奖时从四种补给中随机抽取一份。", "color": "gray", "italic": False,
        }, ensure_ascii=False)],
        "minecraft:hide_additional_tooltip": {},
    }
    return f'{{ id: "cyclic:dice", count: 1, components: {json.dumps(components, ensure_ascii=False)} }}'


def reward_files(book: Path, text: dict) -> dict[Path, str]:
    """Build the external tables and add their Chinese titles to the book."""
    files = {}
    for stage, (place, supplies) in SUPPLIES.items():
        for tier, (label, weights, counts, _) in TIERS.items():
            code = table_code(stage, tier)
            if len(set(supplies)) != 4 or len(supplies) != 4 or sum(weights) != 100:
                raise ValueError(f"Invalid prize distribution in {code}")
            title = f"{place}{label}补给（随机一份）"
            text[f"reward_table.{code}.title"] = title
            lines = [
                "{", f'\tid: "{code}"', f"\torder_index: {len(files)}",
                f"\ticon: {supply_icon(title)}",
                "\tuse_title: true", "\tloot_size: 1", "\trewards: [",
            ]
            entries = zip(supplies, weights, counts, strict=True)
            for slot, (item, weight, count) in enumerate(entries, 1):
                if item == "minecraft:torch":
                    count *= 2
                if type(weight) is not int or weight <= 0 or type(count) is not int or not 1 <= count <= 64:
                    raise ValueError(f"Invalid prize in {code}, slot {slot}")
                lines.append(
                    f'\t\t{{ id: "{code[:-1]}{slot}", type: "item", '
                    f'item: {{ id: "{item}", count: 1 }}, count: {count}, weight: {weight} }}'
                )
            path = book / "reward_tables" / f"ctc_supply_{stage}_{tier}.snbt"
            files[path] = "\n".join(lines + ["\t]", "}", ""])
    return files


def audit(pages):
    """Reject a direct quest-item shortcut and summarize the actual campaign."""
    prizes = {item for _, items in SUPPLIES.values() for item in items}
    draws, coins = Counter(), Counter()
    for _, _, page in pages:
        for q in page["quests"]:
            overlap = prizes.intersection(re.findall(r"[a-z0-9_.-]+:[a-z0-9_./-]+", str(q["items"])))
            if overlap:
                raise ValueError(f"Prize matches objective on {q['id']}: {sorted(overlap)}")
            stage = reward_stage(page, q)
            if stage is not None:
                tier, amount = terms(q, stage)
                draws[stage, tier] += 1
                coins[stage, q["optional"]] += amount
    return draws, coins


if __name__ == "__main__":
    if __package__:
        from .campaign import BOOK, read_pages
    else:
        from campaign import BOOK, read_pages
    files = reward_files(BOOK, {})
    draws, coins = audit(read_pages())
    for stage in SUPPLIES:
        print(f"Stage {stage}: draws by tier {[draws[stage, t] for t in TIERS]}, "
              f"coins required={coins[stage, False]} optional={coins[stage, True]}")
    print(f"Total: tables={len(files)} draws={draws.total()} coins={coins.total()}")
