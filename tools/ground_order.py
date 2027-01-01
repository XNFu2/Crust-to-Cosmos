"""Compare four assembly routes using the current CTC data generators, offline.

python -B tools/ground_order.py --blocks 24 --relays-in-stock 3
python -B tools/ground_order.py --units 1
python -B tools/ground_order.py --check --after-first --blocks 28
python -B tools/ground_order.py --metals --after-first --blocks 24 [--wire-mold]
python -B tools/ground_order.py --blocks 48 --arc --oil
Requires Python 3.11+ and Node. No writes. Each route rounds up its own lots.
Assumes IE recipes enabled. Excludes plant and tooling from repeat orders.
--check verifies a selected dependency path, not runtime registration or play.
"""
import argparse
from collections import Counter
import sys
import tomllib

from ground_check import FALSE, ROOT, generated, opening
from industry.metals import HAND, HAMMER, STAINLESS, BRONZE
from industry.gearing import check_routes
from route_scan import ends, index_jars

CTC = "crust_to_cosmos:"
BLOCK = "immersivetechnology:technology_engineering"
UNIT = CTC + "industrial_control_unit"
RELAY = CTC + "electromechanical_relay"
CONTACT = CTC + "pressed_contact"
IE = "immersiveengineering:"
AA = "actuallyadditions:"
IG = "immersivegeology:"
SEALED = CTC + "sealed_circuit"
GLASS = IE + "insulating_glass"
CRYSTAL = AA + "restonia_crystal"
PLATE = "#c:plates/electrum"
WIRE = "#c:wires/copper"
WAX = "immersivepetroleum:paraffin_wax"
IP = "immersivepetroleum:"
COPPER = (IG + "crushed_ore_copper", IG + "crushed_ore_cuprite")
ORE = "clean native copper OR cuprite"
BUCKET = "minecraft:bucket"
CUTTER = IE + "wirecutter"
POWER = "Press: base FE"
HAMMER_USES = "Tool: hammer uses"
CUTTER_USES = "Tool: wirecutter uses"
LASER = "Reconstructor: base FE"
M = "malum:"
ALTAR = M + "spirit_altar"
STAND = M + "runewood_item_stand"
GOLD = M + "hallowed_gold_nugget"
SOUL = M + "soul_stained_steel_ingot"
STEEL_NUGGET = M + "soul_stained_steel_nugget"
PLATING = M + "soul_stained_steel_plating"
STONE = M + "refined_soulstone"
FRAGMENT = M + "arcane_charcoal_fragment"
ASPECTS = ("sacred", "arcane", "wicked", "earthen")
SPIRITS = tuple(M + name + "_spirit" for name in ASPECTS)
RITUAL = CTC + "ritual/"
INFUSION = M + "spirit_infusion/"


def ingredients(recipe):
    kind = recipe["type"]
    if kind in ("minecraft:crafting_shaped", IE + "turn_and_copy", IE + "shaped_fluid"):
        return [recipe["key"][c] for row in recipe["pattern"] for c in row if c != " "]
    if kind == "minecraft:crafting_shapeless":
        return recipe["ingredients"]
    if kind == IE + "blueprint":
        return recipe["inputs"]
    if kind == IE + "metal_press":
        return [recipe["input"]]
    if kind == IE + "alloy":
        return [recipe["input0"], recipe["input1"]]
    if kind == IE + "arc_furnace":
        return [recipe["input"], *recipe["additives"]]
    if kind == M + "spirit_infusion":
        return [recipe["input"], *recipe["extraInputs"],
                *({"item": part["type"] + "_spirit", "count": part["count"]} for part in recipe["spirits"])]
    if kind in ("minecraft:smelting", AA + "laser", "horsepowered:chopping"):
        return [recipe["ingredient"]]
    raise ValueError(f"Unsupported recipe type: {kind}")


def expand(needs, recipe, item):
    """Consume stock first. Negative counts represent leftovers for this order."""
    if recipe.get("neoforge:conditions") == FALSE:
        raise ValueError("Disabled recipe for " + item)
    result = recipe["results"][0] if "results" in recipe else recipe["result"]
    output = result.get("basePredicate", result)
    if output.get("id", "#" + output.get("tag", "")) != item:
        raise ValueError(f"Unexpected output for {item}: {result}")
    size = result.get("count", 1)
    if size < 1:
        raise ValueError(f"Invalid batch size for {item}")
    lots = (max(0, needs[item]) + size - 1) // size
    needs[item] -= lots * size
    for entry in ingredients(recipe):
        if isinstance(entry, list):
            if sorted(entry, key=lambda v: v["item"]) != [{"item": v} for v in COPPER]:
                raise ValueError(f"Review alternatives: {entry}")
            needs[ORE] += lots
            continue
        key = entry.get("basePredicate", entry)
        if key.get("type") == IE + "fluid_stack" and key.get("tag") == "c:creosote":
            needs["Creosote (mB)"] += key["amount"] * lots
            continue
        if set(key) - {"count"} == {"item"}:
            label = key["item"]
        elif set(key) - {"count"} == {"tag"}:
            label = "#" + key["tag"]
        else:
            raise ValueError(f"Unsupported ingredient: {entry}")
        needs[label] += entry.get("count", 1) * lots
    return lots


