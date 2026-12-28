"""Apply explicit stage decisions to copies of installed recipes. Python 3.11+.
Use --write for the owned KubeJS file. Default only checks for drift.
Retains each serializer, all original conditions, output components and quantities.
"""
import argparse
import json
from pathlib import Path
import re
from zipfile import ZipFile

MC = Path(__file__).resolve().parents[1] / "minecraft"
SCRIPT = MC / "kubejs/server_scripts/recipe/ground/device_routes.js"
CTRL = "crust_to_cosmos:industrial_control_unit"
CONTACT = "crust_to_cosmos:pressed_contact"
RELAY = "crust_to_cosmos:electromechanical_relay"
FE = "immersiveengineering:component_iron"
MV = "immersiveengineering:coil_mv"
PULSE = "enderio:pulsating_alloy_ingot"
CASE = "enderio:void_chassis"
CORE = "oritech:machine_core_1"
ADV = "oritech:advanced_computing_engine"
STEEL = "immersiveengineering:component_steel"
CIRCUIT = "mekanism:basic_control_circuit"
FALSE = [{"type": "neoforge:false"}]


def load():
    index = {}
    for path in sorted((MC / "mods").glob("*.jar")):
        with ZipFile(path) as z:
            for f in z.namelist():
                m = re.fullmatch(r"data/([^/]+)/recipe/(.+)\.json", f)
                if m:
                    index.setdefault(":".join(m.groups()), []).append((path, f))
    return index


def original(index, key):
    matches = index.get(key, [])
    if len(matches) != 1:
        raise ValueError(f"Expected one original for {key}, found {matches}")
    jar, path = matches[0]
    with ZipFile(jar) as z:
        return json.loads(z.read(path))


