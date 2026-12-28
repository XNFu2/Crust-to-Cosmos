"""Offline campaign regression checks. Run python -B tools/campaign_check.py.
Reads generated recipes and local assets. No game, world or network access.
"""
from collections import Counter
import json
import struct
import subprocess

from ground_check import FALSE, ROOT, generated, require
from route_scan import ends
from trace_order import trace, distinct

CTC = "crust_to_cosmos:"
AR = "adv_rocketry:"
KJS = ROOT / "kubejs"
MO = "matteroverdrive:"
AD = "advanced_ae:"
PLATE = AD + "quantum_alloy_plate"
CORE = CTC + "expedition_core"
COIL = CTC + "field_coil"
FLUX = CTC + "flux_concentrate"
BILLET = CTC + "plasma_billet"
CARTRIDGE = CTC + "orbital_cartridge"
SAMPLE = CTC + "orbital_sample"
BEAM = CTC + "beam_crystal"
PROBES = (CTC + "ferrous_probe", CTC + "spectral_probe")
ROTOR = CTC + "foundry_rotor"
INSERT = CTC + "phase_insert"


def read(path):
    return json.loads(path.read_text("utf8"), object_pairs_hook=distinct)


def materials(row):
    """Count ingredient positions, preserving tags as leaves."""
    parts = Counter()

    def add(value, n=1):
        # EC accepts a normal or automated table. Count one position, not both alternatives.
        if isinstance(value, list):
            require(value and all("item" in choice for choice in value), "Invalid alternatives")
            value = value[0]
        part = value.get("basePredicate", value)
        name = part.get("item") or "#" + part["tag"]
        parts[name] += n * value.get("count", 1)

    if "pattern" in row:
        pattern, symbols = row["pattern"], row["key"]
        limit = 9 if row["type"] == "extendedcrafting:shaped_table" else 3
        require(1 <= len(pattern) <= limit and len(set(map(len, pattern))) == 1
                and 1 <= len(pattern[0]) <= limit, "Bad pattern: " + str(pattern))
        counts = Counter("".join(pattern).replace(" ", ""))
        require(set(counts) == set(symbols), "Check pattern: " + str(pattern))
        for key, count in counts.items():
            add(symbols[key], count)
    elif row["type"] == "draconicevolution:fusion_crafting":
        add(row["catalyst"])
        for slot in row["ingredients"]:
            require(slot["consume"], "Unexpected nonconsuming slot")
            add(slot["ingredient"])
    elif "inputs" in row:
        for slot in row["inputs"]:
            add(slot)
    elif "input_items" in row:
        for slot in row["input_items"]:
            add(slot["ingredient"], slot.get("amount", 1))
    elif "ingredients" in row:
        for slot in row["ingredients"]:
            add(slot)
    else:
        add(row["input"])
    return parts


