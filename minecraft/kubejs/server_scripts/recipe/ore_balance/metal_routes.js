// 只覆盖已核过的配方 ID。运行 python tools/ore_balance_check.py 复核模组更新后的差异。
ServerEvents.generateData('after_mods', event => {
    let off = (mod, path, type) => event.json(mod + ':recipe/' + path, {
        type: type, 'neoforge:conditions': [{ type: 'neoforge:false' }]
    })

    // 截断五倍矿的三类投入，保留已有浆液的处理及氢氟酸、营养液等非矿溶解。
    for (let metal of ['iron', 'gold', 'copper', 'osmium', 'tin', 'lead', 'uranium', 'silver']) {
        let mod = metal === 'silver' ? 'mekmm' : 'mekanism'
        for (let form of ['ore', 'raw_ore', 'raw_block']) {
            off(mod, 'processing/' + metal + '/slurry/dirty/from_' + form, 'mekanism:dissolution')
        }
    }

    // 保留原矿脉和矿区的价值。实用拓展镜片仍可获得黑石英和煤。
    let lens = path => off('actuallyadditions', 'mininglens/' + path, 'actuallyadditions:mining_lens')
    for (let ore of ['iron', 'gold', 'copper', 'diamond', 'emerald', 'lapis', 'redstone']) {
        lens('stone_' + ore + '_ore')
        lens('deepslate_deepslate_' + ore + '_ore')
        off('cyclic', 'crusher/' + ore + '_ore', 'cyclic:crusher')
        for (let prefix of ['', 'deepslate_']) {
            off('actuallyadditions', 'crushing/' + prefix + ore + '_ore', 'actuallyadditions:crushing')
        }
    }
    for (let path of ['nether_ancient_debris', 'nether_nether_gold_ore', 'nether_nether_quartz_ore',
        'immersiveengineering/silver_ore', 'mekanism/osmium_ore', 'mekanism/lead_ore',
        'mekanism/tin_ore', 'mekanism/uranium_ore', 'mekanism/fluorite_ore', 'powah/uraninite_ore']) {
        lens(path)
    }

    // 末影接口只保留粗金属主产 1 粉和原有伴生粉，不让磨球再放大。
    for (let metal of ['iron', 'gold', 'copper', 'aluminum', 'lead', 'osmium', 'tin', 'uranium', 'silver']) {
        off(metal === 'silver' ? 'enderio_evolution' : 'enderio', 'sag_milling/' + metal + '_ore', 'enderio:sag_milling')
    }
    for (let pair of [['iron', 'tin'], ['gold', 'copper'], ['copper', 'gold'], ['aluminum', 'iron'],
        ['lead', 'gold'], ['osmium', 'iron'], ['tin', 'copper'], ['uranium', 'lead']]) {
        let metal = pair[0]
        let raw = 'c:raw_materials/' + metal
        let dust = 'c:dusts/' + metal
        let byproduct = 'c:dusts/' + pair[1]
        event.json('enderio:recipe/sag_milling/raw_' + metal, {
            'neoforge:conditions': [raw, dust, byproduct].map(tag => ({
                type: 'neoforge:not', value: { type: 'neoforge:tag_empty', tag: tag }
            })),
            type: 'enderio:sag_milling', bonus: 'none', energy: 3200, input: { tag: raw },
            outputs: [{ item: { count: 1, tag: dust } }, { chance: 0.05, item: { count: 1, tag: byproduct } }]
        })
    }

    let block = (path, type) => off('oritech', path, 'oritech:' + type)
    let write = (path, data) => event.json('oritech:recipe/' + path, data)
    let product = id => ({ count: 1, id: 'oritech:' + id })
    let metalPairs = [['iron', 'nickel'], ['nickel', 'platinum'], ['gold', 'copper'], ['copper', 'gold'], ['platinum', 'fluxite']]

    // Oritech 专精分离。每份粗金属只给一份碎块，干法与酸洗只能选其中一种。
    for (let pair of metalPairs) {
        let metal = pair[0]
        let side = pair[1] === 'fluxite' ? 'fluxite' : 'small_' + pair[1] + '_dust'
        let clump = metal + '_clump'
        let gem = metal + '_gem'
        // 只接受本模组的碎块，不再用可接入 Mek 净化产物的公用 c:clumps/*。
        let input = [{ item: 'oritech:' + clump }]
        for (let machine of ['grinder', 'pulverizer']) {
            block(machine + '/ore/' + metal, machine)
            write(machine + '/raw/' + metal, {
                type: 'oritech:' + machine, ingredients: [{ tag: 'c:raw_materials/' + metal }],
                results: [product(machine === 'grinder' ? clump : metal + '_dust')], time: 120
            })
        }
        write('centrifuge/clump/' + metal, {
            type: 'oritech:centrifuge', ingredients: input,
            results: [product(gem), product(side)], time: 200
        })
        write('centrifuge/fluid/clumpacid/' + metal, {
            type: 'oritech:centrifuge_fluid', ingredients: input,
            fluidInput: { amount: 250, fluid: 'oritech:still_sulfuric_acid' },
            results: [product(gem)], time: 240,
            fluidOutputs: [{ amount: 125, fluid: 'oritech:still_mineral_slurry' }]
        })
        block('centrifuge/fluid/clump/' + metal, 'centrifuge_fluid')
        block('refinery/rawsheol/' + metal, 'refinery')
        // 保留宝石的 1:1 熔炼和高炉配方，移除每条再次倍增的熔炼路径。
        block('atomicforge/dust/' + metal, 'atomic_forge')
        block('foundry/alloy/gem/' + metal, 'foundry')
        off('oritech', 'compat/immersiveengineering/alloying/' + metal + 'gem', 'immersiveengineering:alloy')
        off('oritech', 'compat/immersiveengineering/arcalloying/' + metal + 'gem', 'immersiveengineering:arc_furnace')
    }

    // 去除兼容包反复处理同一份金属的路径，保留从成品锭研磨粉末及合金制造。
    for (let mod of ['mekanism', 'immersiveengineering']) {
        let metals = mod === 'mekanism' ? ['tin', 'lead', 'osmium'] : ['aluminum', 'lead', 'silver']
        for (let metal of metals) {
            for (let machine of ['grinder', 'pulverizer']) {
                for (let form of ['ore', 'raw']) {
                    block(machine + '/compat/' + mod + '/' + form + '/' + metal, machine)
                }
            }
            block('refinery/compat/' + mod + '/rawsheol/' + metal, 'refinery')
            if (mod === 'mekanism') {
                block('centrifuge/compat/mekanism/clump/' + metal, 'centrifuge')
                block('centrifuge/fluid/compat/mekanism/clump/' + metal, 'centrifuge_fluid')
                block('centrifuge/fluid/compat/mekanism/clumpacid/' + metal, 'centrifuge_fluid')
            }
        }
    }
    for (let machine of ['grinder', 'pulverizer']) {
        for (let ore of ['diamondore', 'lapisore', 'redstoneore', 'uraniumore']) block(machine + '/' + ore, machine)
        let uranium = [product('uranium_dust')]
        let crystal = [product('raw_uranium')]
        if (machine === 'grinder') {
            uranium.push(product('small_plutonium_dust'))
            crystal.push(product('small_plutonium_dust'))
        }
        write(machine + '/uranium', {
            type: 'oritech:' + machine, ingredients: [{ tag: 'c:raw_materials/uranium' }],
            results: uranium, time: 200
        })
        write(machine + '/uraniumcrystal', {
            type: 'oritech:' + machine, ingredients: [{ item: 'oritech:uranium_crystal' }],
            results: crystal, time: 240
        })
    }
    block('centrifuge/redstoneuran', 'centrifuge')
    block('centrifuge/compat/clump/crushed_uranium', 'centrifuge')
    block('centrifuge/fluid/compat/clumpwet/crushed_uranium', 'centrifuge_fluid')

    // 主世界已采用 IG 矿脉。给 Oritech 两种重要原料各留一条无需原版矿石的来源。
    event.json('crust_to_cosmos:recipe/ore_balance/slag_washing', {
        type: 'oritech:centrifuge_fluid', ingredients: [{ item: 'immersiveengineering:slag' }],
        fluidInput: { amount: 250, fluid: 'oritech:still_sulfuric_acid' },
        fluidOutputs: [{ amount: 125, fluid: 'oritech:still_mineral_slurry' }],
        results: [{ count: 1, id: 'minecraft:gravel' }], time: 240
    })
    event.json('crust_to_cosmos:recipe/ore_balance/uranium_crystal', {
        type: 'oritech:assembler',
        ingredients: [1, 2, 3, 4].map(() => ({ item: 'immersivegeology:crushed_ore_uraninite' })),
        results: [product('uranium_crystal')], time: 240
    })
})