def glass_cost(needs, recipes, arc):
    route = "arcfurnace" if arc else "alloysmelter"
    expand(needs, recipes[IE + route + "/insulating_glass"], GLASS)
    if not arc:
        expand(needs, recipes[IE + "smelting/slag_glass"], IE + "slag_glass")


def compare(recipes, blocks, units, relays, contacts, arc=False, stock=None):
    start = Counter({BLOCK: blocks, UNIT: units, RELAY: -relays, CONTACT: -contacts})
    if stock:
        start.update(stock)
    expand(start, recipes["immersivetechnology:crafting/technology_engineering"], BLOCK)
    for control in ("industrial_control_unit", "insulated_control_units"):
        for relay in ("crafting/relay", "blueprint/relay_batch"):
            needs = start.copy()
            lots = expand(needs, recipes[CTC + "blueprint/" + control], UNIT)
            batches = expand(needs, recipes[CTC + relay], RELAY)
            expand(needs, recipes[CTC + "metalpress/electrum_contacts"], CONTACT)
            expand(needs, recipes[CTC + "blueprint/sealed_circuit"], SEALED)
            glass_cost(needs, recipes, arc)
            if any(needs[item] > 0 for item in (BLOCK, UNIT, CONTACT, RELAY, SEALED, GLASS)):
                raise ValueError("Dependency order changed. Review the selected recipes.")
            yield f"{control} x{lots}, {relay} x{batches}", needs


def press_parts(recipes):
    needs = Counter()
    for name in ("heavy_engineering", "rs_engineering", "dynamo"):
        needs[IE + name] = 1
        expand(needs, recipes[IE + "crafting/" + name], IE + name)
    return needs


def first_order(recipes):
    """One lot of each selected machine part, before expanding metal and altar work."""
    needs = press_parts(recipes)
    needs[AA + "atomic_reconstructor"] = 1
    for name in ("atomic_reconstructor", "iron_casing"):
        expand(needs, recipes[AA + name], AA + name)
    needs[UNIT] = 1
    for item, path in ((UNIT, "blueprint/industrial_control_unit"), (SEALED, "blueprint/sealed_circuit"),
                       (RELAY, "crafting/relay"), (CONTACT, "metalpress/electrum_contacts")):
        expand(needs, recipes[CTC + path], item)
    glass_cost(needs, recipes, False)
    return needs


def expand_part(needs, recipes, path, tag=None):
    """Resolve only the specific IE variant selected for this bill."""
    row = recipes[IE + path]
    item = row["result"]["id"]
    if tag:
        needs[item] += needs.pop("#c:" + tag, 0)
    return expand(needs, row, item)


def altar_cost(needs, recipes, *, setup=False):
    """One altar and two stands, hand-mixed spirits and the plate mold on the powered side."""
    if setup:
        needs.update({ALTAR: 1, STAND: 2})
        for item in (ALTAR, STAND):
            expand(needs, recipes[item], item)
        slab, wood = M + "runewood_planks_slab", M + "runewood_planks"
        needs[slab] += needs.pop("#malum:runewood_slabs")
        expand(needs, recipes[CTC + "chopping/runewood_planks_slab"], slab)
        needs[wood] += needs.pop("#malum:runewood_planks")
        expand(needs, recipes[CTC + "chopping/runewood"], wood)
    if needs[PLATING] > 0:
        row = recipes[RITUAL + "metalpress/plating"]
        if setup or row["mold"] != IE + "mold_plate":
            raise ValueError("Plating before power or wrong mold")
        needs[POWER] += expand(needs, row, PLATING) * row["energy"]
    expand(needs, recipes[GOLD], GOLD)
    expand(needs, recipes[STEEL_NUGGET], STEEL_NUGGET)
    for name in ("hallowed_gold_ingot", "soul_stained_steel_ingot"):
        recipe = recipes[INFUSION + name]
        if len(recipe["extraInputs"]) != 2:
            raise ValueError("Review stand count for " + name)
        expand(needs, recipe, M + name)
    for aspect, spirit in zip(ASPECTS, SPIRITS):
        expand(needs, recipes[RITUAL + "crafting/" + aspect], spirit)
    expand(needs, recipes[M + "soulstone_from_raw_smelting"], STONE)
    expand(needs, recipes[FRAGMENT], FRAGMENT)
    expand(needs, recipes[M + "arcane_charcoal_from_runewood"], M + "arcane_charcoal")
    for metal in ("gold", "iron"):
        needs["#c:ingots/" + metal] += needs.pop("minecraft:" + metal + "_ingot", 0)