def check_assets():
    # Execute the actual registration loop with a recording builder, not a string count.
    mock = """
    let rows = {}, id;
    global.Text = {translate(k){ return k }};
    global.StartupEvents = {registry(type, f){
        if (type !== 'item') throw Error(type);
        f({create(name){
            if (rows[name]) throw Error(name);
            id = name;
            rows[name] = {};
            return this
        }, translationKey(k){rows[id].name = k;return this},
        texture(k){rows[id].texture = k;return this},
        tooltip(k){rows[id].tooltip = k;return this}});
    }};
    """
    script = KJS / "startup_scripts/main.js"
    call = mock + "require(process.argv[1]); process.stdout.write(JSON.stringify(rows));"
    rows = json.loads(subprocess.check_output(["node", "-e", call, str(script)]))
    root = KJS / "assets/crust_to_cosmos"
    languages = [read(root / "lang" / f"{locale}.json") for locale in ("zh_cn", "en_us")]
    require(languages[0].keys() == languages[1].keys(), "Language files differ")
    for id_, row in rows.items():
        name = id_.removeprefix(CTC)
        require(row["texture"] == CTC + "item/" + name, "Texture location " + name)
        png = (root / "textures/item" / (name + ".png")).read_bytes()
        require(png[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", png[16:24]) == (16, 16),
                "Invalid pixel art: " + name)
        for lang in languages:
            require(lang[row["name"]] and lang[row["tooltip"]], "Missing translation " + name)
    print("Registered items with textures, names and tooltips:", len(rows))
    return rows, languages


def launch(recipes):
    # Fixed 5x5 pad, one tower lot, two motors and six flight tanks plus three for life support.
    demand = Counter()
    for name in ("precisionassemblingmachine rollingmachine electrolyser chemicalreactor launchpad "
                 "structuretower rocketbuilder engine guidancecomputer genericseat blockfueltank "
                 "suitworkstation oxygencharger spacehelmet spacechestplate spaceleggings spaceboots").split():
        row = recipes[AR + "legacy/" + name]
        n = {"launchpad": 25, "structuretower": 8, "engine": 2, "blockfueltank": 9}.get(name, 1)
        size = (row.get("result") or row["outputs"][0])["count"]
        for part, qty in materials(row).items():
            demand[part] += qty * ((n + size - 1) // size)
    demand.update(materials(recipes[CTC + "launch/silicon_board"]))
    fuel = recipes[AR + "processing/rocketfuel"]
    water = recipes[AR + "processing/hydrogenoxygen"]
    require(fuel["fluid_outputs"][0]["amount"] == 1000, "Fuel batch changed")
    for part, qty in materials(fuel).items():
        demand[part] += 8 * qty
    names = [CTC + p for p in ("orbital_frame", "avionics_board", "pressure_seal")]
    counts = [demand[item] for item in names]
    parts = ("servo_actuator", "reinforced_hose", "inertial_unit")
    pieces = [demand[CTC + part] for part in parts]
    require(pieces == [2, 4, 1] and demand["ae2:logic_processor"] == 1, f"Flight assemblies: {pieces}")
    hand = [recipes[CTC + "launch/" + part] for part in parts]
    collision = recipes[CTC + "beam/crystal"]
    require(collision["type"] == "oritech:particle_collision" and collision["time"] == 250
            and materials(collision) == {"oritech:enderic_compound": 1, "actuallyadditions:empowered_restonia_crystal": 1}
            and collision["results"] == [{"id": BEAM, "count": 1}]
            and materials(hand[2])[BEAM] == materials(recipes[CTC + "launch/guidance_run"])[BEAM] == 1,
            "Check beam crystal and guidance costs")
    require([r["result"]["count"] for r in hand] == pieces, "Direct flight parts must each use one batch")
    for row, item, cost in zip(hand, ("powah:steel_energized", "pneumaticcraft:pressure_tube",
                                      "rftoolsutility:sequencer"), (2, 2, 1)):
        require(materials(row)[item] == cost, f"Review first supply of {item}")
    for run, name, count in zip(("servo", "hose", "guidance"), parts, (4, 12, 2)):
        row = recipes[CTC + "launch/" + run + "_run"]
        require(row["outputs"][0]["id"] == CTC + name and row["outputs"][0]["count"] == count,
                "Unexpected second order for " + name)
        require(bool(materials(row)[CTC + "lunar_concentrate"]) == (name == "inertial_unit"),
                "Check lunar equipment gate " + name)
    print("Servo / hose / guidance:", pieces)
    energy = sum(row["energy"] * row["ticks"] * n for row, n in [(water, 16), (fuel, 8)])
    require(counts == [59, 19, 30] and energy == 16318464, f"Update launch guide: {counts}, {energy}")

    # Keep the four hoses fitted to tanks and charger separate from seal production.
    seal, hose = names[2], CTC + "reinforced_hose"
    bottle = recipes[CTC + "bottling/pressure_seal"]
    reactor = recipes[CTC + "launch/hydrogen_seals"]
    starter = sum(materials(recipes[AR + "legacy/" + machine])[seal]
                  for machine in ("electrolyser", "chemicalreactor"))
    require(bottle["results"] == [{"id": seal, "count": starter}] and starter == 4
            and bottle["fluid"] == {"tag": "c:phenolic_resin", "amount": 250}
            and materials(bottle)[hose] <= hand[1]["result"]["count"], "Check first four seals")
    require(reactor["type"] == AR + "processing" and reactor["machine"] == "chemical_reactor"
            and reactor["outputs"] == [{"id": seal, "count": 10}]
            and len(reactor["fluid_inputs"]) == 2 and len(reactor["inputs"]) <= 4,
            "Review chemical reactor seal ports")
    fluids = Counter({f["id"]: 16 * f["amount"] for f in water["fluid_outputs"]})
    fluids.subtract({f["fluid"]: 8 * f["amount"] for f in fuel["fluid_inputs"]})
    require(fluids == {AR + "oxygen": 4000, AR + "hydrogen": 4000}, "Check first oxygen and spare hydrogen")
    liquid = {f["fluid"]: f["amount"] for f in reactor["fluid_inputs"]}
    resin = "immersiveengineering:phenolic_resin"
    require(liquid == {AR + "hydrogen": 2000, resin: 500}, "Check seal fluids")
    runs = fluids[AR + "hydrogen"] // liquid[AR + "hydrogen"]
    require(runs * reactor["energy"] * reactor["ticks"] == 163840, "Check seal energy")
    for batches, expected in ((0, (8, 16, 20, 2000)), (runs, (7, 14, 16, 1750))):
        remaining = demand[seal] - batches * reactor["outputs"][0]["count"]
        bottles = (remaining + starter - 1) // starter
        order = Counter({hose: demand[hose]})
        for recipe, n in ((bottle, bottles), (reactor, batches)):
            order.update({key: qty * n for key, qty in materials(recipe).items()})
        order[resin] = bottles * bottle["fluid"]["amount"] + batches * liquid[resin]
        require(bottles * starter - remaining == 2 and order == dict(zip(
            ("justdirethings:ferricore_ingot", "#c:plates/plastic", hose, resin), expected)),
            f"Review seal order for {bottles} bottling / {batches} reactor batches: {order}")
        require(order[hose] == (2 if not batches else 1) * hand[1]["result"]["count"]
                + recipes[CTC + "launch/hose_run"]["outputs"][0]["count"], "Check hose batches")
    print("Seals: 8 bottling or 3 bottling + 2 reactor, total hoses 20 / 16, extra reactor FE 163840")

    def controls(order):
        # All blueprints, full fast batches with small top-ups, then fast if a top-up needs two small runs.
        costs = [0, 0, 0]
        for qty, name in zip(order, ("orbital_frame", "avionics_board")):
            regular = recipes[CTC + "blueprint/" + name]
            fast = recipes[CTC + "precision_assembly/" + name + "s"]
            normal = regular["result"]["count"]
            batch = fast["outputs"][0]["count"]
            controller = CTC + "industrial_control_unit"
            full, tail = divmod(qty, batch)
            for mode, runs in enumerate((0, full, full + (tail > normal))):
                small = (max(0, qty - runs * batch) + normal - 1) // normal
                costs[mode] += runs * materials(fast)[controller] + small * materials(regular)[controller]
        return costs

    costs = controls(counts)
    require(costs == [20, 11, 11], f"Review launch control units {costs}")
    print("First flight (manual fueling):", counts, "control units:", costs[:2], "fuel FE:", energy)
    ring = recipes["oritech:crafting/particlecontroller"]
    extra = 2 * materials(ring)[CTC + "avionics_board"]
    combined = [counts[0], counts[1] + extra, counts[2]]
    costs = controls(combined)
    require(ring["result"] == {"id": "oritech:accelerator_controller", "count": 1}
            and extra == 2 and costs == [21, 12, 11], f"Review accelerator boards and control units {costs}")
    print("Two accelerator controllers add", extra, "boards:", combined,
          "control units (blueprints / small top-ups / three fast board batches):", costs)


def fresh(item):
    return {"type": "neoforge:components", "items": item, "components": {}, "strict": True}


def check_station(recipes, registered):
    chip = recipes[AR + "legacy/spacestationidchip"]
    require(chip["result"] == {"id": AR + "station_id_chip", "count": 1}
            and chip["key"]["C"] == fresh(AR + "item_data_storage")
            and chip["key"]["L"] == fresh(AR + "linker"), "Station card must accept blank parts only")
    monitor = recipes[AR + "legacy/warpmonitor"]
    require(monitor["key"]["o"] == fresh(AR + "item_data_storage")
            and "".join(monitor["pattern"]).count("o") == 2 and monitor["key"]["F"] == {"item": CTC + "inertial_unit"}
            and "".join(monitor["pattern"]).count("F") == 2, "Check controller inputs")
    for key, cost in ((AR + "processing/elevatorchip", 1), ("draconicevolution:dislocator_receptacle", 2)):
        require(AR + "station_id_chip" not in json.dumps(recipes[key])
                and materials(recipes[key])[CTC + "inertial_unit"] == cost, "Station card risk " + key)
    for key, part in (("stationbuilder", "lunar_concentrate"), ("warpcore", "cryogenic_manifold")):
        require(materials(recipes[AR + "legacy/" + key])[CTC + part] == 1, "Check lunar requirement " + key)
    token = CTC + "warp_trace"
    data = KJS / "data/crust_to_cosmos"
    gate = read(data / "advancement/station/return_log.json")
    require(token in registered and gate["rewards"] == {"function": CTC + "station/return_log"},
            "Missing station record or reward")
    require(gate["criteria"] == {"return_with_optics": {
        "trigger": "minecraft:changed_dimension", "conditions": {
            "from": AR + "space", "to": "minecraft:overworld", "player": {
                "type_specific": {"type": "minecraft:player",
                                  "advancements": {AR + "normal/givingitallshesgot": True}},
                "slots": {"container.*": {"items": "minecraft:spyglass"}}}}}},
            "Check dimension, personal warp milestone and spyglass slot")
    reward = commands(data / "function/station/return_log.mcfunction")
    require(reward == ["give @s " + token + " 1", "advancement revoke @s only " + CTC + "station/return_log"],
            "Only the repeatable station return trigger may be reset")
    where = [key for key, row in recipes.items() if token in json.dumps(row)]
    require(where == [CTC + "deep/binary_telescope"] and materials(recipes[where[0]])[token] == 1,
            "Check record source and use: " + str(where))


def check_creative(recipes, groups):
    entries = {key: row for key, row in recipes.items() if groups[key] == "industry/infinity"}
    exchanges, outputs = set(), set()
    power = "enderio:creative_power"
    energy = {"power": 800000000, "fluid": 480000000, "chemical": 960000000, "pressure": 320000000}
    orders = {
        "power": ("enderio:vibrant_capacitor_bank immersiveengineering:capacitor_hv powah:energy_cell_nitro "
                  "mekanism:ultimate_induction_provider", "draconicevolution:draconic_energy_core"),
        "fluid": ("mekanism:ultimate_fluid_tank ae2:fluid_storage_cell_256k",
                  "draconicevolution:fluid_gate crust_to_cosmos:cryogenic_manifold crust_to_cosmos:spectral_prism"),
        "chemical": ("mekanism:ultimate_chemical_tank appmek:chemical_storage_cell_256k mekanism:isotopic_centrifuge",
                     "crust_to_cosmos:isotope_matrix mekanism:pellet_antimatter"),
        "pressure": ("pneumaticcraft:advanced_air_compressor pneumaticcraft:advanced_liquid_compressor "
                     "pneumaticcraft:flux_compressor", "crust_to_cosmos:pressure_seal crust_to_cosmos:meteoric_laminate"),
    }
    for key, row in entries.items():
        result = row["result"]
        require(result["count"] == 1, "Creative device quantity " + key)
        if row["type"] == "draconicevolution:fusion_crafting":
            keep = [v["ingredient"] for v in row["ingredients"] if not v["consume"]]
            require(keep == [{"item": CTC + "stellar_foundry"}] and len(row["ingredients"]) == 8
                    and row["catalyst"] == {"type": "draconicevolution:stack", "items": "mekmm:uu_matter", "count": 2},
                    "Check creative production gate " + key)
            name = key.removeprefix(CTC + "infinity/")
            new, other = orders[name]
            cost = [fresh(item) for item in new.split()]
            cost.extend({"item": item} for item in [INSERT, "draconicevolution:awakened_core", *other.split()])
            used = [v["ingredient"] for v in row["ingredients"] if v["consume"]]
            require(row["techLevel"] == "draconic" and row["totalEnergy"] == energy[name]
                    and len(used) == len(cost) and all(x in used for x in cost),
                    "Review creative components " + key)
            outputs.add(result["id"])
        else:
            source, = row["ingredients"] if "ingredients" in row else [row["ingredient"]]
            cutting = source["items"] == power
            require(source == fresh(source["items"]) and cutting == ("ingredient" in row)
                    and row["type"] == ("minecraft:stonecutting" if cutting else "minecraft:crafting_shapeless"),
                    "Unsafe creative exchange " + key)
            exchanges.add((source["items"], result["id"]))
    tank = "mekanism:creative_fluid_tank"
    expected = {(power, item) for item in ("immersiveengineering:capacitor_creative", "powah:energy_cell_creative",
                "draconicevolution:creative_op_capacitor", "enderio_evolution:eternal_creative_power")}
    expected.add((tank, "oritech:creative_tank_block"))
    require(len(entries) == 14 and exchanges == expected | {(b, a) for a, b in expected}
            and outputs == {power, tank, "mekanism:creative_chemical_tank", "pneumaticcraft:creative_compressor"},
            "Check creative products and reversible exchanges")
    print("Station return gate, four foundry recipes and ten 1:1 exchanges checked")


def check_sources(recipes, registered):
    # Generated recipes only. Awards are checked against the data pack below.
    expected = {
        FLUX: {CTC + "mill/flux_concentrate"}, BILLET: {CTC + "mill/refining/plasma_billet"},
        CORE: {CTC + "cosmos/expedition_core"}, BEAM: {CTC + "beam/crystal"},
        CARTRIDGE: {CTC + "astro/cartridge"}, SAMPLE: set(), CTC + "warp_trace": set(),
        PLATE: {PLATE, CTC + "quantum/refit/ferrous_probe", CTC + "quantum/refit/spectral_probe"},
        ROTOR: {CTC + "deep/foundry_rotor"}, CTC + "stellar_foundry": {CTC + "deep/stellar_foundry"},
        INSERT: {CTC + "deep/phase_insert", CTC + "deep/phase_insert_batch"},
    }
    for name in ("advanced_casing", "electromagnetic_controller", "plasma_controller"):
        expected[CTC + name] = {CTC + "mill/" + name}
    expected[CTC + "advanced_casing"].add(CTC + "mill/casing_run")
    for name in ("core_frame", "flux_port", "field_winding", "torch_insulator", "containment_glass"):
        expected[CTC + name] = {CTC + "mill/" + name}
    actual = {item: set() for item in expected}
    for key, row in recipes.items():
        if row.get("neoforge:conditions") != FALSE:
            for item in ends(row)[1] & expected.keys():
                actual[item].add(key)
    for item, keys in expected.items():
        require(keys == actual[item], f"Review sources of {item}: {actual[item]}")
    # The companion mod owns the machine blocks, KubeJS owns their consumables.
    require({CORE, FLUX, BILLET, BEAM, SAMPLE, CARTRIDGE, *PROBES, ROTOR, INSERT} <= set(registered),
            "Missing campaign items")


def check_mill(recipes):
    """One separator, one tower and the first two billets. Structure counts from MILL_ORDER."""
    mill = CTC + "mill/"
    matrix, integrated = MO + "me_conversion_matrix", MO + "integration_matrix"
    casing = recipes[mill + "advanced_casing"]
    require(casing["result"] == {"id": CTC + "advanced_casing", "count": 4}
            and materials(casing) == {"#c:plates/stainless_steel": 4, "#c:plates/titanium": 2,
                                      MO + "tritanium_plate": 2, matrix: 1}, "Review mill casing")
    # Count by module, not per machine. Leftovers can pass between the two builds.
    plan = {
        "casing_run": (159,155,8), "core_frame": (105,157,8), "containment_glass": (60,96,8),
        "field_winding": (78,0,6), "torch_insulator": (0,106,8), "flux_port": (4,4,4),
    }
    require([1+sum(v[i] for v in plan.values()) for i in (0,1)] == [407,519], "Review structure counts")
    structural = Counter()
    for key,(first,second,size) in plan.items():
        part = "advanced_casing" if key == "casing_run" else key
        order = recipes[mill+key]
        require(order["type"] == CTC + "precision_assembly" and order["blueprint"] == "ctc_orbital"
                and order["outputs"] == [{"id": CTC+part, "count": size}]
                and order["fluid_input"]["amount"] == 500 and order["energy"] == 144000,
                "Review module order " + part)
        runs = (first+second+size-1)//size
        for item,count in materials(order).items():
            structural[item] += runs * count
        structural[order["fluid_input"]["fluid"]] += runs * 500
    shells = 159 + 155
    lots = (shells + 7) // 8
    require(structural[matrix] == lots == 40 and structural["immersiveengineering:phenolic_resin"] == 53500
            and structural["immersiveengineering:redstone_acid"] == 7500, "Review precision feeds")
    common = Counter({integrated: 1, COIL: 2, CTC + "isotope_matrix": 1, CTC + "cryogenic_manifold": 1})
    used = Counter()
    power = 0
    for name, tier, fusion, extra in (
        ("electromagnetic_controller", "draconium", 32000000,
         {MO + "s_magnet": 2, CTC + "parallel_processor": 1, "envirocore:erodium_crystal": 1}),
        ("plasma_controller", "wyvern", 64000000, {FLUX: 2, "envirocore:pladium_crystal": 2}),
    ):
        row = recipes[mill + name]
        require(row["type"] == "draconicevolution:fusion_crafting" and row["techLevel"] == tier
                and row["catalyst"] == {"item": integrated} and len(row["ingredients"]) == 8
                and row["result"] == {"id": CTC + name, "count": 1} and row["totalEnergy"] == fusion
                and materials(row) == common + Counter(extra), "Check mill controller " + name)
        used.update(materials(row))
        power += row["totalEnergy"]
    fast = recipes[CTC + "matter/precision/me_conversion_matrix"]
    regular, integration = recipes[matrix], recipes[integrated]
    need = lots + materials(integration)[matrix] * used[integrated]
    supplied = 5 * fast["outputs"][0]["count"] + regular["result"]["count"]
    mk2 = MO + "isolinear_circuit_tier2"
    chips = 5 * materials(fast)[mk2] + materials(regular)[mk2] + used[integrated] * materials(integration)[mk2] + structural[mk2]
    require(fast["outputs"] == [{"id": matrix, "count": 8}]
            and regular["result"] == {"id": matrix, "count": 2}
            and integration["result"] == {"id": integrated, "count": 1}
            and (need, supplied, chips) == (42, 42, 20), "Review mill matrix orders")

    oxide = "immersivegeology:metal_oxide_"
    stock = Counter()
    energy = water = 0

    def run(key, mode, parts, products, tower=False):
        nonlocal energy, water
        row = recipes[mill + key]
        machine = "plasma_refining_tower" if tower else "electromagnetic_separator"
        fluid = None if tower else {"fluid": "minecraft:water", "amount": 1000}
        require(row["type"] == CTC + machine and row["mode"] == mode and materials(row) == parts
                and row.get("fluid_input") == fluid
                and row["outputs"] == [{"id": item, "count": n} for item, n in products.items()],
                "Review mill batch " + key)
        energy += row["energy"]
        if fluid:
            water += fluid["amount"]
        for item, count in parts.items():
            if item.startswith(oxide) or item == FLUX:
                stock[item] -= count
                require(stock[item] >= 0, "Missing mill stock " + item)
        stock.update(products)

    for ore, metal, side in (("hematite", "iron", "chromium"), ("magnetite", "iron", "nickel"),
                             ("cassiterite", "tin", "tungsten"), ("pyrite", "iron", "molybdenum")):
        feed = "powdered_slag_" if ore == "pyrite" else "powder_"
        run("separation/" + ore + "/secondary", "secondary", {"immersivegeology:" + feed + ore: 8},
            {oxide + metal: 4, oxide + side: 4})
    run("flux_concentrate", "primary", {oxide + metal: 4 for metal in ("chromium", "nickel", "tungsten", "molybdenum")},
        {FLUX: 4})
    stock[FLUX] -= used[FLUX]
    run("refining/plasma_billet", "primary", {FLUX: 2, AR + "titanium_aluminide_ingot": 2,
                                            "#c:ingots/osmium": 2, "#c:ingots/stainless_steel": 2}, {BILLET: 2}, True)
    require(+stock == {oxide + "iron": 12, oxide + "tin": 4, BILLET: 2}
            and (energy, water, power) == (2700800, 5000, 96000000), "Review mill totals")
    print("Mill: casings", lots * 8, "spare", lots * 8 - shells, "ME matrices", supplied, "spare", supplied - need,
          "water mB", water, "FE", energy, "flux 4 -> tower 2 + billets 2")
    return used, power, stock[BILLET]


def first_cores(recipes):
    """Fixed miner and table builds per COSMOS_REWORK, including the two mill controllers."""
    demand, energy, billets = check_mill(recipes)
    order = CTC + "cosmos/"
    core = recipes[order + "expedition_core"]
    require(core["type"] == "extendedcrafting:shaped_table" and len(core["pattern"]) == len(core["pattern"][0]) == 9
            and core["result"] == {"id": CORE, "count": 2}
            and materials(core)[BILLET] == billets and materials(core)[COIL] == 4, "Review 9x9 core costs")
    for key, n in (
        ("envirotech:block/void_miner/ct_litherite", 1), ("draconicevolution:machines/crafting_core", 1),
        ("draconicevolution:machines/basic_crafting_injector", 2),
        (order + "erodium_frames", 11), (order + "kyronite_frames", 5),
        ("envirotech:block/void_miner/ct_erodium", 1), ("envirotech:block/void_miner/ct_kyronite", 1),
        ("extendedcrafting:advanced_table", 1), ("extendedcrafting:elite_table", 1),
        ("extendedcrafting:ultimate_table", 1), ("draconicevolution:machines/wyvern_crafting_injector", 4),
        (order + "expedition_core", 1),
    ):
        row = recipes[key]
        for _ in range(n):
            demand.update(materials(row))
        energy += n * row.get("totalEnergy", 0)
    remaining = {}
    for item, count, size in (("drive_chamber", 3, 3), ("guidance_array", 16, 4), ("field_coil", 31, 4)):
        row = recipes[order + item]
        require(row["result"] == {"id": CTC + item, "count": size} and demand[CTC + item] == count,
                "Review first order " + item)
        batches = (count + size - 1) // size
        for _ in range(batches):
            demand.update(materials(row))
        remaining[CTC + item] = batches * size - count
        energy += batches * row.get("totalEnergy", 0)
    isotope = CTC + "isotope_matrix"
    require(recipes[CTC + "stellar/isotope_matrix"]["results"] == [{"id": isotope, "count": 8}]
            and demand[isotope] == 10 and energy == 352000000, "Review pre-expedition fusion and isotope orders")
    # Direct inputs only. Frame interconnects, power ports, casings and ME matrix components are separate.
    for item, qty in {
        "envirocore:erodium_crystal": 27, "envirocore:kyronite_crystal": 20, "envirocore:pladium_crystal": 12,
        CTC + "parallel_processor": 16, CTC + "cryogenic_manifold": 18, CTC + "osmium_contact": 10,
        "draconicevolution:draconium_core": 11, "draconicevolution:wyvern_core": 4,
        "#c:plates/stainless_steel": 50, "#c:plates/titanium": 11, "mekanism:alloy_atomic": 10,
        "mekanism:alloy_reinforced": 16, "mekanism:hdpe_sheet": 12, "ae2:quartz_glass": 30,
    }.items():
        require(demand[item] == qty, f"Review direct core order {item}: {demand[item]}")
    for item in (CORE, PLATE, SAMPLE, *PROBES, CARTRIDGE, ROTOR, INSERT, CTC + "spectral_prism", CTC + "meteoric_laminate",
                 CTC + "meteoric_blank", CTC + "spectral_geode", CTC + "paired_sample"):
        require(not demand[item], "Premature expedition input " + item)
    print("First two cores: 31/32 coils, 16/16 arrays, 3/3 chambers, 10/16 isotope matrices, fusion:", energy)
    return {CORE: core["result"]["count"], COIL: remaining[COIL], isotope: 16 - demand[isotope]}


def check_quantum(recipes):
    alloy = AD + "quantum_alloy"
    for instrument in (CORE, *PROBES):
        key = PLATE if instrument == CORE else CTC + "quantum/refit/" + instrument.removeprefix(CTC)
        row = recipes[key]
        kept = [v["ingredient"] for v in row["ingredients"] if not v["consume"]]
        require(row["type"] == "draconicevolution:fusion_crafting" and row["techLevel"] == "wyvern"
                and row["totalEnergy"] == 64000000 and row["catalyst"] == {"item": "minecraft:nether_star"}
                and kept == [{"item": instrument}] and len(row["ingredients"]) == 8
                and row["result"] == {"id": PLATE, "count": 2}, "Review retained quantum tool " + instrument)
        parts = materials(dict(row, ingredients=[v for v in row["ingredients"] if v["consume"]]))
        require(parts == {"minecraft:nether_star": 1, "ae2:quantum_link": 1, AD + "quantum_processor": 1,
                          CTC + "parallel_processor": 1, MO + "integration_matrix": 1,
                          "extendedae:concurrent_processor": 1, alloy: 2}, "Review quantum inputs")
    for probe in PROBES:
        row = recipes[CTC + "deep/" + probe.removeprefix(CTC)]
        require(row["result"] == {"id": probe, "count": 1} and materials(row)[CORE] == materials(row)[PLATE] == 1,
                "Review core and plate per probe " + probe)
    fast, fracture = recipes[CTC + "quantum/alloy"], recipes[CTC + "quantum/fracture"]
    shard = AD + "shattered_singularity"
    require(fast["outputs"] == [{"id": alloy, "count": 3}]
            and fast["fluid_input"] == {"fluid": AD + "quantum_infusion_source", "amount": 2000}
            and materials(fast) == {"megacells:sky_bronze_ingot": 8, "ae2:singularity": 8, shard: 8,
                                    MO + "me_conversion_matrix": 1, "extendedae:concurrent_processor": 2,
                                    CTC + "osmium_contact": 2}
            and fracture["output"] == {"#": 8, "#t": "ae2:i", "id": shard}
            and materials(fracture)["ae2:singularity"] == 4, "Review quantum alloy batch")
    # trace() disallows dual-purpose tools. The plate batch borrows a core before both are spent.
    print("Quantum: 2 plates with a retained core, 2 more with either retained probe")
    return recipes[PLATE]["result"]["count"], recipes[PLATE]["totalEnergy"]


def commands(path):
    lines = path.read_text("utf8").splitlines()
    return [s.strip() for s in lines if s.strip() and not s.lstrip().startswith("#")]


def check_sampling(recipes):
    data = KJS / "data/crust_to_cosmos"
    folder = data / "advancement/astro"
    gate = read(folder / "expose.json")
    laser = {"trigger": "minecraft:default_block_use", "conditions": {
        "location": [{"condition": "minecraft:location_check", "predicate": {
            "dimension": AR + "space", "block": {
                "blocks": AR + "orbital_laser", "nbt": "{laser_running:1b,laser_jammed:0b}"}}}]}}
    require(read(folder / "laser.json")["criteria"] == {"laser": laser}, "Check active orbital laser")
    laser["conditions"]["player"] = {"equipment": {"mainhand": {"items": CARTRIDGE}}}
    require(gate["criteria"] == {"expose": laser} and gate["rewards"] == {"function": CTC + "astro/expose"},
            "Check orbital exposure trigger")
    require(read(folder / "home.json")["criteria"] == {"home": {
        "trigger": "minecraft:changed_dimension", "conditions": {
            "from": AR + "space", "to": "minecraft:overworld",
            "player": {"slots": {"container.*": {"items": SAMPLE}}}}}}, "Check sample return")
    functions = data / "function/astro"
    require(commands(functions / "spend.mcfunction") == ["return run clear @s " + CARTRIDGE + " 1"]
            and commands(functions / "expose.mcfunction") == [
                "advancement revoke @s only " + CTC + "astro/expose",
                f"execute if items entity @s weapon.mainhand {CARTRIDGE} if function {CTC}astro/spend run give @s {SAMPLE} 4"],
            "Sample grant must spend one cartridge")
    row = recipes[CTC + "astro/cartridge"]
    require(row["type"] == AR + "processing" and row["machine"] == "precision_assembler"
            and row["outputs"] == [{"id": CARTRIDGE, "count": 1}] and row["energy"] * row["ticks"] == 307200
            and materials(row) == {CTC + "meteoric_laminate": 1, CTC + "spectral_prism": 1,
                                   CTC + "lunar_concentrate": 1, AR + "vacuum_laser": 1}, "Review cartridge cost")
    telescope = materials(recipes[CTC + "deep/binary_telescope"])
    require(telescope[SAMPLE] == telescope[BEAM] == 1, "Check binary telescope sample and beam crystal")
    return {"in": {CARTRIDGE: 1}, "out": 4}


def check_foundry(recipes):
    deep = CTC + "deep/"
    rotor = recipes[deep + "foundry_rotor"]
    grid = rotor["pattern"]
    require(rotor["type"] == "extendedcrafting:shaped_table" and len(grid) == len(grid[0]) == 9
            and all(edge.strip() for edge in (grid[0], grid[-1]))
            and all(any(line[i] != " " for line in grid) for i in (0, -1))
            and rotor["result"] == {"id": ROTOR, "count": 1}
            and materials(rotor) == {CTC + "drive_chamber": 1, COIL: 4, CTC + "guidance_array": 4,
                                     SAMPLE: 1, BILLET: 2, PLATE: 2}, "Review 9x9 foundry rotor")
    paired = CTC + "paired_sample"
    laminate, prism = CTC + "meteoric_laminate", CTC + "spectral_prism"
    row = recipes[deep + "stellar_foundry"]
    require(row["type"] == "draconicevolution:fusion_crafting" and row["techLevel"] == "wyvern"
            and row["catalyst"] == {"item": ROTOR} and len(row["ingredients"]) == 8
            and row["totalEnergy"] == 160000000 and row["result"] == {"id": CTC + "stellar_foundry", "count": 1}
            and materials(row) == {ROTOR: 1, laminate: 1, prism: 1, paired: 2, CTC + "isotope_matrix": 1,
                                   COIL: 1, CTC + "parallel_processor": 1, CTC + "industrial_control_unit": 1},
            "Review foundry fusion")
    for suffix, n, ticks, extra in (("", 1, 600, {laminate: 1, prism: 1}),
                                    ("_batch", 4, 1200, {BILLET: 2, MO + "integration_matrix": 1})):
        row = recipes[deep + "phase_insert" + suffix]
        require(row["type"] == AR + "processing" and row["machine"] == "precision_assembler"
                and len(row["inputs"]) == 4 and not row.get("fluid_inputs") and not row.get("catalysts")
                and materials(row) == {paired: n, SAMPLE: 1, **extra}
                and row["outputs"] == [{"id": INSERT, "count": n}]
                and row["ticks"] == ticks and row["energy"] == 512, "Review phase insert" + suffix)


def returns(recipes, registered, lang):
    # Stock events are guaranteed base cargo on successful missions, not quest rewards.
    folder = KJS / "data/crust_to_cosmos/adv_rocketry/asteroid"
    initial = first_cores(recipes)
    initial[PLATE], quantum_energy = check_quantum(recipes)
    check_foundry(recipes)
    rules = {SAMPLE: check_sampling(recipes), CARTRIDGE: {"in": materials(recipes[CTC + "astro/cartridge"])}}
    energy = Counter()
    # A probe needs a first plate. Exclude it from the refit inputs to avoid a cycle,
    # then check below that refitting happens only after both probes have flown.
    refit = recipes[CTC + "quantum/refit/ferrous_probe"]
    rules[PLATE] = {"in": materials(dict(refit, ingredients=[v for v in refit["ingredients"] if v["consume"]])),
                    "out": refit["result"]["count"]}
    energy[PLATE] = refit["totalEnergy"]
    for name in ("mill/flux_concentrate", "mill/refining/plasma_billet"):
        row = recipes[CTC + name]
        product, = row["outputs"]
        rules[product["id"]] = {"in": materials(row), "out": product["count"]}
    for name in ("cosmos/field_coil_from_meteorite", "cosmos/guidance_array_from_prism",
                 "cosmos/drive_chamber", "deep/ferrous_probe", "deep/spectral_probe",
                 "deep/binary_telescope", "deep/meteoric_laminate", "deep/spectral_prism",
                 "deep/foundry_rotor", "deep/stellar_foundry"):
        row = recipes[CTC + name]
        stack = row.get("result") or row["output"]
        id_ = stack["id"]
        rules[id_] = {"in": materials(row), "out": stack["count"]}
        energy[id_] = row.get("totalEnergy", 0)
    steps = []
    cargo = [CTC + item for item in ("meteoric_blank", "spectral_geode", "paired_sample")]
    for name, distance, probe, product, n in zip(("iron_reef", "prism_belt", "twin_vein"), (20, 25, 30),
                                                 (*PROBES, CTC + "binary_telescope"), cargo, (8, 8, 12)):
        spec = read(folder / (name + ".json"))
        artifact, = spec["required_artifacts"]
        require(spec["distance"] == distance and artifact["count"] == 1 and spec["probability"] > 0
                and artifact["id"] == probe and spec["base"] == product and spec["mass"] == n * 2
                and spec["richness"] == 0.5 and spec["mass_variability"] == spec["richness_variability"] == 0
                and spec["base"] in registered and all(s["weight"] > 0 for s in spec["ores"])
                and all(l["asteroid.crust_to_cosmos." + name] for l in lang), name)
        steps.append({"check": artifact["id"], "reward": {spec["base"]: spec["mass"] // 2}})
    steps.append({"check": CTC + "stellar_foundry"})
    leaves = {item for rule in rules.values() for item in rule["in"]} - rules.keys()
    buy, batches, _, stock, log = trace({"recipes": rules, "leaves": sorted(leaves)}, steps, initial)
    require(buy[CTC + "warp_trace"] == 1, "Third survey must consume exactly one return record")
    require(not (buy.keys() & (set(cargo) | initial.keys())), "Additional cargo or core needed: " + str(buy))
    require(log[2][3][SAMPLE] == log[2][3][CARTRIDGE] == 1 and stock[SAMPLE] == 2
            and stock[CORE] == stock[PLATE] == 0 and [stock[k] for k in cargo] == [1, 3, 10],
            "Check first mission stock after exposure")
    require(log[3][3][PLATE] == batches[PLATE] == batches[ROTOR] == batches[FLUX] == batches[BILLET] == 1
            and stock[ROTOR] == stock[BILLET] == 0 and stock[FLUX] == 2, "Review rotor replenishment")
    require(all(stock[step["check"]] == 1 for step in steps), "Lost a probe or terminal reward")
    total = sum(batches[k] * energy[k] for k in batches)
    require(total + quantum_energy == 396000000 and stock[CTC + "drive_chamber"] == 2
            and stock[COIL] == 2 and stock[CTC + "guidance_array"] == 3
            and stock[CTC + "isotope_matrix"] == 4, "Review fusion order")
    seed = recipes[CTC + "deep/seeded_awakening"]
    retained = [v["ingredient"]["item"] for v in seed["ingredients"] if not v["consume"]]
    require(retained == [CTC + "stellar_foundry"] and len(seed["ingredients"]) == 8, "Review seeded catalyst")
    cost = Counter()
    for part, output, size, count in (("sps_shells", "mekanism:sps_casing", 12, 6),
                                      ("nucleosynthesizer", "mekanism:antiprotonic_nucleosynthesizer", 1, 1),
                                      ("crystal_blanks", "mekmm:empty_crystal", 64, 2)):
        row = recipes[CTC + "deep/" + part]
        holders = [slot["ingredient"]["item"] for slot in row["ingredients"] if not slot["consume"]]
        require(holders == retained and len(row["ingredients"]) == 8 and
                row["result"] == {"id": output, "count": size}, "Review endgame batch " + part)
        require(row["catalyst"].get("item") != CTC + "stellar_foundry", "Foundry consumed")
        parts = materials(dict(row, ingredients=[v for v in row["ingredients"] if v["consume"]]))
        for item, n in parts.items():
            cost[item] += n * count
    # Convert remaining blanks/geodes 1:1. Ignore probabilistic ore bonuses.
    products = [CTC + "meteoric_laminate", CTC + "spectral_prism"]
    for raw, part in zip(cargo, products):
        require(rules[part] == {"in": {raw: 1}, "out": 1}, "Check cargo conversion " + part)
        stock[raw] -= cost[part]
    stock[cargo[2]] -= cost[cargo[2]]
    require(stock[CTC + "paired_sample"] == 1, "Third shipment cannot cover the SPS and first UU order")
    isotope = CTC + "isotope_matrix"
    stock[isotope] -= cost[isotope]
    require([stock[k] for k in cargo + [isotope]] == [-7, -5, 1, -3], "Check postgame resupply")
    for step in steps[:2]:
        stock.update(step["reward"])
    stock[isotope] += 8
    require([stock[k] for k in cargo + [isotope]] == [1, 3, 1, 5], "Review repeat mission balance")
    print("3 returns: spare cargo 1/3/10, samples 2, chambers 2, coils 2, arrays 3, flux 2, fusion after cores:",
          total + quantum_energy)
    print("SPS + nucleosynthesizer + 128 blanks: repeat reef + belt, add 8 isotope matrices, spare 1/3/1 and 5")
    # Compare four inserts alone, starting from this stock. Other creative
    # components, more UU and flight costs are separate orders.
    for suffix, deficits, refill, power in (("", [4, 2, 3], 1, 1228800), ("_batch", [0, 0, 3], 0, 614400)):
        insert = recipes[CTC + "deep/phase_insert" + suffix]
        route = {k: rules[k] for k in (*products, SAMPLE, CARTRIDGE, BILLET)}
        route[INSERT] = {"in": materials(insert), "out": insert["outputs"][0]["count"]}
        leaves = {item for rule in route.values() for item in rule["in"]} - route.keys()
        buy, runs, _, _, _ = trace({"recipes": route, "leaves": sorted(leaves)},
                                   [{"check": INSERT, "count": 4}], {k: stock[k] for k in (*cargo, SAMPLE, FLUX)})
        require([buy[k] for k in cargo] == deficits and runs[SAMPLE] == runs[CARTRIDGE] == refill
                and not buy[FLUX] and runs[BILLET] == buy[MO + "integration_matrix"] == int(bool(suffix))
                and runs[INSERT] * insert["ticks"] * insert["energy"] == power,
                "Review four insert orders" + suffix)
    print("Four inserts alone: cargo short 4/2/3 + 1 exposure (single) or 0/0/3 + 1 billet batch (bulk)")


def main():
    rows, groups = generated()
    registered, languages = check_assets()
    kinds = Counter()
    for key, row in rows.items():
        if groups[key] not in ("orbit", "launch", "stellar", "cosmos", "deep"):
            continue
        if row.get("neoforge:conditions") == FALSE:
            continue
        if "pattern" in row:
            materials(row)
        if row["type"] in ("immersiveengineering:blueprint", CTC + "precision_assembly"):
            require(1 <= len(row["inputs"]) <= 6, "Blueprint input slots " + key)
            if groups[key] == "stellar":
                require(row.get("blueprint", row.get("category")) == "ctc_orbital", key)
                kinds[row["type"]] += 1
    require(kinds == {"immersiveengineering:blueprint": 5, CTC + "precision_assembly": 3}, str(kinds))
    bp = rows[CTC + "stellar/orbital_blueprint"]["result"]
    require(bp["components"]["immersiveengineering:blueprint"] == "ctc_orbital", "Blueprint mismatch")
    check_station(rows, registered)
    check_sources(rows, registered)
    check_creative(rows, groups)
    launch(rows)
    returns(rows, registered, languages)


if __name__ == "__main__":
    main()
