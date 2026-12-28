// 新矿由小行星返航带回。龙粉冶炼和龙锭、粒、块之间的换算沿用 DE。
ServerEvents.generateData('after_mods', event => {
    let disable = (id, type) => event.json(id, {
        type: type, 'neoforge:conditions': [{ type: 'neoforge:false' }]
    })
    disable('draconicevolution:recipe/components/draconium_ingot_from_ore', 'minecraft:smelting')
    disable('industrialforegoing:recipe/laser_drill_ore/ores/draconium', 'industrialforegoing:laser_drill_ore')
    for (let path of ['overworld/de_draconium', 'overworld/de_draconium_deepslate',
                      'nether/de_draconium', 'end/de_draconium']) {
        disable('envirotech:recipe/envirotech/void_miner_drops/ore/' + path, 'envirotech:void_miner_drops')
    }

    // 普通龙蜂依旧能育种和产巢脾。离心保留原蜂蜡，移除可持续增殖的龙粒。
    event.json('productivebees:recipe/centrifuge/draconicevolution/honeycomb_draconium', {
        type: 'productivebees:centrifuge',
        ingredient: {
            type: 'productivebees:component',
            components: { 'productivebees:bee_type': 'productivebees:draconium' },
            items: 'productivebees:configurable_honeycomb'
        },
        outputs: [{ item: { item: 'productivebees:wax' } }],
        'neoforge:conditions': [{ type: 'neoforge:mod_loaded', modid: 'draconicevolution' }]
    })
})
