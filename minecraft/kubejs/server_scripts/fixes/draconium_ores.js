// DE 彗星与混沌岛直接放置矿石，旧区块也可能仍有这些方块。
// 精准采集保留原方块，平常只取回母岩。矿石本身会掉经验，不能无条件掉回自身。
ServerEvents.generateData('after_mods', event => {
    let hosts = {
        overworld: 'minecraft:cobblestone',
        deepslate: 'minecraft:cobbled_deepslate',
        nether: 'minecraft:netherrack',
        end: 'minecraft:end_stone'
    }
    let ores = []
    for (let kind of Object.keys(hosts)) {
        let name = kind + '_draconium_ore'
        let ore = 'draconicevolution:' + name
        ores.push(ore)
        event.json('draconicevolution:loot_table/blocks/' + name, {
            type: 'minecraft:block',
            random_sequence: 'draconicevolution:blocks/' + name,
            pools: [{
                rolls: 1,
                entries: [{
                    type: 'minecraft:alternatives',
                    children: [{
                        type: 'minecraft:item', name: ore,
                        conditions: [{
                            condition: 'minecraft:match_tool',
                            predicate: { predicates: { 'minecraft:enchantments': [
                                { enchantments: 'minecraft:silk_touch', levels: { min: 1 } }
                            ] } }
                        }]
                    }, {
                        type: 'minecraft:item', name: hosts[kind],
                        conditions: [{ condition: 'minecraft:survives_explosion' }]
                    }]
                }]
            }]
        })
    }

    // DE 在方块总标签中直接列出四种矿石，在物品总标签中间接引用子标签。
    for (let registry of ['block', 'item']) {
        for (let path of ['ores', 'ores/draconium']) {
            event.json('c:tags/' + registry + '/' + path, { values: [], remove: ores })
        }
    }
})
