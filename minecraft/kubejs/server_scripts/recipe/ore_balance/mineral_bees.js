// 在蜂箱产巢脾的环节控制矿产。保留育种、花粉、离心配方和全部非矿类蜜蜂。
ServerEvents.generateData('after_mods', event => {
    let limit = (group, names, chance) => {
        for (let file of names.split(' ')) {
            let path = group ? group + '/' + file : file
            let type = file
            if (file === 'aluminium') type = 'aluminum'
            if (file === 'steel_energized') type = 'energized_steel'
            let bee = 'productivebees:' + type
            let conditions = [{ type: 'productivebees:bee_exists', bee: bee }]
            // 保留与其他模组联动自带的加载条件。
            if (group === 'chemlib' && ['molybdenum', 'neodymium', 'palladium'].includes(file)) {
                conditions.push({ type: 'neoforge:not', value: { type: 'neoforge:mod_loaded', modid: 'gtceu' } })
            }
            let results = [{
                item: {
                    type: 'productivebees:component',
                    items: 'productivebees:configurable_honeycomb',
                    components: { 'productivebees:bee_type': bee }
                },
                chance: chance
            }]
            if (file !== 'salty') results.push({ item: { tag: 'c:pollens' }, chance: 0.05 })
            event.json('productivebees:recipe/bee_produce/' + path + '_bee', {
                type: 'productivebees:advanced_beehive', ingredient: bee,
                'neoforge:conditions': conditions, results: results
            })
        }
    }

    // 以每次蜂箱配方的基础概率计，不把升级、产量基因和离心产率算在内。
    limit('', 'coal', 0.05)
    limit('raw_materials', 'aluminium bismuth copper gold iron lead nickel silver tin zinc', 0.05)
    limit('gems', 'amethyst apatite cinnabar lapis', 0.05)
    limit('dusts', 'niter redstone salty sulfur', 0.05)
    limit('actuallyadditions', 'black_quartz', 0.05)
    limit('immersiveengineering', 'hop_graphite', 0.05)
    limit('alloys', 'brass bronze constantan electrum enderium invar lumium mithril signalum steel', 0.02)
    limit('enderio', 'conductive_alloy dark_steel end_steel energetic_alloy pulsating_alloy redstone_alloy soularium vibrant_alloy', 0.02)
    limit('ae2', 'sky_bronze sky_osmium', 0.02)
    limit('appliedenergistics2', 'sky_steel', 0.02)
    limit('pneumaticcraft', 'compressed_iron', 0.02)
    limit('raw_materials', 'iridium netherite osmium platinum radioactive titanium tungsten', 0.01)
    limit('gems', 'diamond emerald fluorite ruby sapphire', 0.01)
    limit('oritech', 'adamant biosteel duratium energite fluxite prometheum uranite_crystal', 0.01)
    limit('justdirethings', 'blazegold celestigem eclipsealloy ferricore', 0.01)
    // reactors 和 chemlib 是 Productive Bees 的配方目录。能否产出仍按原配方的材料标签判断。
    limit('reactors', 'blutonium cyanite graphite inanite insanite ludicrite magentite ridiculite', 0.01)
    limit('draconicevolution', 'awakened chaos draconium', 0.01)
    limit('mekanism', 'lithium refined_glowstone refined_obsidian', 0.01)
    limit('powah', 'steel_energized uraninite', 0.01)
    limit('rftoolsbase', 'dimensional_shard', 0.01)
    limit('chemlib', 'chromium lithium magnesium manganese molybdenum neodymium palladium plutonium thorium vanadium zirconium', 0.01)
})