def altar_stock(order):
    return {item: order[item] for item in (GOLD, STEEL_NUGGET, SOUL, STONE, FRAGMENT, *SPIRITS) if order[item] < 0}


def metal_cost(needs, recipes, *, hand=False, wire_mold=False):
    """Expand a parts order in place. Assumes reusable tools, molds and blueprints."""
    if needs[CRYSTAL] > 0:
        row = recipes[AA + "laser/crystalize_restonia_crystal"]
        needs[LASER] += expand(needs, row, CRYSTAL) * row["energy"]
    needs[POWER] += needs[PLATE] * recipes[CTC + "metalpress/electrum_contacts"]["energy"]
    for component in ("component_electronic", "component_steel", "component_iron"):
        expand_part(needs, recipes, "blueprint/" + component)
    for metal in ("iron", "steel", "copper"):
        expand_part(needs, recipes, "crafting/sheetmetal_" + metal, "sheetmetals/" + metal)
    for metal in ("copper", "electrum"):
        if wire_mold:
            row = recipes[IE + "metalpress/wire_" + metal]
            if row["mold"] != IE + "mold_wire":
                raise ValueError("Wire mold changed: " + metal)
            needs[POWER] += expand(needs, row, "#c:wires/" + metal) * row["energy"]
        else:
            expand_part(needs, recipes, "crafting/wire_" + metal, "wires/" + metal)
    # A tool occupying a grid or blueprint slot is returned with wear.
    needs[CUTTER_USES] += needs.pop(CUTTER, 0)
    for metal in ("iron", "steel", "copper", "electrum"):
        tag = "#c:plates/" + metal
        if hand:
            row = recipes[IE + "crafting/plate_" + metal + "_hammering"]
            tool = row["ingredients"][-1]
            if not isinstance(tool, list) or {"item": HAMMER} not in tool:
                raise ValueError("Engineer hammer unavailable for " + metal)
            selected = dict(row, ingredients=[*row["ingredients"][:-1], {"item": HAMMER}])
            item = IE + "plate_" + metal
            needs[item] += needs.pop(tag, 0)
            expand(needs, selected, item)
        else:
            row = recipes[IE + "metalpress/plate_" + metal]
            if row["mold"] != IE + "mold_plate":
                raise ValueError("Plate mold changed: " + metal)
            needs[POWER] += expand(needs, row, tag) * row["energy"]
    needs[HAMMER_USES] += needs.pop(HAMMER, 0)


def first_metals(recipes, first):
    """Split before the first powered stroke. Carry actual relay lots into assembly."""
    early = press_parts(recipes)
    expand(early, recipes[CTC + "crafting/relay"], RELAY)
    late = first.copy()
    late.subtract(early)
    early.update({BUCKET: 1, "minecraft:piston": 1, IE + "steel_scaffolding_standard": 2,
                  IE + "conveyor_basic": 2, IE + "mold_plate": 1, IE + "windmill": 1,
                  IE + "connector_lv": 3, IE + "connector_lv_relay": 1, IE + "wirecoil_copper": 3})
    for name in (BUCKET, "minecraft:piston"):
        expand(early, recipes[name], name)
    for category in ("components", "molds"):
        blueprint = recipes[IE + "crafting/blueprint_" + category]
        if blueprint["result"]["components"][IE + "blueprint"] != category:
            raise ValueError("Wrong blueprint: " + category)
        early[IE + "blueprint"] += 1
        expand(early, blueprint, IE + "blueprint")
    # The first workbench needs a manually built iron component. All later
    # components can be made on it. The plate mold does not need a pressed part.
    bench = Counter({IE + "workbench": 1})
    expand_part(bench, recipes, "crafting/workbench")
    expand_part(bench, recipes, "crafting/component_iron")
    early.update(bench)
    for name in ("craftingtable", "treated_fence", "windmill", "windmill_blade", "connector_lv",
                 "connector_lv_relay", "coil_lv", "wirecoil_copper", "conveyor_basic",
                 "steel_scaffolding_standard"):
        expand_part(early, recipes, "crafting/" + name)
    expand_part(early, recipes, "crafting/stick_steel", "rods/steel")
    expand_part(early, recipes, "blueprint/mold_plate")
    altar_cost(early, recipes, setup=True)
    for item in altar_stock(early):
        late[item] += early.pop(item)
    altar_cost(late, recipes)
    metal_cost(early, recipes, hand=True)
    metal_cost(late, recipes)
    for tool in (HAMMER, CUTTER):
        early[tool] += 1
        expand(early, recipes[IE + "crafting/" + tool.split(":")[1]], tool)
    # Cut six slabs in one batch. Carry one into the electronics order, and
    # use treated wood stock before preparing another bucket of creosote.
    for order in (early, late):
        order[IE + "slab_treated_wood_horizontal"] += order.pop("#" + IE + "treated_wood_slab", 0)
        expand_part(order, recipes, "crafting/treated_wood_horizontal_to_slab")
        order[IE + "stick_treated"] += order.pop("#c:rods/treated_wood", 0)
        expand(order, recipes[CTC + "chopping/treated_sticks"], IE + "stick_treated")
        order[IE + "treated_wood_horizontal"] += order.pop("#" + IE + "treated_wood", 0)
        expand_part(order, recipes, "crafting/treated_wood_horizontal")
        if order is early:
            for item in ("slab_treated_wood_horizontal", "treated_wood_horizontal"):
                late[IE + item] += early.pop(IE + item)
    return early, late


