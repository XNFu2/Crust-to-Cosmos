"""Run python -X utf8 -B tools/ae2_trades_check.py with Node.js. No world or game required."""
from hashlib import sha256
import json
import subprocess
from zipfile import ZipFile

from ore_balance_check import ROOT, require

# Reviewed with javap -p -c. InitVillager adds a matter-ball purchase followed by
# calculation, engineering, logic and silicon press sales. AppEngBase registers it at NORMAL.
CLASSES = {
    "appeng/init/InitVillager.class": "8c4a189a8f16c4128dfe0b5934a085eb37c29eab6505470e88e776716bc11f4e",
    "appeng/core/AppEngBase.class": "694aaf8c2ccbe514c5a253993a3f74aa64d2410038f5b0198b06bbf3de98af5a",
}

CHECK = """
const assert = require('node:assert/strict')
class Buy {}
class Sell {}
const classes = {
    'net.neoforged.neoforge.event.village.VillagerTradesEvent': {},
    'net.neoforged.bus.api.EventPriority': {LOWEST: 5},
    'net.minecraft.world.entity.npc.VillagerTrades$EmeraldForItems': Buy,
    'net.minecraft.world.entity.npc.VillagerTrades$ItemsForEmeralds': Sell
}
let listener, version, warnings
global.Java = {loadClass: key => { assert.ok(classes[key], key); return classes[key] }}
global.Platform = {getInfo: id => { assert.equal(id, 'ae2'); return {getVersion: () => version} }}
global.NativeEvents = {onEvent(priority, type, handler) {
    assert.equal(priority, 5)
    assert.equal(type, classes['net.neoforged.neoforge.event.village.VillagerTradesEvent'])
    assert.equal(listener, undefined)
    listener = handler
}}
console.info = () => {}
console.warn = () => { warnings++ }
require(process.argv[1])
const researcher = 'ae2:fluix_researcher'
function check(mode) {
    const all = [new Buy(), new Sell(), new Sell(), new Sell(), new Sell()]
    if (mode === 'missing') all.pop()
    if (mode === 'extra') all.push(new Sell())
    if (mode === 'head') all[0] = new Sell()
    if (mode === 'tail') all[4] = new Buy()
    const before = all.slice()
    const tier = {size: () => all.length, get: i => all[i],
        subList: (from, to) => ({clear: () => all.splice(from, to-from)})}
    version = mode === 'upgrade' ? '19.2.21' : '19.2.20'
    warnings = 0
    listener({getType: () => mode === 'other' ? 'minecraft:librarian' : researcher,
        getTrades: () => ({get(level) {
            assert.equal(level, 4)
            return mode === 'absent' ? null : tier
        }})})
    const expected = mode === 'current' ? before.slice(0, 1) : before
    assert.equal(all.length, expected.length, mode)
    expected.forEach((item, index) => assert.equal(item, all[index], mode))
    assert.equal(warnings, ['current','other'].includes(mode) ? 0 : 1, mode)
}
for (const mode of ['current','other','absent','missing','extra','head','tail','upgrade']) check(mode)
"""


def main():
    jars = list((ROOT / "mods").glob("appliedenergistics2-*.jar"))
    require([p.name for p in jars] == ["appliedenergistics2-19.2.20.jar"], f"Review AE2 version: {jars}")
    with ZipFile(jars[0]) as jar:
        for name, expected in CLASSES.items():
            require(sha256(jar.read(name)).hexdigest() == expected, f"Review trade registration: {name}")
    subprocess.run(["node", "-e", CHECK, str(ROOT / "kubejs/server_scripts/fixes/ae2_researcher.js")],
                   check=True)
    quests = {}
    for name in ("launch.json", "lines/aether.json"):
        data = (ROOT.parent / "tools/quests" / name).read_text("utf-8-sig")
        quests.update((q["id"], q) for page in json.loads(data) for q in page["quests"])
    for key, parent, items in (
        ("l_inscriber", "l_stock", {"ae2:inscriber", "ae2:logic_processor_press", "ae2:silicon_press"}),
        ("aether_silicon", "l_inscriber", {"ae2:printed_silicon"}),
        ("aether_masks", "aether_silicon", {"ae2:calculation_processor_press", "ae2:engineering_processor_press"}),
    ):
        q = quests[key]
        require(q["needs"] == [parent] and set(q["items"]) == items, f"Changed AE2 gate: {key}")
    print("PASS: AE2 trade classes, 8 listener cases and 3 press quest gates (static)")


if __name__ == "__main__":
    main()
