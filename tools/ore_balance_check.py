"""Check the stage-one mineral policy against installed JARs. Requires Python 3.11+ and Node.js.

This checks the JSON a reload would submit. It does not simulate NeoForge conditions,
runtime tag assignment, Almost Unified, or a working machine.
"""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import tomllib
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1] / "minecraft"
SCRIPTS = ROOT / "kubejs/server_scripts/recipe/ore_balance"
MODS = ("oritech", "mekanism", "mekmm", "actuallyadditions", "cyclic",
        "enderio", "enderio_evolution", "productivebees", "immersiveengineering", "immersivegeology", "neovitae")
FALSE = [{"type": "neoforge:false"}]
EVENTS = """
let rows = Object.create(null);
global.ServerEvents = {
  generateData(stage, build) {
    if (stage !== 'after_mods') throw Error('Unexpected data stage: ' + stage);
    build({json(key, data) {
      if (Object.hasOwn(rows, key)) throw Error('Duplicate: ' + key);
      rows[key] = data;
    }});
  }
};
for (let file of process.argv.slice(1)) require(file);
process.stdout.write(JSON.stringify(rows));
"""


def require(check, message):
    if not check:
        raise ValueError(message)


def read_jars():
    recipes, assets = {}, set()
    for mod in MODS:
        jars = [p for p in (ROOT / "mods").glob("*.jar") if p.name.lower().startswith(mod + "-")]
        require(len(jars) == 1, f"{mod} expected one JAR, got {jars}")
        with ZipFile(jars[0]) as jar:
            for key in jar.namelist():
                if key.startswith(f"data/{mod}/recipe/") and key.endswith(".json"):
                    recipes[key[5:-5].replace("/", ":", 1)] = json.loads(jar.read(key))
                elif key.startswith(f"assets/{mod}/models/item/") and key.endswith(".json"):
                    assets.add(mod + ":" + Path(key).stem)
    return recipes, assets


def check_replication():
    """Verify the three DataMaps and the UU budget. Return the audited sample IDs."""
    expected = {
        "mekmm:data_maps/item/item_replicator",
        "mekmm:data_maps/fluid/fluid_replicator",
        "mekmm:data_maps/mekanism/chemical/chemical_replicator",
    }
    jars = list((ROOT / "mods").glob("mekmm-*.jar"))
    require(len(jars) == 1, f"Expected one MekMM JAR, got {jars}")
    with ZipFile(jars[0]) as jar:
        bundled = {key[5:-5].replace("/", ":", 1) for key in jar.namelist()
                   if key.startswith("data/") and "/data_maps/" in key and key.endswith("_replicator.json")}
        synthesis = json.loads(jar.read("data/mekmm/recipe/nucleosynthesizing/uu_matter.json"))
        uu = "mekmm:uu_matter"
        require(synthesis["item_input"] == {"item": "mekmm:empty_crystal", "count": 64}
                and synthesis["chemical_input"] == {"chemical": "mekanism:antimatter", "amount": 2}
                and synthesis["per_tick_usage"] is False and synthesis["output"] == {"id": uu, "count": 1},
                "Review solid UU synthesis")
        for path in ("chemical_conversion/uuitem_to_uuchemical", "oxidizing/uu_matter"):
            row = json.loads(jar.read(f"data/mekmm/recipe/{path}.json"))
            require(row["input"] == {"item": uu, "count": 1} and row["output"] == {"id": uu, "amount": 500},
                    f"Review chemical UU yield: {path}")
    require(bundled == expected, f"Review MekMM replication maps: {bundled ^ expected}")
    script = SCRIPTS.parent / "remove/mekmm_replicator.js"
    maps = json.loads(subprocess.check_output(["node", "-e", EVENTS, str(script)]))
    require(maps.keys() == expected, "Missing or extra MekMM overrides")
    prices = dict(sealed_circuit=3, industrial_control_unit=4, pressure_seal=3, servo_actuator=5,
                  orbital_frame=5, avionics_board=6, osmium_contact=8, cryogenic_manifold=10, parallel_processor=15,
                  field_coil=100, guidance_array=125, isotope_matrix=250, plasma_billet=500)
    parts = {"crust_to_cosmos:" + name: {"uu_amount": price} for name, price in prices.items()}
    parts["advanced_ae:quantum_alloy"] = {"uu_amount": 250}
    parts["advanced_ae:quantum_alloy_plate"] = {"uu_amount": 750}
    for key, data in maps.items():
        allowed = parts if key == "mekmm:data_maps/item/item_replicator" else {}
        require(data == {"replace": True, "values": allowed} and data["replace"] is True,
                f"Unexpected MekMM replication entries: {key}")
    print(f"MekMM: {len(parts)} named item samples, 0 fluids, 0 chemicals, 500 mB per solid UU")
    return set(parts)