def wire_tooling(recipes):
    needs = Counter({IE + "mold_wire": 1})
    expand_part(needs, recipes, "blueprint/mold_wire")
    metal_cost(needs, recipes)
    return needs


def check_metals(recipes, first):
    """Regression checks for the selected cold start and the two operating modes."""
    def expect(condition, message):
        if not condition:
            raise ValueError(message)

    # Explicit crafting outputs only. Keep machine conversions and milk-bucket
    # returns out of the set of competing workbench recipes.
    plates = {recipes[key]["result"]["id"] for key in HAND}
    plates.update("adv_rocketry:" + m + "_plate" for m in HAND.values())
    for key, recipe in recipes.items():
        if not recipe.get("type", "").startswith("minecraft:crafting_"):
            continue
        if recipe.get("neoforge:conditions") == FALSE:
            continue
        outputs = ends(recipe)[1]
        expect(not (outputs & plates) or key in HAND, "Review competing plate recipe: " + key)
        expect(BUCKET not in outputs or key == BUCKET, "Review competing bucket recipe: " + key)

    # Do not infer hammer availability from #c:hammer, which also contains stone.
    choices = {}
    for key, metal in HAND.items():
        row = recipes[key]
        tool = row["ingredients"][-1]
        tools = {entry["item"] for entry in (tool if isinstance(tool, list) else [tool])}
        ingot = {"tag": "c:ingots/" + metal}
        seen = choices.setdefault(metal, set())
        expect(row.get("neoforge:conditions") != FALSE and row["type"] == "minecraft:crafting_shapeless"
               and row["ingredients"][:-1] == [ingot] * 2
               and row["result"].get("count", 1) == 1 and row["result"]["id"].endswith(":plate_" + metal)
               and tools and tools <= {HAMMER, BRONZE, STAINLESS} and not seen.intersection(tools),
               "Hand plate cost or tool overlap: " + key)
        seen.update(tools)
        prefix = key.split(":")[0] + ":" if metal in ("chrome", "nichrome", "magnox", "stainless_steel") else IE
        press = recipes[prefix + "metalpress/plate_" + metal]
        expect(press.get("neoforge:conditions") != FALSE and press["type"] == IE + "metal_press"
               and press["input"] == ingot
               and press["mold"] == IE + "mold_plate" and press["result"] == {"tag": "c:plates/" + metal}
               and press["energy"] == 2400, "Press conversion changed: " + metal)
    expect(len(HAND) == 17 and len(choices) == 16 and choices["copper"] == {HAMMER, BRONZE, STAINLESS},
           "Hand forming coverage changed")
    for part in ("rod", "wire"):
        prefix = IG + "foundry/" + part + "_"
        cast = {key: row for key, row in recipes.items() if key.startswith(prefix)}
        expect(len(cast) == 30, "Review foundry coverage: " + part)
        for key, row in cast.items():
            reference = recipes[IG + "foundry/ingot_" + key.removeprefix(prefix)]
            expect(row["input"] == reference["input"] and row["input"]["amount"] == 144
                   and reference["result"].get("count", 1) == 1 and row["result"]["count"] == 2,
                   "Foundry output exceeds one ingot or input changed: " + key)
    for ore in ("hematite", "magnetite"):
        wash = recipes[IG + "crafting/wash_dirty_crushed_" + ore]
        bloom = recipes[IG + "roasting/bloomery_crushed_ore_" + ore + "_to_ironingot"]
        expect(wash["ingredients"] == [{"item": IG + "dirty_crushed_ore_" + ore}] * 2
               and wash["result"] == {"count": 1, "id": IG + "crushed_ore_" + ore}
               and bloom["input"] == {"basePredicate": {"tag": "c:crushed_ore/" + ore}, "count": 4}
               and bloom["result"] == {"id": "minecraft:iron_ingot"}, "Check pre-bucket iron: " + ore)
    tools = Counter({HAMMER: 1, CUTTER: 1})
    for name in ("hammer", "wirecutter"):
        expand_part(tools, recipes, "crafting/" + name)
    expect(tools == Counter({"#c:ingots/iron": 3, "#c:strings": 1, "#c:rods/wooden": 4}),
           "Hammer or wirecutter requires extra tools")
    expect(recipes[BUCKET].get("neoforge:conditions") != FALSE and recipes[BUCKET]["result"].get("count", 1) == 1,
           "Check bucket availability and yield")
    for hand, cost in ((True, 6), (False, 3)):
        bucket = Counter({BUCKET: 1})
        expand(bucket, recipes[BUCKET], BUCKET)
        expect(bucket == Counter({"#c:plates/iron": 3}), "Bucket needs three iron plates")
        metal_cost(bucket, recipes, hand=hand)
        expect(bucket == Counter({"#c:ingots/iron": cost, HAMMER_USES: 3 if hand else 0,
                                  POWER: 0 if hand else 7200}), "Bucket metal cost")
    early, late = first_metals(recipes, first)
    inputs = {"#c:ingots/" + m for m in ("iron", "copper", "steel", "lead", "electrum", "gold")}
    inputs.update({"#c:dusts/redstone", "minecraft:redstone", "#minecraft:planks", "minecraft:crafting_table",
                   "#minecraft:stone_crafting_materials", "#c:dyes/blue", "#c:paper", "#c:rods/wooden",
                   "#c:strings", "#c:leathers", "#" + IE + "connector_insulator", "Creosote (mB)",
                   "#malum:runewood_logs", "#minecraft:small_flowers", "minecraft:wheat",
                   M + "raw_soulstone", IG + "refractory_brick", "#c:gems/quartz", HAMMER_USES, CUTTER_USES})
    unknown = {k for k, v in early.items() if v > 0} - inputs
    expect(not unknown, f"Review extra pre-press dependencies: {sorted(unknown)}")

    def bill(order):
        return tuple(order["#c:ingots/" + m] for m in ("iron", "steel", "copper", "electrum")) + (
            order[HAMMER_USES], order[CUTTER_USES], order[POWER])

    expect(bill(early) == (51, 27, 53, 1, 52, 22, 0) and bill(late) == (12, 2, 5, 2, 0, 4, 47200)
           and early[RELAY] == -3 and late[RELAY] == 2 and early["Creosote (mB)"] == 7000,
           "Review cold start, power distribution, bench or plate budget")
    expect(early["#c:strings"] == early["#c:rods/wooden"] == 4 and early[IE + "stick_treated"] == 0
           and early[IE + "wirecoil_copper"] == -1, "Review hand winding and treated sticks")
    expect(early["#malum:runewood_logs"] == 4 and early[M + "runewood_planks"] == -3
           and early[M + "runewood_planks_slab"] == -1 and early["#c:ingots/gold"] == 3
           and early["#c:gems/quartz"] == 5 and early[IG + "refractory_brick"] == 2
           and early[M + "raw_soulstone"] == 2 and late[M + "raw_soulstone"] == 3
           and late["#c:slag"] == 3 and late[LASER] == 40 and late["#c:gems/quartz"] == 1
           and all((early + late)[item] == 1 for item in ("minecraft:wheat", "#minecraft:small_flowers",
                   "minecraft:coal", "minecraft:flint", "minecraft:clay_ball", "minecraft:gravel")),
           "Review the altar, spirit ingredients and reconstructor")
    expect(altar_stock(late) == {GOLD: -7, STEEL_NUGGET: -8, STONE: -1, FRAGMENT: -4, M + "earthen_spirit": -1},
           "Review leftover ritual batches")
    # Same infusion, different first-use order. Plate the iron casing before
    # power using one ingot and four nuggets, then reserve one nugget for sealing.
    manual = Counter({PLATING: 2, STEEL_NUGGET: 1})
    expand(manual, recipes[PLATING], PLATING)
    expand(manual, recipes[STEEL_NUGGET], STEEL_NUGGET)
    expect(manual == Counter({SOUL: 2, STEEL_NUGGET: -4, "#c:plates/iron": 2}),
           "Review hand plating before power")
    for seals, gold, iron, slag in ((7, 0, 0, 0), (8, 1, 0, 0), (9, 1, 2, 1)):
        repeat = Counter(altar_stock(late))
        repeat[SEALED] = seals
        expand(repeat, recipes[CTC + "blueprint/sealed_circuit"], SEALED)
        altar_cost(repeat, recipes)
        expect((repeat["#c:ingots/gold"], repeat["#c:ingots/iron"], repeat["#c:slag"]) == (gold, iron, slag),
               "Review infusion batch boundary at " + str(seals) + " sealed circuits")
    config = tomllib.loads((ROOT / "config/immersiveengineering-server.toml").read_text("utf8"))
    expect(config["tools"]["hammer_durability"] > early[HAMMER_USES]
           and config["tools"]["cutter_durability"] > early[CUTTER_USES] + late[CUTTER_USES],
           "Include replacement tools in startup costs")
    expect(bill(wire_tooling(recipes)) == (0, 3, 1, 0, 0, 2, 9600), "Wire mold commissioning cost")
    for use_mold, expected in ((False, (2, 32, 46, 12, 0, 10, 208000)),
                               (True, (2, 32, 43, 10, 0, 0, 196000))):
        _, order = list(compare(recipes, 24, 0, -first[RELAY], -first[CONTACT], stock=altar_stock(late)))[2]
        altar_cost(order, recipes)
        metal_cost(order, recipes, wire_mold=use_mold)
        expect(bill(order) == expected and order[WAX] == 2 and order[GOLD] == -3
               and order[STEEL_NUGGET] == -4 and order[LASER] == 160,
               "24-block wire, ritual or sheet budget changed")


