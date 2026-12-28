// 首批钢由 IG 选矿供料。模具和冲压机必须可以在触片之前造出。
ServerEvents.generateData('after_mods', event => {
    let ie = 'immersiveengineering:'
    let ig = 'immersivegeology:'
    let ctc = 'crust_to_cosmos:'
    let part = ie + 'component_iron'
    let drive = ie + 'component_steel'
    let refractory = ig + 'refractory_brick'
    let relay = ctc + 'electromechanical_relay'
    let control = ctc + 'industrial_control_unit'
    let contact = ctc + 'pressed_contact'
    let charge = ctc + 'steel_charge'
    let bundle = ctc + 'steel_charge_bundle'
    let copper = '#c:wires/copper'
    let red = '#c:dusts/redstone'
    let input = v => typeof v !== 'string' ? v : v.startsWith('#') ? {tag:v.substring(1)} : {item:v}
    let acid = {type:ie + 'fluid_stack', amount:1000, tag:'c:redstone_acid'}
    let put = (id, data) => event.json(id.replace(':', ':recipe/'), data)
    let craft = (name, count, pattern, parts, turn) => {
        let key = {}
        for (let c of Object.keys(parts)) key[c] = input(parts[c])
        let row = {type:'minecraft:crafting_shaped', category:'misc', key:key, pattern:pattern,
            result:{id:ie + name, count:count}}
        if (turn) {
            row.type = ie + 'turn_and_copy'
            row.eight_turn = true
        }
        put(ie + 'crafting/' + name, row)
    }
    let mix = (name, ingredients, item, count) => put(ctc + 'crafting/' + name, {
        type:'minecraft:crafting_shapeless', category:'misc', ingredients:ingredients,
        result:{id:item,count:count}
    })
    // 分离合金窑、焦炉和高炉的用料；半砖拆装不涉及原料转化。
    craft('alloybrick', 2, ['SF','FS'], {S:'#c:sandstone/blocks', F:refractory})
    craft('cokebrick', 3, ['CFC','FSF','CFC'], {
        C:'minecraft:clay_ball', F:refractory, S:'#c:sandstone/blocks'
    })
    craft('blastbrick', 3, ['NFN','FMF','NFN'], {
        N:'#c:bricks/nether', F:refractory, M:'minecraft:magma_block'
    })
    // 四锭铁配一份洗净铁矿，砌炉后仍要持续供给选矿产品。
    let iron = input('#c:ingots/iron')
    mix('steel_charge', [iron,iron,iron,iron,input('minecraft:charcoal'),
        [input(ig + 'crushed_ore_hematite'),input(ig + 'crushed_ore_magnetite')]], charge, 4)
    let lot = []
    for (let i = 0; i < 9; i++) lot.push(input(charge))
    mix('compact_steel_charge', lot, bundle, 1)
    mix('unpack_steel_charge', [input(bundle)], charge, 9)
    put(ie + 'blastfurnace/steel', {
        type:ie + 'blast_furnace', input:input(charge), result:input('#c:ingots/steel'),
        slag:input('#c:slag'), time:960
    })
    put(ie + 'blastfurnace/steel_block', {
        type:ie + 'blast_furnace', input:input(bundle), result:input('#c:storage_blocks/steel'),
        slag:{basePredicate:input('#c:slag'),count:9}, time:7200
    })

    // 先留两份炉渣烧玻璃。余料可研磨作耐火黏土骨料，砌第一座炉仍可用燧石。
    put(ctc + 'grinding/slag_gravel', {
        type:'horsepowered:grinding', ingredient:input('#c:slag'),
        result:{id:ie + 'slag_gravel',count:1}, time:12
    })
    mix('fire_clay_from_slag_gravel', [
        input('minecraft:clay_ball'),input('#minecraft:sand'),input(ie + 'slag_gravel')
    ], ig + 'raw_fire_clay', 4)

    // 铜碎矿分流到玻璃窑。第一炉各给再构机和封装电路一块，电弧炉能直接熔渣。
    let copperOre = [input(ig + 'crushed_ore_cuprite'),input(ig + 'crushed_ore_copper')]
    let glass = ie + 'insulating_glass'
    put(ie + 'alloysmelter/insulating_glass', {
        type:ie + 'alloy', input0:{basePredicate:input(ie + 'slag_glass'),count:2},
        input1:copperOre, result:{id:glass,count:2}
    })
    put(ie + 'arcfurnace/insulating_glass', {
        type:ie + 'arc_furnace', input:{basePredicate:input('#c:slag'),count:4},
        additives:[copperOre], results:[{id:glass,count:4}], energy:51200, time:100
    })
    put('actuallyadditions:iron_casing', {
        type:'minecraft:crafting_shaped', category:'misc', pattern:['IPI','LGL','IPI'],
        key:{I:input('#c:plates/iron'),P:input('#immersiveengineering:treated_wood'),G:input(glass),
            L:input('malum:soul_stained_steel_plating')},
        result:{id:'actuallyadditions:iron_casing',count:1}
    })

    // 装配台的铁机械零件必须能用手工原配方获得。保留蓝图节省板材的优势。
    craft('workbench', 1, ['ISS','TGF'], {
        I:'#c:ingots/iron', S:'#immersiveengineering:treated_wood_slab',
        T:ie + 'craftingtable', G:part, F:ie + 'treated_fence'
    })
    craft('basic_engineering', 4, ['IWI','WBW','IWI'], {
        I:'#c:ingots/iron', W:'#immersiveengineering:treated_wood', B:refractory
    })
    craft('light_engineering', 4, ['IGI','WCW','IGI'], {
        I:'#c:sheetmetals/iron', G:part, W:copper, C:ie + 'basic_engineering'
    })
    craft('rs_engineering', 4, ['IRI','WCW','IRI'], {
        I:'#c:sheetmetals/iron', R:red, W:copper, C:relay
    }, true)
    craft('heavy_engineering', 3, ['SGS','RER','SGS'], {
        S:'#c:sheetmetals/steel', G:drive, R:relay, E:'#c:ingots/electrum'
    })
    // 一锭神圣金拆九粒。手工发电机和封装电路各留一粒。
    craft('dynamo', 1, ['RGR','ILI',' H '], {
        R:relay, G:part, I:'#c:ingots/iron', L:ie + 'coil_lv', H:'malum:hallowed_gold_nugget'
    })
    // 基础机械供电与线材可以手作。琥珀金板和首套钢模具均有手锤路线。
    put(ie + 'blueprint/component_electronic', {
        type:ie + 'blueprint', category:'components',
        inputs:[input('#immersiveengineering:treated_wood_slab'),input('#c:gems/quartz'),
            input(red),input('#c:wires/electrum'),input(copper)],
        result:{id:ie + 'component_electronic',count:1}
    })
    put(ctc + 'metalpress/electrum_contacts', {
        type:ie + 'metal_press', energy:3200, input:input('#c:plates/electrum'),
        mold:ie + 'mold_plate', result:{id:contact,count:2}
    })
    // 工业化后的高压和连续运行部件，核对用途后分别消耗触片、继电器或整机控制。
    craft('thermoelectric_generator', 1, ['IRI','ELE','EEE'], {
        I:'#c:ingots/steel', E:'#c:plates/constantan', L:ie + 'coil_lv', R:contact
    })
    craft('generator', 4, ['ICI','CGC','IRI'], {
        I:'#c:sheetmetals/steel', C:ie + 'coil_mv', G:drive, R:control
    })
    craft('capacitor_mv', 1, ['ERE','AWP',' K '], {
        E:'#c:ingots/electrum', R:acid, A:'#c:plates/nickel',
        W:ie + 'basic_engineering', P:'#c:plates/iron', K:contact
    })
    craft('capacitor_hv', 1, ['ERE','AWP',' K '], {
        E:'#c:ingots/aluminum', R:acid, A:'#c:plates/aluminum',
        W:ie + 'light_engineering', P:'#c:plates/hop_graphite', K:control
    })
    craft('drillhead_steel', 1, ['  S',' SS','BCG'], {
        S:'#c:ingots/steel', B:'#c:storage_blocks/steel', C:control, G:drive
    })
    // 高温与耐腐蚀工艺保留原有特种金属。两种工程块均有独立的控制成本。
    for (let spec of [['thermal','tungsten','minecraft:diamond'], ['chemical','hastelloy',ie + 'ingot_silver']]) {
        let id = ig + 'crafting/craft_' + spec[0] + '_engineering_block'
        put(id, {
            type:'minecraft:crafting_shaped', category:'misc', pattern:['SGS','CKC','SGS'],
            key:{S:input(ig + 'sheetmetal_block_' + spec[1]), G:input(ig + 'mechanical_component_' + spec[1]),
                 C:input(control), K:input(spec[2])},
            result:{id:ig + 'engineering_block_' + spec[1],count:4}
        })
    }
})
