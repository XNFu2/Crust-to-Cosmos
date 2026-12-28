// 木石工具已由 Flint Tools Reworked 禁用。仅替换需要新制工具的配方，保留战利品的修复、回收和锻造。
// 本版燧石刀属 minecraft:swords，斧、镐也有对应工具；锹和锄只改用铁制品。
ServerEvents.generateData('after_mods', event => {
    let knife = {item:'flint_tools_reworked:flint_knife'}
    let axe = {item:'flint_tools_reworked:flint_axe'}
    let pick = {item:'flint_tools_reworked:flint_pickaxe'}
    let hoe = {item:'minecraft:iron_hoe'}
    let shovel = {item:'minecraft:iron_shovel'}

    // 仅替换原本消耗木剑的 16 种蜂巢。铁剑、钻石剑的蜂巢与清空配方不变。
    let nest = (name, material) => event.json('productivebees:recipe/nests/' + name + '_nest', {
        type:'minecraft:crafting_shapeless',
        ingredients:[knife, {item:'minecraft:' + material}],
        result:{id:'productivebees:' + name + '_nest'}
    })
    for (let wood of ['acacia','birch','cherry','dark_oak','jungle','mangrove','oak','spruce']) {
        nest(wood + '_wood', wood + '_log')
    }
    for (let block of ['coarse_dirt','glowstone','gravel','sand','soul_sand','sugar_cane']) {
        nest(block, block)
    }
    nest('bumble_bee', 'grass_block')
    nest('snow', 'snow_block')

    let shaped = 'minecraft:crafting_shaped'
    for (let row of [['scepter_rotation','stone',hoe], ['scythe_brush','iron_nugget',hoe], ['scythe_leaves','charcoal',axe]]) {
        event.json('cyclic:recipe/' + row[0], {
            type:shaped, pattern:[' th',' st','s  '],
            key:{s:{item:'minecraft:stick'}, t:{item:'minecraft:' + row[1]}, h:row[2]},
            result:{id:'cyclic:' + row[0]}
        })
    }
    event.json('farmersdelight:recipe/cooking_pot', {
        type:shaped, category:'misc', pattern:['bSb','iWi','iii'],
        key:{S:shovel, W:{tag:'c:buckets/water'}, b:{item:'minecraft:brick'}, i:{tag:'c:ingots/iron'}},
        result:{id:'farmersdelight:cooking_pot', count:1}
    })
    event.json('ftbquests:recipe/loot_crate_opener', {
        type:shaped, group:'ftbquests:loot_crate_opener', pattern:['PCP','PBP','PPP'],
        key:{B:{item:'minecraft:book'}, P:{tag:'minecraft:planks'}, C:pick},
        result:{id:'ftbquests:loot_crate_opener', count:1}
    })
    let swapper = 'sophisticatedbackpacks:tool_swapper_upgrade'
    event.json('sophisticatedbackpacks:recipe/tool_swapper_upgrade', {
        'neoforge:conditions':[{type:'sophisticatedcore:item_enabled', itemRegistryName:swapper}],
        type:shaped, category:'misc', pattern:['RWR','PBA','ISI'],
        key:{A:axe, B:{item:'sophisticatedbackpacks:upgrade_base'}, I:{tag:'c:ingots/iron'},
            P:pick, R:{tag:'c:dusts/redstone'}, S:shovel, W:knife},
        result:{id:swapper, count:1}
    })
    event.json('unusualend:recipe/moult_dagger_recipe', {
        type:shaped, category:'misc', pattern:['aba','bcb','aba'],
        key:{a:{item:'unusualend:end_blob'}, b:{item:'unusualend:enderblob_block'}, c:knife},
        result:{id:'unusualend:bouncy_dagger', count:1}
    })
    for (let row of [['dig_slowdown',pick], ['melee_decrease',knife]]) {
        event.json('neovitae:recipe/downgrade/' + row[0], {
            type:'neovitae:sentient_downgrade', input:row[1], sentient_upgrade:'neovitae:' + row[0]
        })
    }

    // 同时保留两个档位会产生相同输入；木石合并工具也不作为其他配方的原料。铁制及以上保留。
    let off = (path, type) => event.json(path, {type:type, 'neoforge:conditions':[{type:'neoforge:false'}]})
    for (let tier of ['wooden','stone']) off('actuallyadditions:recipe/' + tier + '_aiot', 'minecraft:crafting_shapeless')
    for (let tier of ['wood','stone']) off('mekanismtools:recipe/' + tier + '_paxel', 'mekanismtools:paxel')
})
