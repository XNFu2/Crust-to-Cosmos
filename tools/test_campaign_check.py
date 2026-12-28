"""In-memory campaign checks. Run python -B tools/test_campaign_check.py."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import unittest
from unittest.mock import patch

from campaign_check import (AR, CTC, PLATE, SAMPLE, check_assets, check_station, check_creative,
                            check_sources, check_mill, check_quantum, check_sampling, commands,
                            first_cores, generated, launch, read, returns, check_foundry, ROTOR, INSERT)


class Orders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.enterClassContext(redirect_stdout(StringIO()))
        cls.rows, cls.groups = generated()
        cls.registered, cls.lang = check_assets()

    def edit(self, key):
        self.recipes = self.rows.copy()
        self.recipes[key] = deepcopy(self.rows[key])
        return self.recipes[key]

    def test_slot(self):
        self.edit(AR + "legacy/spacestationidchip")["key"]["L"]["strict"] = False
        with self.assertRaisesRegex(ValueError, "blank parts"):
            check_station(self.recipes, self.registered)

    def test_station_card(self):
        for key in (AR + "processing/elevatorchip", "draconicevolution:dislocator_receptacle"):
            with self.subTest(key=key):
                recipe = self.edit(key)
                item = recipe["inputs"][0] if "inputs" in recipe else recipe["key"]["W"]
                item["item"] = AR + "station_id_chip"
                with self.assertRaisesRegex(ValueError, "Station card risk"):
                    check_station(self.recipes, self.registered)

    def test_bypass(self):
        self.edit(CTC + "deep/binary_telescope")["key"]["W"] = {"item": AR + "warp_controller"}
        with self.assertRaisesRegex(ValueError, "record source"):
            check_station(self.recipes, self.registered)

    def test_campaign(self):
        check_sources(self.rows, self.registered)
        launch(self.rows)
        returns(self.rows, self.registered, self.lang)

    def test_collision_costs(self):
        for key, symbol, msg in (("oritech:crafting/particlecontroller", "A", "accelerator boards"),
                                 (CTC + "launch/inertial_unit", "B", "beam crystal")):
            with self.subTest(key=key):
                self.edit(key)["key"][symbol] = {"item": "minecraft:dirt"}
                with self.assertRaisesRegex(ValueError, msg):
                    launch(self.recipes)

    def test_unearned_outputs(self):
        for item in (SAMPLE, PLATE, CTC + "plasma_billet", CTC + "flux_concentrate", ROTOR, INSERT):
            with self.subTest(item=item):
                rows = self.rows | {"test:bypass": {"result": {"id": item}}}
                with self.assertRaisesRegex(ValueError, "Review sources"):
                    check_sources(rows, self.registered)

    def test_mill(self):
        for key in ("separation/pyrite/secondary", "flux_concentrate", "refining/plasma_billet"):
            with self.subTest(key=key):
                self.edit(CTC + "mill/" + key)["outputs"][-1]["count"] -= 1
                with self.assertRaisesRegex(ValueError, "mill batch"):
                    check_mill(self.recipes)
        self.edit(CTC + "mill/plasma_controller")["techLevel"] = "draconium"
        with self.assertRaisesRegex(ValueError, "mill controller"):
            check_mill(self.recipes)

    def test_core_grid(self):
        for symbol, line in (("B", 4), ("F", 2)):
            with self.subTest(symbol=symbol):
                order = self.edit(CTC + "cosmos/expedition_core")
                order["pattern"][line] = order["pattern"][line].replace(symbol, " ", 1)
                with self.assertRaisesRegex(ValueError, "9x9 core costs"):
                    first_cores(self.recipes)

    def test_early_cargo(self):
        self.edit(CTC + "cosmos/field_coil")["ingredients"][0]["ingredient"]["item"] = CTC + "meteoric_laminate"
        with self.assertRaisesRegex(ValueError, "Premature expedition input"):
            first_cores(self.recipes)

    def test_quantum_tool(self):
        for key in (PLATE, CTC + "quantum/refit/ferrous_probe", CTC + "quantum/refit/spectral_probe"):
            with self.subTest(key=key):
                self.edit(key)["ingredients"][0]["consume"] = True
                with self.assertRaisesRegex(ValueError, "retained quantum tool"):
                    check_quantum(self.recipes)

    def test_probe_plates(self):
        for name in ("ferrous_probe", "spectral_probe"):
            with self.subTest(name=name):
                self.edit(CTC + "deep/" + name)["key"]["Q"] = {"item": "minecraft:dirt"}
                with self.assertRaisesRegex(ValueError, "plate per probe"):
                    check_quantum(self.recipes)

    def test_sample_gate(self):
        def wrong_dimension(path):
            row = read(path)
            if path.stem == "expose":
                row["criteria"]["expose"]["conditions"]["location"][0]["predicate"]["dimension"] = "minecraft:overworld"
            return row

        with patch("campaign_check.read", wrong_dimension), self.assertRaisesRegex(ValueError, "exposure trigger"):
            check_sampling(self.rows)
        with patch("campaign_check.commands", lambda path: [] if path.stem == "spend" else commands(path)):
            with self.assertRaisesRegex(ValueError, "spend one cartridge"):
                check_sampling(self.rows)
        self.edit(CTC + "astro/cartridge")["inputs"][0]["count"] = 2
        with self.assertRaisesRegex(ValueError, "cartridge cost"):
            check_sampling(self.recipes)
        self.edit(CTC + "deep/binary_telescope")["key"]["Y"] = {"item": "minecraft:dirt"}
        with self.assertRaisesRegex(ValueError, "telescope sample"):
            check_sampling(self.recipes)

    def test_foundry_rotor(self):
        recipe = self.edit(CTC + "deep/foundry_rotor")
        recipe["key"]["Q"] = {"item": "minecraft:dirt"}
        with self.assertRaisesRegex(ValueError, "9x9 foundry rotor"):
            check_foundry(self.recipes)
        recipe = self.edit(CTC + "deep/foundry_rotor")
        recipe["pattern"][0] = " " * 9
        with self.assertRaisesRegex(ValueError, "9x9 foundry rotor"):
            check_foundry(self.recipes)
        self.edit(CTC + "deep/stellar_foundry")["catalyst"] = {"item": CTC + "drive_chamber"}
        with self.assertRaisesRegex(ValueError, "foundry fusion"):
            check_foundry(self.recipes)

    def test_insert_orders(self):
        for suffix in ("", "_batch"):
            with self.subTest(suffix=suffix):
                key = CTC + "deep/phase_insert" + suffix
                self.edit(key)["inputs"][1]["item"] = "minecraft:dirt"
                with self.assertRaisesRegex(ValueError, "phase insert"):
                    check_foundry(self.recipes)
                self.edit(key)["outputs"][0]["count"] += 1
                with self.assertRaisesRegex(ValueError, "phase insert"):
                    check_foundry(self.recipes)

    def test_postgame_resupply(self):
        self.edit(CTC + "deep/crystal_blanks")["ingredients"][1]["ingredient"]["item"] = "minecraft:dirt"
        with self.assertRaisesRegex(ValueError, "postgame resupply"):
            returns(self.recipes, self.registered, self.lang)

    def test_tank(self):
        recipe = self.edit(CTC + "infinity/exchange/from_oritech")
        recipe["type"] = "minecraft:stonecutting"
        recipe["ingredient"], = recipe.pop("ingredients")
        with self.assertRaisesRegex(ValueError, "Unsafe creative exchange"):
            check_creative(self.recipes, self.groups)

    def test_cost(self):
        for key, value in (("item", "minecraft:dirt"), ("strict", False), ("consume", True)):
            with self.subTest(key=key):
                parts = self.edit(CTC + "infinity/power")["ingredients"]
                if key == "consume":
                    next(part for part in parts if not part[key])[key] = value
                elif key == "item":
                    next(p["ingredient"] for p in parts if p["ingredient"].get(key) == INSERT)[key] = value
                else:
                    next(p["ingredient"] for p in parts if key in p["ingredient"])[key] = value
                with self.assertRaisesRegex(ValueError, "creative"):
                    check_creative(self.recipes, self.groups)


if __name__ == "__main__":
    unittest.main()
