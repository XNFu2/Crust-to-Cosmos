// Keep the first two flights on the original workbench route.
ServerEvents.generateData('after_mods', event => {
    let de = 'draconicevolution:'
    let ctc = 'crust_to_cosmos:'
    let coil = ctc + 'field_coil'
    let coolant = ctc + 'cryogenic_manifold'
    let matrix = ctc + 'isotope_matrix'
    let contact = ctc + 'osmium_contact'
    let alloy = 'mekanism:alloy_infused'
    let wyvern = de + 'wyvern_core'
    let awakened = de + 'awakened_core'
    let ingot = '#c:ingots/draconium_awakened'
    let block = '#c:storage_blocks/draconium_awakened'
    let fragment = de + 'large_chaos_frag'
    let input = id => id.startsWith('#') ? {tag: id.substring(1)} : {item: id}
    let fusion = (path, level, energy, center, parts, output, amount) => {
        event.json(path, {
            type: de + 'fusion_crafting', techLevel: level, totalEnergy: energy,
            catalyst: center,
            ingredients: parts.map(id => ({consume: true, ingredient: input(id)})),
            result: {id: output, count: amount}
        })
    }

    fusion(ctc + 'recipe/deep/wyvern_cores', 'wyvern', 32000000,
        {type: de + 'stack', items: de + 'draconium_core', count: 6},
        ['#c:nether_stars', '#c:storage_blocks/draconium', coil, coolant, contact, contact, alloy, alloy],
        wyvern, 2)

    // Eight installed injectors leave six working positions after removing a pair.
    fusion(de + 'recipe/machines/awakened_crafting_injector', 'wyvern', 64000000,
        input(de + 'wyvern_crafting_injector'),
        [de + 'wyvern_crafting_injector', block, block, wyvern, ctc + 'guidance_array', coil],
        de + 'awakened_crafting_injector', 2)
    fusion(de + 'recipe/components/awakened_core', 'wyvern', 48000000,
        input('#c:nether_stars'),
        [wyvern, wyvern, wyvern, wyvern, ingot, ingot, coil, matrix],
        awakened, 1)

    // Make the four stabilizer cores before taking apart the twelve-injector ring.
    fusion(de + 'recipe/components/chaotic_core', 'draconic', 192000000,
        input(fragment),
        [fragment, fragment, fragment, fragment, awakened, awakened, awakened, awakened,
            ingot, ingot, 'advanced_ae:quantum_alloy_plate', ctc + 'plasma_billet'],
        de + 'chaotic_core', 1)

    // The original equipment stays in the center. Keep each refit within eight positions.
    let netherite = '#c:ingots/netherite'
    let refit = (name, part) => fusion(de + 'recipe/tools/draconic_' + name, 'draconic', 64000000,
        input(de + 'wyvern_' + name),
        [netherite, netherite, wyvern, ingot, ingot, de + 'draconic_energy_core', coil, part],
        de + 'draconic_' + name, 1)
    refit('chestpiece', coolant)
    refit('bow', ctc + 'guidance_array')
    refit('sword', 'advanced_ae:quantum_alloy_plate')
    fusion(de + 'recipe/tools/chaotic_chestpiece', 'chaotic', 192000000,
        input(de + 'draconic_chestpiece'),
        [de + 'chaotic_core', de + 'chaotic_energy_core', ingot, ingot, ingot, ingot,
            coolant, ctc + 'plasma_billet'],
        de + 'chaotic_chestpiece', 1)
})
