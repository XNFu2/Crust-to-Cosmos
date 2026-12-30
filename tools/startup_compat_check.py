"""Offline checks for the 1.21.1 reload fixes. Requires Python 3.11+ and Node.

python -X utf8 -B tools/startup_compat_check.py [--jar PATH | --mirrors]
Read the installed mods and compare overrides with original data. Nonzero on drift.
No game launch. The Node fixture simulates item registration, not a server reload.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tomllib
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "minecraft"
SCRIPT = "kubejs/server_scripts/fixes/conditional_loot.js"
JEI = "configureddefaults/config/jeioptimizations.properties"
TABLES = {
    "more_immersive_wires": ("more-immersive-wires-", "cc_connector cc_modem cc_relay rs_connector rs_relay"),
    "extendedae": ("ExtendedAE-", "ex_emc_interface"),
    "sfm": ("Super Factory Manager (SFM)-", "buffer"),
    "unusualend": ("unusualend-", "celestial_fluid warped_endstone_sprouts"),
}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def mod(prefix):
    matches = list((GAME / "mods").glob(prefix + "*.jar"))
    check(len(matches) == 1, f"Expected one {prefix} JAR, found {matches}")
    return matches[0]


def metadata(archive):
    return tomllib.loads(archive.read("META-INF/neoforge.mods.toml").decode("utf-8-sig"))


def check_target(jar):
    with ZipFile(mod("BrandonsCore-")) as target, ZipFile(jar) as companion:
        base = metadata(target)["mods"][0]
        deps = metadata(companion)["dependencies"]["crust_to_cosmos"]
        locks = [d for d in deps if d["modId"] == "brandonscore"]
        check(base["modId"] == "brandonscore" and base["version"] == "3.2.1.309",
              "Review MultiBlockManager and retire or revalidate its Mixin before upgrading")
        check(len(locks) == 1 and locks[0]["versionRange"] == "[3.2.1.309]"
              and locks[0]["type"] == "optional" and locks[0]["side"] == "BOTH", "Missing exact lock")
        mixin = "BrandonMultiBlockManagerMixin"
        config = json.loads(companion.read("crust_to_cosmos.mixins.json"))
        check(mixin in config["mixins"], "Missing common Mixin")
        descriptor = b"(Ljava/util/Map;Lnet/minecraft/server/packs/resources/ResourceManager;Lnet/minecraft/util/profiling/ProfilerFiller;)V"
        target_class = "com/brandon3055/brandonscore/multiblock/MultiBlockManager.class"
        patch = companion.read(config["package"].replace(".", "/") + "/" + mixin + ".class")
        check(descriptor in target.read(target_class) and b"apply" + descriptor in patch, "Reload signature drift")


def check_loot():
    fixtures = {}
    for namespace, (prefix, paths) in TABLES.items():
        with ZipFile(mod(prefix)) as source:
            info, = (m for m in metadata(source)["mods"] if m["modId"] == namespace)
            fixtures[namespace] = [info["version"], paths.split()]
            for path in paths.split():
                table = json.loads(source.read(f"data/{namespace}/loot_table/blocks/{path}.json"))
                entries = [e for pool in table["pools"] for e in pool["entries"]]
                check(len(entries) == 1 and entries[0]["name"] == namespace + ":" + path
                      and "neoforge:conditions" not in table, f"Review upstream loot table {namespace}:{path}")
    subprocess.run(["node", "-e", NODE, str(GAME / SCRIPT), json.dumps(fixtures)], check=True)


NODE = """
const assert = require('node:assert/strict')
const mods = JSON.parse(process.argv[2])
const ids = Object.entries(mods).flatMap(([mod, [,paths]]) => paths.map(p => mod+':'+p))
let handler, mode, result
global.ServerEvents = {generateData(stage, run) {
    assert.equal(stage, 'after_mods')
    handler = run
}}
global.Platform = {
    isLoaded: mod => mode !== 'absent' && Object.hasOwn(mods, mod),
    getInfo: mod => ({getVersion: () => mode === 'updated' ? 'future' : mods[mod][0]})
}
global.Item = {exists: id => mode === 'all' || mode === id}
require(process.argv[1])
for (mode of ['none', 'all', 'absent', 'updated', ...ids]) {
    result = []
    handler({json(key, table) {
        assert.deepEqual(table, {type:'minecraft:block', pools:[]})
        result.push(key)
    }})
    const expected = ['all','absent','updated'].includes(mode) ? [] :
        ids.filter(id => id !== mode).map(id => id.replace(':', ':loot_table/blocks/'))
    assert.deepEqual(result.sort(), expected.sort(), mode)
}
"""


def check_data():
    paths = []

    def compare(prefix, path, edit):
        name = "kubejs/data/" + path + ".json"
        with ZipFile(mod(prefix)) as source:
            expected = json.loads(source.read(name.removeprefix("kubejs/")))
            edit(source, expected)
        check(expected == json.loads((GAME / name).read_bytes()), "Override drift: " + path)
        paths.append(name)

    def jewelry(source, data):
        fn = data["pools"][0]["entries"][0]["functions"][0]
        check(set(fn["materials"]) == {"#irons_jewelry:metal", "#irons_jewelry:gem"}, "Review jewelry keys")
        fn["materials"] = {k[1:]: v for k, v in fn["materials"].items()}
        for key in fn["materials"]:
            source.getinfo("data/irons_jewelry/tags/irons_jewelry/material/" + key.split(":")[1] + ".json")

    def advancement(source, data):
        check(data["parent"] == "cyclic:potions/noclip" and
              "data/cyclic/advancement/potions/noclip.json" not in source.namelist(), "Review Cyclic parent")
        source.getinfo("data/cyclic/advancement/potions/double_effects.json")
        data["parent"] = "cyclic:potions/double_effects"

    compare("irons_jewelry-", "irons_jewelry/loot_table/generate_jewelry_test_materials", jewelry)
    compare("cyclic-", "cyclic/advancement/potions/triple_effects", advancement)
    compare("industrialforegoing-", "industrialforegoing/curios/entities/entities",
            lambda _, data: data["slots"].remove("example"))
    settings = [line for line in (GAME / JEI).read_text().splitlines() if line and not line.startswith("#")]
    check(settings == ["never_thread=apothic_enchanting:enchantment"], "Review JEI threading exception")
    return [*paths, JEI, SCRIPT]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--jar", type=Path, help="check a candidate before installing it")
    mode.add_argument("--mirrors", action="store_true", help="also compare the installed files with pack/")
    args = cli.parse_args()
    jar = args.jar or mod("crust_to_cosmos-")
    check_target(jar)
    check_loot()
    paths = check_data()
    if args.mirrors:
        for name in [*paths, "mods/" + jar.name]:
            check((GAME / name).read_bytes() == (ROOT / "pack" / name).read_bytes(), "Mirror drift: " + name)
    print(f"{jar.name}: exact Brandon's Core lock, 9 conditional loot tables, 3 data fixes, JEI default OK")


if __name__ == "__main__":
    main()
