"""Offline. python -X utf8 -B tools/test_quest_supplies.py"""
from collections import Counter
from fractions import Fraction
from functools import cache
from pathlib import Path
from unittest import TestCase, main
from zipfile import ZipFile
import re

import quest_sources
from quests import campaign, food, rewards, supplies


@cache
def game_tags():
    client = quest_sources.client_jar()
    root = quest_sources.ROOT
    jars = [client, *sorted((root / "mods").glob("*.jar"))]
    return quest_sources.scan(jars, root / "kubejs/data", quest_sources.neoforge_jar(client))[-1]


def has_item_model(item):
    namespace, name = item.split(":", 1)
    relative = f"assets/{namespace}/models/item/{name}.json"
    root = quest_sources.ROOT
    client = quest_sources.client_jar()
    if namespace == "minecraft":
        candidates = [client]
    else:
        candidates = [jar for jar in sorted((root / "mods").glob("*.jar"))
                      if namespace.replace("_", "").lower() in jar.name.replace("-", "").replace("_", "").lower()]
        if not candidates:
            candidates = sorted((root / "mods").glob("*.jar"))
    for jar in candidates:
        with ZipFile(jar) as archive:
            if relative in archive.namelist():
                return True
    return False


class SupplyTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = campaign.read_pages()
        cls.nodes = {q["id"]: q for _, _, page in cls.pages for q in page["quests"]}
        cls.payouts, cls.tables = rewards.audit(cls.pages)
        cls.files = campaign.render()

    def test_one_paid_draw_and_exact_budget(self):
        self.assertEqual((len(self.payouts), sum(p.amount for p in self.payouts.values())), (1665, 21124))
        self.assertEqual(Counter(p.tier for p in self.payouts.values()), {1: 897, 2: 757, 3: 11})
        self.assertEqual(set(self.tables), {p.table for p in self.payouts.values()})
        self.assertEqual(Counter(p.stage for p in self.payouts.values()), {1: 419, 2: 599, 3: 647})
        self.assertNotIn("guide_zoom", self.payouts)
        for n, amount in enumerate((10, 6, 6, 6, 6), 4):
            self.assertEqual(self.payouts[f"g_060{n}"].amount, amount)

    def test_lowercase_filename_preserves_uppercase_ids(self):
        text = {}
        tables = {rewards.table_code(1, 2, n): (("minecraft:torch", 1, 1),) for n in (10, 0)}
        files = rewards.reward_files(Path("."), text, tables)
        self.assertEqual([p.name for p in files], ["ctc_supply_1_2.snbt", "ctc_supply_1_2_00a.snbt", food.FILE_NAME])
        content = files[Path("reward_tables/ctc_supply_1_2_00a.snbt")]
        self.assertIn('id: "47C101FFFF00A2F0"', content)
        self.assertIn('id: "47C101FFFF00A2F1"', content)
        self.assertIn("reward_table.47C101FFFF00A2F0.title", text)
        self.assertIn("supply.crust_to_cosmos.title_variant", content)
        self.assertIn("supply.crust_to_cosmos.stage.1", content)
        self.assertIn("supply.crust_to_cosmos.tier.2", content)
        self.assertIn("supply.crust_to_cosmos.lore", content)
        base_content = files[Path("reward_tables/ctc_supply_1_2.snbt")]
        self.assertIn("supply.crust_to_cosmos.title", base_content)
        self.assertNotIn("supply.crust_to_cosmos.title_variant", base_content)
        self.assertIn(f"reward_table.{food.TABLE_ID}.title", text)
        self.assertIn("\torder_index: 2", files[Path("reward_tables") / food.FILE_NAME])

    def test_normalization_and_duplicate_stacks(self):
        pools = {"one": (("torch", 8, 1), ("meal", 2, 2)),
                 "two": (("parts", 2, 1), ("meal", 2, 1))}
        gates = {"one": set(), "two": {"made"}}
        mix = (("one", 60), ("two", 40))
        rows = supplies.flatten(mix, pools, {"made"}, gates)
        self.assertEqual(rows, (("meal", 2, 3), ("parts", 2, 1), ("torch", 8, 1)))
        self.assertEqual(rows, supplies.flatten(tuple(reversed(mix)), pools, {"made"}, gates))
        with self.assertRaisesRegex(ValueError, "Premature"):
            supplies.flatten(mix, pools, set(), gates)

    def test_invalid_mixes(self):
        for mix in ((), (("小麦", 0),), (("小麦", True),), (("missing", 2),), (("小麦", -1),)):
            with self.subTest(mix=mix), self.assertRaises(ValueError):
                supplies.flatten(mix, supplies.POOLS, set(), {"小麦": set()})

    def test_negative_stack_cases(self):
        for row in (("minecraft:torch", 1, 1), ("minecraft:torch", 65, 1),
                    ("minecraft:torch", 4, False), ("minecraft:torch", 4, 0),
                    ("minecraft:air", 8, 1), ("factory_blocks:gears", 4, 1),
                    ("minecraft:copper_ingot", 2, 1), ("mekanism:hdpe_sheet", 4, 1),
                    ("immersiveengineering:component_steel", 8, 1)):
            with self.subTest(row=row), self.assertRaises(ValueError):
                supplies.validate(self.nodes, dict(supplies.POOLS, bad=(row,)))

    def test_ambiguous_or_bypassed_first_item(self):
        for bad in (dict(self.nodes["g_1023"], min=1),
                    dict(self.nodes["g_1023"], items=["other:target"])):
            with self.assertRaisesRegex(ValueError, "unconditionally"):
                supplies.validate(dict(self.nodes, g_1023=bad), supplies.POOLS)
        with self.assertRaisesRegex(ValueError, "overlaps"):
            supplies.validate(dict(self.nodes, another={"items": ["immersiveengineering:ingot_steel"]}), supplies.POOLS)

    def test_every_table_gated_and_exact(self):
        before = supplies.eligible_before(self.nodes)
        for key, p in self.payouts.items():
            entries = self.tables[p.table]
            total = sum(w for _, _, w in entries)
            shares = Counter()
            outer_total = sum(w for _, w in p.mix)
            for name, outer in p.mix:
                rows = supplies.POOLS[name]
                inner_total = sum(w for _, _, w in rows)
                for item, count, inner in rows:
                    count = count[p.tier - 1] if isinstance(count, tuple) else count
                    shares[item, count] += Fraction(outer * inner, outer_total * inner_total)
            self.assertEqual({(i, n): Fraction(w, total) for i, n, w in entries}, shares)
            for item, count, weight in entries:
                if item in supplies.GATES:
                    self.assertIn(supplies.GATES[item], before(key))
                self.assertTrue(1 <= count <= 16 and weight > 0)

    def test_unclaimed_dilithium_uses_the_earlier_route(self):
        # The old book required only cargo_grow, before launch_exit was added.
        key = "orbital_dilithium"
        earlier = supplies.ancestry(self.nodes)("cargo_grow") | {"cargo_grow"}
        for gate in ("aether_silicon", "arc_insulation"):
            self.assertIn(gate, supplies.ancestry(self.nodes)(key))
            self.assertNotIn(gate, earlier)
        entries = self.tables[self.payouts[key].table]
        for item, _, _ in entries:
            if item in supplies.GATES:
                self.assertIn(supplies.GATES[item], earlier)
        self.assertEqual(self.payouts[key].amount, 24)

    def test_gated_quest_tags(self):
        # Expand nested item tags from the installed game, NeoForge and KubeJS data.
        # Conservatively union optional/conditional members, as in quest_sources.
        targets = {}
        quest_sources.catalog(tag_targets=targets)
        client = quest_sources.client_jar()
        root = quest_sources.ROOT
        jars = [client, *sorted((root / "mods").glob("*.jar"))]
        tags = quest_sources.scan(jars, root / "kubejs/data", quest_sources.neoforge_jar(client))[-1]
        filters = set().union(*targets.values())
        self.assertTrue(filters)
        items = {i for rows in self.tables.values() for i, _, _ in rows}
        matches = {(item, tag) for tag in filters for item in items & quest_sources.members(tags, tag)}
        self.assertEqual(matches, set(supplies.TAG_TARGETS.items()))

    def test_equipment_and_materials(self):
        tools = set()
        items = set()
        for key, payout in self.payouts.items():
            for item, count, _ in self.tables[payout.table]:
                items.add(item)
                if item in supplies.TOOLS:
                    self.assertEqual((key, count), ("g_0122", 1))
                    tools.add(item)
        self.assertEqual(tools, supplies.TOOLS)
        self.assertEqual(self.payouts["g_0122"].mix, (("铁工具", 1),))
        self.assertFalse(items & {"minecraft:ladder", "minecraft:arrow", "enderio:industrial_insulation"})
        self.assertTrue({"immersiveengineering:ingot_steel", "adv_rocketry:item_io_circuit_board",
                         "mekanism:elite_control_circuit", "minecraft:gold_ingot"} <= items)

    def test_slot_layout(self):
        code = rewards.table_code(1, 1)
        ids = {rewards.slot_code(code, index) for index in range(1, 255)}
        self.assertNotIn(code, ids)
        self.assertEqual(len(ids), 254)
        self.assertEqual(rewards.slot_code(code, 1), "47C101FFFF0001F1")
        with self.assertRaises(ValueError):
            rewards.slot_code(code, 255)

    def test_food_rewards_only_on_ground(self):
        reward_ids = []
        for key, payout in self.payouts.items():
            q = self.nodes[key]
            code = q["_uid"]
            legacy = (code[:-2] + "91" if q.get("code") and not q["_source"].endswith("/beam.json")
                      else campaign.uid(code[:6], key + "/xp"))
            ids = rewards.reward_ids(q, payout, legacy)
            field = rewards.quest_rewards(q, payout, legacy)
            expected = 3 if payout.stage == 1 else 2
            self.assertEqual(len(ids), expected, key)
            self.assertEqual(ids[:2], (legacy, code[:-2] + "92"), key)
            self.assertEqual(field.count('type: "random"'), 2 if payout.stage == 1 else 1, key)
            if payout.stage == 1:
                self.assertEqual(ids[2], code[:-2] + "93", key)
                self.assertIn(f'id: "{ids[2]}", type: "random", table_id: {int(food.TABLE_ID, 16)}L', field)
                self.assertTrue(field.endswith("]"), key)
            else:
                self.assertNotIn(code[:-2] + "93", field, key)
            reward_ids.extend(ids)
        self.assertEqual(len(reward_ids), 3749)
        self.assertEqual(len(set(reward_ids)), 3749)
        self.assertEqual(sum(1 for rid in reward_ids if rid.endswith("93")), 419)
        self.assertEqual(sum(1 for rid in reward_ids if rid.endswith("92")), 1665)

    def test_food_table_contents(self):
        total = food.validate()
        self.assertEqual(total, 126)
        entries = [(item, count, weight) for item, _, count, weight in food.FOODS]
        self.assertEqual(len(entries), 17)
        items = {item for item, _, _ in entries}
        required = {"minecraft:bread", "minecraft:baked_potato", "minecraft:apple",
                    "minecraft:carrot", "farmersdelight:egg_sandwich"}
        self.assertTrue(required <= items)
        self.assertTrue(any(item.startswith("minecraft:cooked_") for item in items))
        self.assertEqual(len(items), len(entries))
        self.assertEqual(len({(item, count) for item, count, _ in entries}), len(entries))
        for item, count, weight in entries:
            self.assertRegex(item, r"^[a-z0-9_.-]+:[a-z0-9_./-]+$")
            self.assertTrue(type(count) is int and 1 <= count <= 3, item)
            self.assertTrue(type(weight) is int and 0 < weight < 2**31, item)
        weights = {item: weight for item, _, weight in entries}
        self.assertEqual(max(weights, key=weights.get), "minecraft:bread")
        self.assertEqual(min(weights, key=weights.get), "minecraft:golden_apple")
        self.assertEqual(food.slot_code(1), "47C1F00D00000101")
        slot_ids = {food.slot_code(slot) for slot in range(1, 255)}
        self.assertEqual(len(slot_ids), 254)
        self.assertNotIn(food.TABLE_ID, slot_ids)
        with self.assertRaises(ValueError):
            food.slot_code(255)
        # Independent evidence from installed jars: c:foods membership, item model, no trade conflicts.
        foods = quest_sources.members(game_tags(), "c:foods")
        self.assertEqual(items - foods, set())
        self.assertEqual({item for item in items if not has_item_model(item)}, set())
        self.assertEqual(items & supplies.conflicts(), set())

    def test_food_table_file_and_titles(self):
        path = campaign.BOOK / "reward_tables" / food.FILE_NAME
        content = self.files[path]
        self.assertTrue(path.is_file() and path.read_text("utf8") == content)
        self.assertIn(f'\tid: "{food.TABLE_ID}"', content)
        self.assertIn("\torder_index: 220", content)
        self.assertIn("\tuse_title: true", content)
        self.assertIn("\tloot_size: 1", content)
        self.assertIn('\ticon: { id: "minecraft:bread", count: 1, components: ', content)
        entry_ids = re.findall(r'id: "(47C1F00D000001[0-9A-F]{2})", type: "item"', content)
        self.assertEqual(entry_ids, [food.slot_code(index) for index in range(1, len(food.FOODS) + 1)])
        for (item, _, count, weight) in food.FOODS:
            self.assertIn(f'item: {{ id: "{item}", count: 1 }}, count: {count}, weight: {weight}', content)
        tables = [p for p in self.files if p.parent.name == "reward_tables"]
        self.assertEqual(len(tables), 221)
        self.assertEqual(len([p for p in tables if p.name.startswith("ctc_supply_")]), 220)
        zh = self.files[campaign.BOOK / "lang/zh_cn.snbt"]
        en = self.files[campaign.BOOK / "lang/en_us.snbt"]
        zh_title = f'reward_table.{food.TABLE_ID}.title: "{food.TITLE_ZH}"'
        en_title = f'reward_table.{food.TABLE_ID}.title: "{food.TITLE_EN}"'
        self.assertIn(zh_title, zh)
        self.assertIn(en_title, en)
        self.assertNotIn(food.TITLE_ZH, en)

    def test_book_ids_unique_and_report_current(self):
        seen = {}
        pattern = re.compile(r'\bid: "([0-9A-F]{16})"')
        for path, text in self.files.items():
            if path.parent.name not in ("chapters", "reward_tables") and path.name != "chapter_groups.snbt":
                continue
            for code in pattern.findall(text):
                self.assertNotIn(code, seen, f"{code} in {seen.get(code)} and {path}")
                self.assertLess(int(code, 16), 2**63)
                seen[code] = str(path)
        self.assertIn(food.TABLE_ID, seen)
        for index in range(1, len(food.FOODS) + 1):
            self.assertIn(food.slot_code(index), seen)
        reward_ids = []
        for path, text in self.files.items():
            if path.parent.name != "chapters":
                continue
            for block in re.findall(r"rewards:\s*\[(.*?)\]", text, re.S):
                reward_ids.extend(re.findall(r'id: "([0-9A-F]{16})"', block))
        self.assertEqual(len(reward_ids), 3749)
        self.assertTrue(set(reward_ids) <= set(seen))
        self.assertEqual(len(set(reward_ids)), 3749)
        report = Path(__file__).resolve().parents[1] / "docs/QUEST_SUPPLIES.md"
        body = supplies.report(self.payouts, self.tables, rewards.STAGES, rewards.TIERS)
        self.assertEqual(report.read_text("utf8"), body)
        self.assertIn("## 地面时代前期干粮表（额外第三项奖励）", body)
        self.assertIn(food.TABLE_ID, body)
        for item, label, count, weight in food.FOODS:
            self.assertIn(f"| {item} | {label} | {count} | {weight} |", body)


if __name__ == "__main__":
    main()