def main():
    check_replication()
    scripts = sorted(SCRIPTS.glob("*.js"))
    require(len(scripts) >= 2, "Missing ore balance scripts")
    result = subprocess.check_output(["node", "-e", EVENTS, *map(str, scripts)])
    changes = json.loads(result)
    original, assets = read_jars()
    disabled = {k for k, r in changes.items() if r.get("neoforge:conditions") == FALSE}
    custom = {k for k in changes if k.startswith("crust_to_cosmos:recipe/")}
    require(custom == {"crust_to_cosmos:recipe/ore_balance/" + name
                       for name in ("slag_washing", "uranium_crystal")}, custom)
    for key, recipe in changes.items():
        if key not in custom:
            require(key in original, f"ID not found in installed JAR(s): {key}")
            require(original[key]["type"] == recipe["type"], f"Recipe type changed: {key}")
        for item in re.findall(r'"(?:id|item)": "((?:immersiveengineering|immersivegeology|oritech):[\w/]+)"',
                               json.dumps(recipe)):
            if item.startswith("oritech:still_"):
                continue
            require(item in assets, f"Missing item model for {item} in {key}")

    slurry = {k for k, r in original.items() if r.get("type") == "mekanism:dissolution"
              and ":dirty_" in r["output"]["id"]}
    require(len(slurry) == 24 and slurry <= disabled, f"Review slurry route changes: {slurry - disabled}")
    for k, r in original.items():
        if r["type"] == "mekanism:dissolution" and k not in slurry:
            require(k not in changes, f"Non-metal dissolution changed: {k}")
        if k.startswith("oritech:recipe/centrifuge/") and "/compat/create/" not in k and k not in disabled:
            require("c:clumps/" not in str(changes.get(k, r)), f"Shared clump input remains: {k}")
        if k.startswith("oritech:recipe/") and k not in disabled and r["type"].startswith("oritech:"):
            final = changes.get(k, r)
            if re.search(r"c:raw_materials/(iron|gold|copper|nickel|platinum|uranium)'", str(final)):
                require(final["results"][0]["count"] <= 1, f"Raw bonus remains: {k}")
    for metal in ("iron", "gold", "copper", "nickel", "platinum"):
        for prefix, suffix in (("compat/immersiveengineering/alloying/", "gem"),
                               ("compat/immersiveengineering/arcalloying/", "gem"),
                               ("foundry/alloy/gem/", ""), ("atomicforge/dust/", "")):
            key = "oritech:recipe/" + prefix + metal + suffix
            require(key in disabled, "Gem bonus remains: " + key)
        for route in ("clump/", "fluid/clumpacid/"):
            key = "oritech:recipe/centrifuge/" + route + metal
            r = changes[key]
            require(r["ingredients"] == [{"item": f"oritech:{metal}_clump"}], key)
            require(r["results"][0] == {"id": f"oritech:{metal}_gem", "count": 1}, key)
        for mode in ("smelting", "blasting"):
            key = f"oritech:recipe/{metal}_ingot_from_{mode}_{metal}_gem"
            require(key not in changes and original[key]["result"]["count"] == 1, key)

    # Productive Bees ships these recipes even without Alchemistry. They must stay conditional.
    alchemy = {k for k in original if k.startswith("productivebees:recipe/alchemistry/")}
    guard = {"type": "neoforge:mod_loaded", "modid": "alchemistry"}
    require(not alchemy.intersection(changes), "Obsolete Alchemistry overrides")
    for key in alchemy:
        require(guard in original[key].get("neoforge:conditions", []), "Unguarded recipe: " + key)

    # Component identity, pollen drops, and load conditions must survive rate changes.
    rates = Counter()
    for k, r in changes.items():
        if k.startswith("productivebees:") and k not in disabled:
            require(k.startswith("productivebees:recipe/bee_produce/"), k)
            old = original[k]
            rate = r["results"][0]["chance"]
            require(0 < rate < old["results"][0].get("chance", 1), k)
            rates[rate] += 1
            old["results"][0]["chance"] = rate
            if k.endswith(("/lead_bee", "/amethyst_bee")):
                # The bundled lead comb says 'leaden', but both centrifuges read 'lead'.
                # The vanilla amethyst comb recipe omits the component entirely.
                bee = old["ingredient"]
                require(any(key.startswith("productivebees:recipe/centrifuge/")
                            and rec.get("ingredient", {}).get("components", {}).get("productivebees:bee_type") == bee
                            for key, rec in original.items() if isinstance(rec.get("ingredient"), dict)), k)
                old["results"][0]["item"] = {"type": "productivebees:component",
                                              "components": {"productivebees:bee_type": bee},
                                              "items": "productivebees:configurable_honeycomb"}
            require(old == r, f"Unexpected change to bee, pollen or condition: {k}")
    require(rates == {0.05: 21, 0.02: 22, 0.01: 51}, rates)
    require(all(k in changes for k in original if k.startswith("productivebees:recipe/bee_produce/raw_materials/")),
            "New unmanaged raw-material bee")
    for key in ("actuallyadditions:recipe/mininglens/stone_black_quartz_ore", "oritech:recipe/assembler/motor",
                "oritech:recipe/centrifuge/compat/immersiveengineering/carbon_fibre_strands",
                "productivebees:recipe/bee_produce/bloody_bee", "productivebees:recipe/bee_produce/experience_bee"):
        require(key in original and key not in changes, f"Expected original utility recipe: {key}")
    config = tomllib.loads((ROOT / "config/oritech-common.toml").read_text("utf-8-sig"))["machineSettings"]
    for name, machine in config["processingMachines"].items():
        if isinstance(machine, dict) and machine.get("maxEnergyInsertion", 0) > 0:
            require(machine["energyPerTick"] <= machine["maxEnergyInsertion"] <= machine["energyCapacity"], name)
    print(f"OK: {len(disabled)} disabled, {len(changes) - len(custom) - len(disabled)} replaced, "
          f"{len(custom)} added. {len(slurry)} slurry inputs disabled. Bee chances: {dict(rates)}")
    for mod in MODS:
        ids = [k for k in changes if k.startswith(mod + ":")]
        if ids:
            print(mod, "disabled", len(disabled.intersection(ids)), "replaced", len(set(ids) - disabled))


if __name__ == "__main__":
    main()