def build(index):
    changes = {}
    def edit(key):
        if key in changes:
            raise ValueError("Duplicate " + key)
        changes[key] = original(index, key)
        return changes[key]

    def off(key):
        row = edit(key)
        changes[key] = {"type": row["type"], "neoforge:conditions": FALSE}

    def slot(key, *pairs):
        # Coordinates refer to the original pattern. Verify the old symbol as well.
        row = edit(key)
        grid = [list(line) for line in row["pattern"]]
        for xy, expected, item in pairs:
            y, x = divmod(xy, 10)
            if grid[y][x] != expected:
                raise ValueError(f"{key} {xy} expected {expected}, got {grid[y][x]}")
            sym = next(s for s in "ZXVUTQJK987654321" if s not in row["key"])
            grid[y][x] = sym
            row["key"][sym] = {"item": item}
        row["pattern"] = ["".join(line) for line in grid]
        row["key"] = {k: v for k, v in row["key"].items() if k in "".join(row["pattern"])}
        return row

    # The gold/silver kiln and the IG-fed blast furnace are the initial alloy routes.
    for key in ["crafting/alloy/steel", "crafting/alloy/electrum", "compat/enderio/alloy/steel",
                "compat/immersiveengineering/alloying/electrum", "compat/immersiveengineering/arcalloying/electrum",
                "compat/mekanism/infusing/electrum_dust"]:
        off("oritech:" + key)
    off("immersiveengineering:crafting/electrum_mix")
    for alloy in ("infused_alloy", "reinforced_alloy", "atomic_alloy", "refined_obsidian_dust"):
        off("oritech:foundry/alloy/compat/mekanism/" + alloy)
    for alloy, inputs, ticks in [
        ("steel", [{"item": "crust_to_cosmos:steel_charge"}, {"tag": "c:dusts/coal_coke"}], 240),
        ("electrum", [{"tag": "c:ingots/gold"}, {"tag": "c:ingots/silver"}], 160),
        ("biosteel", [{"item": "oritech:raw_biopolymer"}, {"item": "immersiveengineering:ingot_steel"}], 160)
    ]:
        row = edit("oritech:foundry/alloy/" + alloy)
        row.update(ingredients=inputs, time=ticks)
        if alloy == "electrum":
            row["results"][0]["count"] = 2
    for prefix, field in [("alloying", "input0"), ("arcalloying", "input")]:
        row = edit("oritech:compat/immersiveengineering/" + prefix + "/biosteel")
        row[field] = {"item": "immersiveengineering:ingot_steel"}
    # IE and IP arc furnaces require an industrial build. Keep their coke routes.
    slot("adv_rocketry:legacy/arcfurnace", (21, "b", CORE))
    slot("adv_rocketry:legacy/structuremachine", (11, " ", CTRL))
    slot("adv_rocketry:item_conduit", (11, "C", CASE))
    transceiver = slot("adv_rocketry:legacy/wirelesstransciever", (10, " ", PULSE), (12, " ", PULSE))
    # Match the default item components exactly, as for the other data cards in cargo.
    card = "adv_rocketry:item_data_storage"
    if transceiver["key"]["d"] != {"item": card}:
        raise ValueError("Unexpected wireless transceiver data card")
    transceiver["key"]["d"] = {"type": "neoforge:components", "items": card, "components": {}, "strict": True}

    # Ground storage is wired. Linking two inventories is a distinct industrial capability.
    slot("enderchests:ender_pouch", (0, " ", PULSE), (22, " ", CTRL))
    for key in ["endertanks:tank", "endertanks:bucket"]:
        slot(key, (0, "#", PULSE), (22, "#", CTRL))
    slot("functionalstorage:ender_drawer", (1, "P", PULSE), (21, "P", CTRL))
    slot("sophisticatedcore:ender_linker", (11, "O", CTRL), (1, "E", PULSE))
    slot("entangled:block", (1, "B", CORE), (21, "B", PULSE), (10, "B", CTRL))
    slot("toms_storage:wireless_terminal", (1, "C", CTRL), (20, "P", PULSE))
    slot("modularrouters:modular_router", (1, "B", CASE), (21, "B", CTRL))
    slot("sfm:manager", (11, "C", CTRL), (21, "B", CORE))
    slot("logisticsnetworks:computer", (21, "C", CTRL))
    slot("logisticsnetworks:logistics_node", (1, "R", CTRL), (21, "T", PULSE))
    slot("integrateddynamics:crafting/cable", (11, "R", CONTACT), (1, "S", CASE))["result"]["count"] = 12
    slot("integrateddynamics:crafting/part_connector_mono_directional", (11, "C", PULSE))
    slot("xnet:wireless_router", (1, "C", CTRL), (21, "r", PULSE))
    slot("appflux:flux_accessor", (10, "I", CORE), (12, "I", MV))

    # Only restrict the independent starting devices. Keep data-clearing, resizing,
    # storage conversions and existing smithing paths intact where they consume a tier.
    for kind in ("player", "block"):
        slot(f"wirelesschargers:basic_wireless_{kind}_charger", (10, "B", MV), (12, "B", CTRL))
    edit("powah:energizing/ender_core")["ingredients"] = [
        {"item": part} for part in ("minecraft:ender_eye", "powah:capacitor_basic_tiny",
                                    "actuallyadditions:restonia_crystal", "oritech:magnetic_coil", PULSE)
    ]
    slot("powah:crafting/player_tranmitter_starter", (21, "r", CORE))
    slot("powah:crafting/dielectric_casing", (11, " ", CONTACT))
    slot("powah:crafting/reactor_starter", (1, "l", CTRL), (21, "l", CORE))
    slot("ultimatesolarpanels:solar_panel_rcp", (11, " ", CORE), (21, "c", CTRL))
    slot("ultimatesolarpanels:quantum_solar_panel_rcp", (1, "a", ADV))
    for tier in ("ferricore", "blazegold", "celestigem", "eclipse_alloy"):
        slot("justdynathings:" + tier + "_solar_panel", (1, "L", CORE))
    slot("dysoncubeproject:em_railejector_controller", (1, "R", ADV))
    slot("dysoncubeproject:ray_receiver_controller", (21, "I", ADV))
    slot("oritech:crafting/controller", (1, " ", CTRL), (21, " ", "oritech:machine_core_4"))
    slot("generatorgalore:generators/copper_generator", (21, "R", CTRL))
    slot("ironfurnaces:augments/augment_generator", (11, "X", RELAY))
    for kind in ("combustion", "geothermal", "culinary", "ender", "nether", "pink", "potion", "soul", "statue", "tnt", "xp"):
        component = FE if kind == "combustion" else STEEL if kind in ("geothermal", "culinary") else CTRL
        slot("simplegens:simple/" + kind, (21, "S", component))
    slot("simplegens:simple/turbine", (21, "R", CTRL))
    slot("mekanismgenerators:generator/heat", (1, "I", "mekanism:steel_casing"))
    slot("mekanismgenerators:generator/solar", (11, "I", CIRCUIT))
    slot("mekanismgenerators:generator/wind", (11, "A", "mekanism:steel_casing"))
    for kind in ("universal_cable", "mechanical_pipe"):
        slot("mekanism:transmitter/" + kind + "/basic", (0, "S", CIRCUIT))
    # MO 0.9.3 InventoryInscriber restricts slot 0 to an isolinear circuit.
    # Slot 1 accepts the matching Mek part. Both are consumed on each upgrade.
    slot("matteroverdrive:isolinear_circuit_tier1", (10, "R", CIRCUIT))
    for i, tier in enumerate(("advanced", "elite", "ultimate"), start=2):
        row = edit("matteroverdrive:item2item/inscriber/isolinear_circuit_tier" + str(i))
        row["iteminputs"] = [
            {"count": 1, "item": "matteroverdrive:isolinear_circuit_tier" + str(i - 1)},
            {"count": 1, "item": "mekanism:" + tier + "_control_circuit"},
        ]

    # Resource generation, time scaling and independent ore recipes.
    slot("industrialforegoing:machine_frame_pity", (11, "R", CTRL))
    for material in ("fluid", "ore"):
        row = slot("industrialforegoing:" + material + "_laser_base", (21, "r", ADV))
        if material == "ore":
            row["key"]["b"] = {"item": "immersivegeology:crushed_ore_hematite"}
    slot("hostilenetworks:sim_chamber", (21, "C", CORE))
    slot("hostilenetworks:loot_fabricator", (21, "C", CASE))
    slot("justdirethings:time_wand", (0, " ", ADV))
    slot("justdynathings:ticker", (1, "T", ADV))
    off("justdynathings:creative_goo")
    off("pneumaticcraft:amadron/emerald_to_oil")
    for machine in ("squeezer", "mechanical_squeezer"):
        for name in ("raw_iron", "raw_gold", "raw_copper", "raw_aluminum", "raw_silver", "raw_platinum",
                     "raw_lead", "raw_tin", "raw_uranium", "raw_osmium", "raw_nickel", "raw_zinc",
                     "raw_tungsten", "raw_cobalt", "raw_ardite", "raw_mithril", "gem_diamond",
                     "gem_emerald", "netherrite_scrap"):
            off("integrateddynamics:" + machine + "/ore/" + name)
    # Two more biosteel routes use loose iron despite joining the steel ingot tag.
    edit("oritech:compat/enderio/alloy/biosteel")["inputs"][0] = {"item": "immersiveengineering:ingot_steel", "count": 1}
    edit("oritech:compat/mekanism/infusing/biosteel_dust")["item_input"] = {"item": "immersiveengineering:ingot_steel", "count": 1}
    # The three IF ore machines are independent of the mining laser.
    slot("industrialforegoing:washing_factory", (20, "a", ADV))
    slot("industrialforegoing:fluid_sieving_machine", (11, "g", ADV))
    slot("industrialforegoing:fermentation_station", (1, "w", ADV))
    slot("woot_revived:factory_base", (1, "b", CASE))
    slot("woot_revived:heart", (21, "a", CORE))
    slot("mob_grinding_utils:recipe_entity_spawner", (11, "R", CTRL))
    edit("mob_grinding_utils:gm_chicken_feed")["ingredients"].append({"item": PULSE})
    slot("growthacceleratortiers:cranked_growth_accelerator", (1, "C", CTRL))
    replicator = slot("matteroverdrive:replicator", (1, "C", "matteroverdrive:isolinear_circuit_tier4"),
                      (10, "I", ADV), (12, "I", "mekanism:ultimate_control_circuit"))
    for symbol, part in (("P", "pattern_drive"), ("F", "network_flash_drive")):
        item = "matteroverdrive:" + part
        if replicator["key"][symbol] != {"item": item}:
            raise ValueError("Unexpected MO drive " + symbol)
        replicator["key"][symbol] = {"type": "neoforge:components", "items": item, "components": {}, "strict": True}
    return changes


def render(changes):
    lines = ["// Generated by tools/device_policy.py --write. Edit the policy, then regenerate.",
             "ServerEvents.generateData('after_mods', event => {"]
    for key, data in sorted(changes.items()):
        path = key.replace(":", ":recipe/")
        body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        lines.append(f"    event.json('{path}', {body})")
    return "\n".join(lines + ["})", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    changes = build(load())
    content = render(changes)
    if args.write:
        SCRIPT.write_text(content, encoding="utf8")
    elif SCRIPT.read_text(encoding="utf8") != content:
        raise SystemExit("Recipe drift. Review installed JARs and rerun with --write.")
    print("Checked", len(changes), "device routes,", sum(x.get("neoforge:conditions") == FALSE for x in changes.values()), "disabled")