def oil_order(recipes, wax):
    """Empty wax and lubricant stores, IP oil column plus lubricant cracking."""
    tower = recipes[IP + "distillationtower/oil"]
    cracker = recipes[IP + "hydrotreater/lubricant_cracking"]
    result = cracker["secondary_result"]
    if (result["output"]["id"] != WAX or result.get("chance", 1) != 1
            or cracker["input"]["tag"] != "c:lubricant" or cracker["secondary_input"]["tag"] != "minecraft:water"
            or tower["input"]["tag"] != "c:crude_oil"):
        raise ValueError("Review lubricant cracking and oil distillation")
    output = result["output"]["count"]
    lubricant, = [r["amount"] for r in tower["results"] if r["id"] == IP + "lubricant"]
    lots = (wax + output - 1) // output
    runs = (lots * cracker["input"]["amount"] + lubricant - 1) // lubricant
    return {"Oil: crude (mB)": runs * tower["input"]["amount"],
            "Oil: water (mB)": lots * cracker["secondary_input"]["amount"],
            "Oil: base energy (FE)": runs * tower["energy"] + lots * cracker["energy"],
            "Oil: wax left": wax - lots * output}


def check(recipes, first):
    opening(recipes)
    check_routes(recipes)

    def require(value, context):
        if not value:
            raise ValueError(context)

    # One unpowered clay batch covers both a furnace and the next two bricks.
    furnace, clay, brick = "minecraft:furnace", IG + "raw_fire_clay", IG + "refractory_brick"
    stone, grip = "#minecraft:stone_crafting_materials", IE + "wooden_grip"
    order = Counter({furnace: 1, brick: 2})
    expand(order, recipes[furnace], furnace)
    expand(order, recipes[IG + "crafting/cook_refractory_brick"], brick)
    expand(order, recipes[IG + "crafting/craft_raw_fire_clay"], clay)
    require(order == Counter({stone: 6, "minecraft:clay_ball": 2, "#minecraft:sand": 2, "minecraft:flint": 1}),
            "Review first furnace and brick supply")
    for item, cost in ((furnace, {stone: 24, clay: 4}),
                       (grip, {"#c:rods/treated_wood": 12, "#c:leathers": 3, "#c:nuggets/copper": 4})):
        row = recipes[CTC + "workshop/blueprint/" + item.split(":")[1]]
        order = Counter({item: 4})
        require(row["category"] == "components" and expand(order, row, item) == 1 and order == Counter(cost),
                "Review workshop batch " + item)
    order = Counter()
    for part in ("pickaxe", "axe", "shovel", "hoe", "sword"):
        item = "minecraft:diamond_" + part
        order[item] += 1
        expand(order, recipes[item], item)
    expand(order, recipes[IE + "crafting/wooden_grip"], grip)
    require(order == Counter({"minecraft:diamond": 11, "#c:rods/iron": 4, "#c:rods/treated_wood": 20,
                              "#c:leathers": 5, "#c:nuggets/copper": 5}), "Review hand-built diamond tools")

    # Selected path assumes hand-made plates, wire, kiln, coke, quartz and a working bench.
    # Missing prerequisites in this allowlist must not disappear behind a traded component.
    stock = {WIRE, "#c:plates/iron", "#c:dusts/redstone", "#c:sheetmetals/iron",
             "#c:sheetmetals/steel", "#c:ingots/iron", "#c:ingots/electrum", PLATE,
             IE + "component_steel", IE + "component_iron", IE + "coil_lv",
             "#immersiveengineering:treated_wood", "#immersiveengineering:treated_wood_slab",
             "#c:gems/quartz", "#c:wires/electrum", IG + "refractory_brick", "#c:slag"}
    stock.update({"#malum:runewood_logs", M + "raw_soulstone", "minecraft:wheat", "#minecraft:small_flowers",
                  "minecraft:coal", "minecraft:flint", "minecraft:clay_ball", "minecraft:gravel",
                  "minecraft:redstone", "#c:ingots/gold", "minecraft:iron_ingot", "minecraft:gold_ingot"})
    power = {IE + "dynamo", IE + "windmill", IE + "connector_lv"}
    press = power | {IE + "heavy_engineering", IE + "rs_engineering", IE + "mold_plate"}
    stock.update(power - {IE + "dynamo"})
    stock.add(IE + "mold_plate")
    path = [CTC + "chopping/runewood", CTC + "chopping/runewood_planks_slab", STAND,
            M + "soulstone_from_raw_smelting", M + "arcane_charcoal_from_runewood", FRAGMENT, ALTAR,
            *(RITUAL + "crafting/" + aspect for aspect in ASPECTS),
            INFUSION + "hallowed_gold_ingot", GOLD, INFUSION + "soul_stained_steel_ingot", STEEL_NUGGET,
            CTC + "crafting/relay", IE + "crafting/dynamo", IE + "crafting/heavy_engineering",
            IE + "crafting/rs_engineering", IE + "smelting/slag_glass", IE + "alloysmelter/insulating_glass",
            RITUAL + "metalpress/plating", AA + "iron_casing", AA + "atomic_reconstructor",
            AA + "laser/crystalize_restonia_crystal",
            IE + "blueprint/component_electronic", CTC + "blueprint/sealed_circuit",
            CTC + "metalpress/electrum_contacts", CTC + "blueprint/industrial_control_unit",
            CTC + "blueprint/relay_batch", CTC + "blueprint/insulated_control_units"]

    def reachable(inputs, blocked=None):
        have = set(inputs)
        for key in path:
            recipe = recipes[key]
            output = recipe["result"]["id"]
            if output == blocked:
                continue
            cost = Counter({output: 1})
            expand(cost, recipe, output)
            required = {i for i in cost if cost[i] > 0}
            if ORE in required and have.intersection(COPPER):
                required.remove(ORE)
            if recipe["type"] == AA + "laser":
                required.update(power | {AA + "atomic_reconstructor"})
            if recipe["type"] == IE + "metal_press":
                required.update(press | {recipe["mold"]})
            if recipe["type"] == M + "spirit_infusion":
                required.update({ALTAR, STAND})
            if required <= have:
                have.add(output)
                if output == M + "runewood_planks":
                    have.add("#malum:runewood_planks")
                elif output == M + "runewood_planks_slab":
                    have.add("#malum:runewood_slabs")
        return have

    for ore in COPPER:
        require(UNIT in reachable(stock | {ore}), "Cannot bootstrap with " + ore)
    trade = stock | {IE + "component_electronic", AA + "atomic_reconstructor", WAX}
    require(UNIT not in reachable(trade | {IG + "crushed_ore_chalcopyrite"}), "Wrong ore accepted")
    for missing in (GLASS, CRYSTAL, CONTACT, SEALED):
        require(UNIT not in reachable(trade | {COPPER[0]}, missing), "Bypass: " + missing)
    for missing in (ALTAR, STAND, STONE, FRAGMENT, GOLD, SOUL, PLATING, *SPIRITS):
        require(UNIT not in reachable(stock | {COPPER[0]}, missing), "Altar bypass: " + missing)
    for missing in (GOLD, STEEL_NUGGET):
        require(SEALED not in reachable(trade | {GLASS, CRYSTAL}, missing), "Found machine bypass: " + missing)
    require(press <= reachable(stock, SOUL), "First dynamo depends on soul-stained steel")
    require(press <= reachable(stock, CRYSTAL), "Press requires crystals")
    require(UNIT not in reachable(stock | {COPPER[0]}, AA + "atomic_reconstructor"),
            "Laser crystal without reconstructor")
    require((first[RELAY], first[CONTACT], first[GLASS], first[ORE], first["#c:slag"], first[WAX])
            == (-1, -1, 0, 1, 2, 0), "Review first-order balance")
    # The ordinary press uses two scaffold blocks. Use the first plate mold, no wire mold.
    budget = first.copy()
    budget[IE + "steel_scaffolding_standard"] = 2
    budget[IE + "mold_plate"] = 1
    for recipe in ("blueprint/component_steel", "blueprint/mold_plate",
                   "crafting/sheetmetal_steel", "crafting/steel_scaffolding_standard", "crafting/stick_steel"):
        row = recipes[IE + recipe]
        item = row["result"]["id"]
        tag = {"sheetmetal_steel": "#c:sheetmetals/steel", "stick_steel": "#c:rods/steel"}.get(item.split(":")[1])
        if tag:
            budget[item] += budget.pop(tag)
        expand(budget, row, item)
    require(first[IE + "component_steel"] == 3 and budget["#c:plates/steel"] == 13
            and budget["#c:ingots/steel"] == 5, "Review the plate and structural steel quantities")
    check_metals(recipes, first)
    single = recipes[IE + "blastfurnace/steel"]
    batch = recipes[IE + "blastfurnace/steel_block"]
    charge = recipes[CTC + "crafting/steel_charge"]
    require(charge["result"]["count"] == 4 and len(charge["ingredients"]) == 6
            and charge["ingredients"].count({"tag": "c:ingots/iron"}) == 4
            and {"item": "minecraft:charcoal"} in charge["ingredients"]
            and [{"item": IG + "crushed_ore_" + ore} for ore in ("hematite", "magnetite")]
            in charge["ingredients"], "Steel mix changed")
    require(recipes[CTC + "crafting/compact_steel_charge"]["ingredients"] ==
            [{"item": CTC + "steel_charge"}] * 9 and
            recipes[CTC + "crafting/unpack_steel_charge"]["result"]["count"] == 9 and
            single["time"] * 9 - batch["time"] == 1440 and single["slag"] == {"tag": "c:slag"}
            and batch["slag"] == {"basePredicate": single["slag"], "count": 9}, "Steel lots changed")
    for carry in (0, 1, 2):
        def saving(blocks):
            rows = list(compare(recipes, blocks, 0, carry, 0))
            return rows[2][1][WIRE] - rows[3][1][WIRE]
        expected = 40 if carry == 2 else 28
        require(next((n for n in range(4, 52, 4) if saving(n) > 0), None) == expected,
                "Wax relay crossover changed")
    require(oil_order(recipes, 2)["Oil: crude (mB)"] == 12000, "Review wax production")
    print("Static checks passed: furnace, diamond tools, workshop batches, hand winding, "
          "two copper feeds, assembly and altar exclusions, hand plates, bucket, "
          "27 + 2 steel, wire and gear molds, casting, stock and wax thresholds.")


