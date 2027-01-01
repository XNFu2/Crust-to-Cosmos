"""Personal FTB Economy payments and Claim All-compatible draws.

Every payout quest has a supply draw; ground-era payouts append one shared
early-food draw as the third reward. food.py owns that table.
campaign.py owns writing the book. Run python -B tools/quests/rewards.py
to audit the source objectives and print the budget without writing files.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
import argparse
import json
from pathlib import Path
import re

if __package__:
    from . import food, supplies
else:
    import food, supplies

STAGES = {1: "地面", 2: "发射", 3: "深空"}
TIERS = {1: ("日常", (2, 6)), 2: ("进阶", (4, 10)), 3: ("里程碑", (50, 50))}
# Preserve each old payment and draw tier even after the flint branch changes.
OPENING_TERMS = {"g_0604": (2, 10), "g_0605": (1, 6), "g_0606": (1, 6),
                 "g_0607": (1, 6), "g_0608": (1, 6)}


def reward_stage(page, q):
    """Welcome and reading checkmarks are free. Equipment keeps its source stage."""
    if page["key"] == "welcome" or q["items"] == [{"check": True}]:
        return None
    return q.get("reward_stage", page["stage"])


# These gates teach when an existing item can be used. Keep the original
# single-objective payout and draw instead of paying twice for the same work.
GUIDANCE_GATES = {"orbital_dilithium": "launch_exit", "quantum_shard": "aether_reactor"}


def terms(q, stage):
    """Return (tier, coins) using only the actual objectives."""
    if type(stage) is not int or stage not in STAGES or type(q["optional"]) is not bool:
        raise ValueError(f"Invalid stage or branch for {q['id']}")
    items = q["items"]
    required = q.get("min", len(items))
    if type(required) is not int or not 1 <= required <= len(items):
        raise ValueError(f"Invalid objective count for {q['id']}")
    if q["id"].endswith("_exit"):
        tier = 3
    elif required > 1 or len(set(q["needs"]) - {GUIDANCE_GATES.get(q["id"])}) > 1 or any(
        isinstance(item, dict) and ("observe" in item or "advancement" in item)
        for item in items
    ):
        tier = 2
    else:
        tier = 1
    if q["id"] in OPENING_TERMS:
        return OPENING_TERMS[q["id"]]
    base = TIERS[tier][1][0 if q["optional"] else 1]
    amount = 500 if q["id"] == "deep_exit" else base * 2 ** (stage - 1)
    if type(amount) is not int or not 1 <= amount < 2**63:
        raise ValueError(f"Invalid currency amount for {q['id']}")
    return tier, amount


def table_code(stage, tier, variant=0):
    return f"47C10{stage}FFFF{variant:03X}{tier}F0"


def slot_code(code, slot):
    if not 1 <= slot <= 254:
        raise ValueError(f"Invalid supply slot {slot}")
    return code[:-2] + f"{(240 + slot if slot <= 15 else slot - 15):02X}"


@dataclass(frozen=True)
class Payout:
    stage: int
    tier: int
    amount: int
    optional: bool
    mix: tuple
    table: str


def audit(pages):
    """Compile every assignment and reuse identical distributions within each stage/tier."""
    nodes = {q["id"]: q for _, _, page in pages for q in page["quests"]}
    food.validate()
    required = supplies.validate(nodes, supplies.POOLS)
    before = supplies.eligible_before(nodes)
    groups = defaultdict(set)
    plans = {}
    used = set()
    for _, _, page in pages:
        for q in page["quests"]:
            stage = reward_stage(page, q)
            if stage is None:
                continue
            key = q["id"]
            tier, amount = terms(q, stage)
            ancestors = before(key)
            mix = supplies.choose(key, page["key"], stage, tier, ancestors, required)
            rows = supplies.flatten(mix, supplies.POOLS, ancestors, required, tier)
            used.update(name for name, _ in mix)
            groups[stage, tier].add(rows)
            plans[key] = (stage, tier, amount, q["optional"], mix, rows)
    if used != set(supplies.POOLS):
        raise ValueError(f"Unreachable supply pools: {set(supplies.POOLS) - used}")
    tables, codes = {}, {}
    for (stage, tier), options in groups.items():
        if len(options) > 4096:
            raise ValueError("Too many distinct supply tables")
        for variant, rows in enumerate(sorted(options, key=lambda rows: (-len(rows), rows))):
            code = table_code(stage, tier, variant)
            tables[code] = rows
            codes[stage, tier, rows] = code
    payouts = {k: Payout(s, t, n, opt, mix, codes[s, t, rows])
               for k, (s, t, n, opt, mix, rows) in plans.items()}
    if len(payouts) != 1665 or sum(p.amount for p in payouts.values()) != 21124:
        raise ValueError("Campaign reward count or coin budget changed")
    if sum(1 for payout in payouts.values() if payout.stage == 1) != 419:
        raise ValueError("Ground-era payout count changed")
    return payouts, tables


def reward_ids(q, payout, legacy_id):
    """Return the reward IDs in slot order, including the ground-only food draw."""
    code = q["_uid"]
    if not re.fullmatch(r"47C10[123][0-9A-F]{8}00", code):
        raise ValueError(f"Unknown quest ID layout {code}")
    draw_id = code[:-2] + "92"
    if not re.fullmatch(r"47C10[123][0-9A-F]{10}", legacy_id):
        raise ValueError(f"Invalid prior reward {legacy_id} on {code}")
    ids = [legacy_id, draw_id]
    if payout.stage == 1:
        ids.append(food.reward_id(code))
    if len(set(ids)) != len(ids) or code in ids:
        raise ValueError(f"Reward ID collision on {code}")
    return tuple(ids)


def quest_rewards(q, payout, legacy_id):
    """Return one SNBT field. Preserve the previous XP slot's claim history."""
    code = q["_uid"]
    ids = reward_ids(q, payout, legacy_id)
    amount = payout.amount
    # RandomReward.readData calls CompoundTag.getLong, not parseCodeString.
    table_id = int(payout.table, 16)
    entries = [f'{{ id: "{ids[0]}", type: "currency", amount: {amount}L }}',
               f'{{ id: "{ids[1]}", type: "random", table_id: {table_id}L }}']
    if payout.stage == 1:
        entries.append(f'{{ id: "{ids[2]}", type: "random", table_id: {int(food.TABLE_ID, 16)}L }}')
    return "rewards: [" + ", ".join(entries) + "]"


