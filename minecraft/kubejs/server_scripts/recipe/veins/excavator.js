// Pin metal-bearing IE deposits after IG replaces the same recipe IDs.
// Retain native rocks, sulfur, rare host minerals and non-metal outputs.
ServerEvents.generateData('after_mods', event => {
    let item = (id, chance) => ({ chance: chance, output: { id: id } })
    let ore = (key, chance) => item('immersivegeology:normal_ore_' + key, chance)
    let tagged = (key, chance) => ({ chance: chance, output: { tag: 'c:' + key } })
    let sulfur = chance => tagged('dusts/sulfur', chance)
    let mix = (name, weight, fail, ores, biome, background) => {
        let nether = biome === 'nether'
        let predicates = [[nether ? 'minecraft:is_nether' : 'minecraft:is_overworld']]
        if (biome && !nether) predicates.push(['minecraft:is_' + biome])
        let spoils = nether
            ? [item('minecraft:netherrack', 0.5), item('minecraft:basalt', 0.3), item('minecraft:gravel', 0.2)]
            : [item('minecraft:gravel', 0.2), item('minecraft:cobblestone', 0.5), item('minecraft:cobbled_deepslate', 0.3)]
        let id = name.includes(':') ? name : 'immersiveengineering:' + name
        event.json(id.replace(':', ':recipe/mineral/'), {
            type: 'immersiveengineering:mineral_mix',
            biome_predicates: predicates,
            weight: weight,
            fail_chance: fail,
            ores: ores,
            spoils: spoils,
            sample_background: 'minecraft:' + (background || 'stone')
        })
    }

    mix('banded_iron', 25, 0.05, [
        ore('hematite', 0.60), ore('magnetite', 0.20), item('minecraft:dripstone_block', 0.20)
    ])
    mix('auricupride', 30, 0.10, [
        ore('chalcocite', 0.35), ore('copper', 0.35), ore('gold', 0.20), ore('pyrite', 0.10)
    ])
    mix('rich_auricupride', 20, 0.10, [ore('gold', 0.60), ore('copper', 0.40)], 'badlands')
    mix('lazulitic_intrusion', 15, 0.10, [tagged('ores/lapis', 0.75), ore('gold', 0.15), sulfur(0.10)])
    mix('chalcopyrite', 25, 0.05, [
        ore('chalcopyrite', 0.40), ore('pyrite', 0.20), ore('copper', 0.15),
        ore('hematite', 0.10), sulfur(0.15)
    ])
    mix('galena', 15, 0.05, [
        ore('galena', 0.30), ore('sphalerite', 0.15), ore('lead', 0.10), ore('smithsonite', 0.10),
        ore('silver', 0.10), ore('gold', 0.05), sulfur(0.20)
    ])
    mix('laterite', 20, 0.05, [
        ore('bauxite', 0.55), ore('hematite', 0.20), ore('ilmenite', 0.15), ore('millerite', 0.10)
    ])
    mix('uraninite', 10, 0.15, [
        ore('uraninite', 0.45), ore('thorianite', 0.25), ore('monazite', 0.20), ore('lead', 0.10)
    ])
    mix('wolframite', 20, 0.05, [
        ore('cassiterite', 0.20), ore('wolframite', 0.55), ore('magnetite', 0.15), ore('pyrolusite', 0.10)
    ])
    mix('mephitic_quarzite', 20, 0.15, [
        ore('gold', 0.20), item('minecraft:nether_quartz_ore', 0.60), sulfur(0.20)
    ], 'nether', 'netherrack')
    mix('pentlandite', 8, 0.25, [
        ore('millerite', 0.35), ore('magnetite', 0.10), ore('platinum', 0.05), sulfur(0.10),
        ore('molybdenite', 0.15), ore('vanadinite', 0.15), ore('zircon', 0.10)
    ], 'nether', 'basalt')
    mix('immersive_mechanical:chromite', 10, 0.10, [
        ore('chromite', 0.50), ore('magnetite', 0.30), ore('bauxite', 0.20)
    ], 'mountain')
    mix('immersivetechnology:dolomite', 5, 0.20, [
        item('minecraft:calcite', 0.60), item('minecraft:dripstone_block', 0.20),
        tagged('ores/magnesium', 0.10), ore('chromite', 0.10)
    ])
})
