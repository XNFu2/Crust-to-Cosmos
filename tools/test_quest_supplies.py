"""Offline. python -X utf8 -B tools/test_quest_supplies.py"""
from collections import Counter
from fractions import Fraction
from pathlib import Path
from unittest import TestCase, main

import quest_sources
from quests import campaign, rewards, supplies


class SupplyTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = campaign.read_pages()
        cls.nodes = {q["id"]: q for _, _, page in cls.pages for q in page["quests"]}
        cls.payouts, cls.tables = rewards.audit(cls.pages)

    def test_one_paid_draw_and_exact_budget(self):
        self.assertEqual((len(self.payouts), sum(p.amount for p in self.payouts.values())), (1664, 21122))
        self.assertEqual(Counter(p.tier for p in self.payouts.values()), {1: 896, 2: 757, 3: 11})
        self.assertEqual(set(self.tables), {p.table for p in self.payouts.values()})
        self.assertNotIn("guide_zoom", self.payouts)
        for n, amount in enumerate((10, 6, 6, 6, 6), 4):
            self.assertEqual(self.payouts[f"g_060{n}"].amount, amount)

    def test_lowercase_filename_preserves_uppercase_ids(self):
        text = {}
        tables = {rewards.table_code(1, 2, n): (("minecraft:torch", 1, 1),) for n in (10, 0)}
        files = rewards.reward_files(Path("."), text, tables)
        self.assertEqual([p.name for p in files], ["ctc_supply_1_2.snbt", "ctc_supply_1_2_00a.snbt"])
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


if __name__ == "__main__":
    main()