def supply_icon(stage: int, tier: int, variant: int) -> str:
    # FTB XMod Compat copies the table icon stack into JEI's output slot.
    # Name and lore use translatable 1.21.1 text components (JSON inside SNBT strings).
    args = [
        {"translate": f"supply.crust_to_cosmos.stage.{stage}"},
        {"translate": f"supply.crust_to_cosmos.tier.{tier}"},
    ]
    if variant:
        title_key = "supply.crust_to_cosmos.title_variant"
        args.append(str(variant + 1))
    else:
        title_key = "supply.crust_to_cosmos.title"
    components = {
        "minecraft:custom_name": json.dumps({
            "translate": title_key, "with": args, "italic": False,
        }, ensure_ascii=False),
        "minecraft:lore": [json.dumps({
            "translate": "supply.crust_to_cosmos.lore", "color": "gray", "italic": False,
        }, ensure_ascii=False)],
        "minecraft:hide_additional_tooltip": {},
    }
    return f'{{ id: "cyclic:dice", count: 1, components: {json.dumps(components, ensure_ascii=False)} }}'


def reward_files(book: Path, text: dict, tables: dict) -> dict[Path, str]:
    """Stable stage/tier IDs occupy variant zero. Extra variants have a filename suffix."""
    files = {}
    for code in sorted(tables, key=lambda c: (c[10:13], c[5], c[13])):
        stage, tier, variant = int(code[5]), int(code[13]), int(code[10:13], 16)
        suffix = f"_{variant:03x}" if variant else ""
        label = f"·{variant + 1}" if variant else ""
        title = f"{STAGES[stage]}{TIERS[tier][0]}{label}补给（随机一份）"
        text[f"reward_table.{code}.title"] = title
        lines = [
            "{", f'\tid: "{code}"', f"\torder_index: {len(files)}",
            f"\ticon: {supply_icon(stage, tier, variant)}",
            "\tuse_title: true", "\tloot_size: 1", "\trewards: [",
        ]
        for slot, (item, count, weight) in enumerate(tables[code], 1):
            lines.append(
                f'\t\t{{ id: "{slot_code(code, slot)}", type: "item", '
                f'item: {{ id: "{item}", count: 1 }}, count: {count}, weight: {weight} }}'
            )
        path = book / "reward_tables" / f"ctc_supply_{stage}_{tier}{suffix}.snbt"
        files[path] = "\n".join(lines + ["\t]", "}", ""])
    food.validate()
    code = food.TABLE_ID
    if code in tables or any(path.name == food.FILE_NAME for path in files):
        raise ValueError(f"Food table conflicts with supply tables: {code}")
    text[f"reward_table.{code}.title"] = food.TITLE_ZH
    files[book / "reward_tables" / food.FILE_NAME] = food.snbt(len(files))
    return files


if __name__ == "__main__":
    if __package__:
        from .campaign import read_pages
    else:
        from campaign import read_pages
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--write-report", action="store_true", help="Update docs/QUEST_SUPPLIES.md")
    flags.add_argument("--check-report", action="store_true", help="Reject missing or stale supply report")
    args = parser.parse_args()
    payouts, tables = audit(read_pages())
    for stage in STAGES:
        tasks = [p for p in payouts.values() if p.stage == stage]
        tiers = Counter(p.tier for p in tasks)
        print(f"Stage {stage}: draws by tier {[tiers[t] for t in TIERS]}, "
              f"coins required={sum(p.amount for p in tasks if not p.optional)} "
              f"optional={sum(p.amount for p in tasks if p.optional)}")
    ground = sum(1 for payout in payouts.values() if payout.stage == 1)
    print(f"Total: tables={len(tables)} draws={len(payouts)} coins={sum(p.amount for p in payouts.values())}")
    print(f"Food: table={food.TABLE_ID} entries={len(food.FOODS)} draws={ground} "
          f"total_rewards={2 * len(payouts) + ground}")
    if args.write_report or args.check_report:
        path = Path(__file__).resolve().parents[2] / "docs/QUEST_SUPPLIES.md"
        body = supplies.report(payouts, tables, STAGES, TIERS)
        if args.write_report:
            path.write_text(body, encoding="utf8", newline="\n")
        elif not path.is_file() or path.read_text("utf8") != body:
            raise SystemExit("Stale report: " + str(path))
