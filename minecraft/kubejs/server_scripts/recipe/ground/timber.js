// 燧石斧与马力砧板。砧板原配方只用两根原木，燧石斧和镐能在背包中制作。
// 木板和木台阶都只在砧板上加工；锯木厂、回收旧家具和木板改色不受此处影响。
ServerEvents.generateData('after_mods', event => {
    let put = (id, recipe) => event.json(id.replace(':', ':recipe/'), recipe)
    let stop = id => put(id, {type:'minecraft:crafting_shapeless', 'neoforge:conditions':[{type:'neoforge:false'}]})
    let chop = (name, input, output, count) => put('crust_to_cosmos:chopping/' + name, {
        type:'horsepowered:chopping', ingredient:input, result:{id:output, count:count}, time:1
    })

    // 原版十一组木板已有马力配方；木台阶统一改为一块木板劈两块，与原版三块出六块等料率。
    for (let wood of ['oak','spruce','birch','jungle','acacia','dark_oak','mangrove','cherry','crimson','warped','bamboo']) {
        stop('minecraft:' + wood + '_planks')
        stop('minecraft:' + wood + '_slab')
        chop(wood + '_slab', {item:'minecraft:' + wood + '_planks'}, 'minecraft:' + wood + '_slab', 2)
    }

    // 保留原木、去皮及全树皮变体的原生标签，沿用普通木每根四块的出板率。
    for (let wood of ['pine','plum','willow','wisteria']) {
        stop('environmental:' + wood + '_planks')
        chop(wood, {tag:'environmental:' + wood + '_logs'}, 'environmental:' + wood + '_planks', 4)
        stop('environmental:' + wood + '_slab')
        chop(wood + '_slab', {item:'environmental:' + wood + '_planks'}, 'environmental:' + wood + '_slab', 2)
    }
    for (let wood of ['runewood','soulwood']) {
        let planks = 'malum:' + wood + '_planks'
        stop(planks)
        chop(wood, {tag:'malum:' + wood + '_logs'}, planks, 4)
        stop(planks + '_slab')
        chop(wood + '_planks_slab', {item:planks}, planks + '_slab', 2)
        // Malum 的 boards 也算木板。改为成材后等量拼花，避免与十字形粗制板配方重叠。
        let boards = 'malum:' + wood + '_boards'
        put(boards, {
            type:'minecraft:crafting_shaped', category:'building', pattern:['P P','   ','P P'],
            key:{P:{item:planks}}, result:{id:boards, count:4}
        })
        stop(boards + '_slab')
        chop(wood + '_boards_slab', {item:boards}, boards + '_slab', 2)
    }
    stop('integrateddynamics:crafting/menril_planks')
    chop('menril', {tag:'integrateddynamics:menril_logs'}, 'integrateddynamics:menril_planks', 4)
    stop('integrateddynamics:crafting/menril_slab')
    chop('menril_slab', {item:'integrateddynamics:menril_planks'}, 'integrateddynamics:menril_slab', 2)
    stop('deeperdarker:echo_planks')
    stop('deeperdarker:bloom_planks')
    chop('echo', {tag:'deeperdarker:echo_logs'}, 'deeperdarker:echo_planks', 4)
    chop('bloom', {tag:'deeperdarker:bloom_stems'}, 'deeperdarker:bloom_planks', 4)
    stop('deeperdarker:echo_slab')
    stop('deeperdarker:bloom_slab')
    chop('echo_slab', {item:'deeperdarker:echo_planks'}, 'deeperdarker:echo_slab', 2)
    chop('bloom_slab', {item:'deeperdarker:bloom_planks'}, 'deeperdarker:bloom_slab', 2)

    stop('aquaculture:planks_from_driftwood')
    chop('driftwood', {item:'aquaculture:driftwood'}, 'minecraft:oak_planks', 4)

    // 特殊木材保留各自出板率。紫颂甘蔗先压块，切去皮块得到对应的去皮板。
    stop('unusualend:chorus_cane_plank')
    stop('unusualend:chorus_cane_planks')
    stop('unusualend:chorus_cane_planks_via_stripped')
    for (let prefix of ['','stripped_']) {
        chop(prefix + 'chorus_cane', {item:'unusualend:' + prefix + 'chorus_cane_block'},
            'unusualend:' + prefix + 'chorus_nest_planks', 4)
    }
    stop('unusualend:chorusnestslabrecipe')
    stop('unusualend:strippedchorusnestslabrecipe')
    chop('chorus_nest_slab', {item:'unusualend:chorus_nest_planks'}, 'unusualend:chorus_nest_slab', 2)
    chop('stripped_chorus_nest_slab', {item:'unusualend:stripped_chorus_nest_planks'},
        'unusualend:stripped_chorus_nest_slab', 2)
    stop('adv_rocketry:legacy/alienwoodplanks')
    stop('adv_rocketry:rootwood_planks_from_rootwood_log')
    stop('adv_rocketry:rootwood_planks_from_stripped_rootwood_log')
    chop('alien', {item:'adv_rocketry:alien_log'}, 'adv_rocketry:alien_planks', 4)
    chop('rootwood', [{item:'adv_rocketry:rootwood_log'},{item:'adv_rocketry:stripped_rootwood_log'}],
        'adv_rocketry:rootwood_planks', 4)
    chop('rubber', ['rubber_log','stripped_rubber_log','rubber_wood','stripped_rubber_wood'].map(s => ({item:'ifeu:' + s})),
        'ifeu:rubber_planks', 4)

    // 普通木棍可在砧板上劈出。防腐木棍也留同类入口，不强制再走另一套手锯。
    chop('treated_sticks', {tag:'immersiveengineering:treated_wood'}, 'immersiveengineering:stick_treated', 2)
})