def show(rows, heading):
    print(heading)
    for i, (label, _) in enumerate(rows, 1):
        print(i, label)
    print(f"{'Item or tag':48}" + "".join(f"{i:>8}" for i in range(1, len(rows) + 1)))
    for part in sorted(set().union(*(row for _, row in rows))):
        if any(row[part] for _, row in rows):
            print(f"{part:48}" + "".join(f"{row[part]:8}" for _, row in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--blocks", type=int, default=0, help="Technology engineering blocks")
    parser.add_argument("--units", type=int, default=0, help="Extra industrial control units")
    parser.add_argument("--relays-in-stock", type=int, default=0)
    parser.add_argument("--contacts-in-stock", type=int, default=0)
    parser.add_argument("--after-first", action="store_true", help="Reuse relay, contact and altar surplus")
    parser.add_argument("--arc", action="store_true", help="Use direct slag melting on the repeat order")
    parser.add_argument("--oil", action="store_true", help="Also price wax from crude oil, no lubricant stock")
    parser.add_argument("--metals", action="store_true", help="Show startup and expand repeat metal parts to ingots")
    parser.add_argument("--wire-mold", action="store_true", help="Use wire mold on repeats, show tooling separately")
    parser.add_argument("--check", action="store_true", help="Check selected paths and cost regressions")
    args = parser.parse_args()
    if args.wire_mold:
        args.metals = True
    if min(vars(args).values()) < 0 or (args.blocks + args.units == 0 and not (args.check or args.metals)):
        parser.error("Use nonnegative counts and request at least one block or unit")
    if args.after_first and (args.relays_in_stock or args.contacts_in_stock):
        parser.error("Choose --after-first or explicit stock")
    try:
        changed, _ = generated()
        recipes = index_jars()[0] | changed
        first = first_order(recipes)
        if args.check:
            check(recipes, first)
        if args.metals or args.after_first:
            early, late = first_metals(recipes, first)
        if args.metals:
            stages = [("Before press startup", early), ("Reconstructor and first unit", late)]
            if args.wire_mold:
                stages.append(("Optional wire mold setup, once", wire_tooling(recipes)))
            show(stages, "Selected startup costs. Negative = surplus. Use the first relay batch across stages.")
        if not (args.units or args.blocks):
            return 0
        relays, contacts = args.relays_in_stock, args.contacts_in_stock
        stock = None
        if args.after_first:
            relays, contacts = -first[RELAY], -first[CONTACT]
            stock = altar_stock(late)
            print(f"First unit kept. Carried forward: {relays} relay(s), {contacts} contact(s).")
            print("Altar stock:", ", ".join(f"{-count} {item}" for item, count in stock.items()))
        rows = list(compare(recipes, args.blocks, args.units, relays, contacts, args.arc, stock))
        if args.metals:
            for _, needs in rows:
                altar_cost(needs, recipes)
                metal_cost(needs, recipes, wire_mold=args.wire_mold)
        if args.oil:
            for _, needs in rows:
                needs.update(oil_order(recipes, needs[WAX]))
    except (KeyError, ValueError, OSError) as exc:
        print(f"Cannot compare routes: {exc}", file=sys.stderr)
        return 1
    show(rows, "Static repeat costs. Negative = left in stock. No machine costs or runtime conditions.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
