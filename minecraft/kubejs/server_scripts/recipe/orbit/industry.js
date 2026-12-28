// 第一套框架供车间，第二批才进发射场。旧厂能独立交付三种零件。
ServerEvents.generateData('after_mods', event => {
    let ctc = 'crust_to_cosmos:'
    let ie = 'immersiveengineering:'
    let ori = 'oritech:'
    let eio = 'enderio:'
    let control = ctc + 'industrial_control_unit'
    let relay = ctc + 'electromechanical_relay'
    let contact = ctc + 'pressed_contact'
    let circuit = ctc + 'sealed_circuit'
    let drive = ie + 'component_steel'
    let frame = ctc + 'orbital_frame'
    let board = ctc + 'avionics_board'
    let seal = ctc + 'pressure_seal'
    let ferricore = 'justdirethings:ferricore_ingot'
    let plastic = '#c:plates/plastic'
    let steel = '#c:plates/steel'
    let aluminum = '#c:plates/aluminum'
    let rod = '#c:rods/steel'
    let electrum = '#c:ingots/electrum'
    let motor = ori + 'motor'
    let processor = ori + 'processing_unit'
    let capacitor = eio + 'basic_capacitor'
    let chassis = eio + 'void_chassis'
    let resin = ie + 'phenolic_resin'
    let acid = ie + 'redstone_acid'
    let moon = ctc + 'lunar_concentrate'
    let write = (id, row) => event.json(id.replace(':', ':recipe/'), row)
    let input = id => id.startsWith('#') ? {tag:id.substring(1)} : {item:id}
    let sized = rows => rows.map(pair => ({basePredicate:input(pair[0]), count:pair[1]}))
    let shape = (id, product, pattern, symbols) => {
        let key = {}
        for (let symbol of Object.keys(symbols)) key[symbol] = input(symbols[symbol])
        write(id, {
            type:'minecraft:crafting_shaped', category:'misc', key:key, pattern:pattern,
            result:{id:product, count:1}
        })
    }
    let parts = (name, product, rows) => write(ctc + 'blueprint/' + name, {
        type:ie + 'blueprint', category:'components', inputs:sized(rows), result:{id:product, count:4}
    })
    let machine = (id, type, materials, product, count, ticks) => write(id, {
        type:ori + type, ingredients:materials.map(input), results:[{id:product, count:count}], time:ticks
    })
    let precision = (name, product, count, rows, fluid, amount, energy, time) => {
        write(ctc + 'precision_assembly/' + name, {
            type:ctc + 'precision_assembly', blueprint:'components', inputs:sized(rows),
            fluid_input:{fluid:fluid, amount:amount}, outputs:[{id:product, count:count}],
            energy:energy, time:time
        })
    }

    // 两台 Oritech 本体共四个马达。另放机芯三加一，不把首台装配器的产物写进启动配方。
    parts('orbital_frame', frame, [[steel,4], [aluminum,4], [drive,1], [control,1]])
    shape(ori + 'crafting/assembler', ori + 'assembler_block', ['WCW','MFM','SBS'], {
        W:'#c:wires/copper', C:'minecraft:crafter', M:motor, F:frame, S:steel, B:ie + 'basic_engineering'
    })
    shape(ori + 'crafting/centrifugealt', ori + 'centrifuge_block', ['GGG','MFM','IRI'], {
        G:'minecraft:glass_bottle', M:motor, F:frame, I:'#c:plates/iron', R:relay
    })
    // 复建时用已有的导电合金、处理单元和外壳，省下一台马达。
    for (let row of [['assembleralt','assembler_block','minecraft:crafter'], ['centrifuge','centrifuge_block','minecraft:glass_bottle']]) {
        shape(ori + 'crafting/' + row[0], ori + row[1], ['GXG','MFP',' A '], {
            G:eio + 'conductive_alloy_ingot', X:row[2], M:motor, F:frame, P:processor, A:'#oritech:plating'
        })
    }
    // 原版擦除机器数据的往返配方保留。两台机器的首个电容仍可在工作台制作。
    shape(eio + 'alloy_smelter', eio + 'alloy_smelter', ['SBS','FVF','ICI'], {
        S:steel, B:frame, F:'minecraft:furnace', V:chassis, I:'#c:plates/iron', C:circuit
    })
    shape(eio + 'sag_mill', eio + 'sag_mill', ['SBS','FVF','PCP'], {
        S:steel, B:frame, F:'minecraft:flint', V:chassis, P:'minecraft:piston', C:circuit
    })
    // More Red 的两种锭配方按大熔炉是否安装互斥。两者和 Oritech 铸造都会绕过合金炉。
    // 保留红合金公共标签，EIO 锭仍供 More Red 布线。导电合金允许两家生产。
    for (let row of [
        [ori + 'foundry/alloy/compat/enderio/redstonealloy', ori + 'foundry'],
        ['morered:red_alloy_ingot', 'minecraft:crafting_shapeless'],
        ['morered:red_alloy_ingot_from_jumbo_smelting', 'jumbofurnace:jumbo_smelting']
    ]) {
        write(row[0], {type:row[1], 'neoforge:conditions':[{type:'neoforge:false'}]})
    }
    write(ctc + 'alloy_smelting/bonded_capacitors', {
        type:eio + 'alloy_smelting', energy:9600, experience:0,
        inputs:[{item:eio + 'conductive_alloy_ingot', count:2}, {tag:'c:dusts/grains_of_infinity', count:1},
            {item:contact, count:1}], output:{id:capacitor, count:4}
    })
    // 未装流体附加组件时走干式离心。焦炭粉先经 IE 挤压，换取八股连续纤维。
    machine(ori + 'centrifuge/compat/immersiveengineering/carbon_fibre_strands', 'centrifuge',
        [ie + 'dust_hop_graphite'], ori + 'carbon_fibre_strands', 8, 160)
    machine(ori + 'assembler/processingunit', 'assembler',
        [plastic, '#c:carbon_fibre', electrum, '#c:ingots/redstone_alloy'], processor, 1, 96)
    // 初级凝胶产物分流至复建马达和车间太阳能板。每条装配配方只用四槽。
    machine(ori + 'assembler/motor', 'assembler',
        [ferricore, eio + 'conductive_alloy_ingot', ori + 'magnetic_coil', steel], motor, 4, 96)
    machine(ctc + 'assembler/ferricore_solar_panels', 'assembler',
        [ferricore, 'justdirethings:coal_t1', '#c:silicon', ori + 'machine_core_1'],
        'justdynathings:ferricore_solar_panel', 6, 160)

    parts('avionics_board', board, [[processor,2], [capacitor,2], [contact,2], [control,1]])
    // 手工软管先取两根装瓶，四个密封件刚好启动电解机和化学反应器。三叠原料一起送上带。
    write(ctc + 'bottling/pressure_seal', {
        type:ie + 'bottling_machine', fluid:{tag:'c:phenolic_resin', amount:250},
        inputs:sized([[ferricore,1], [plastic,2], [ctc + 'reinforced_hose',2]]), results:[{id:seal, count:4}]
    })

    // 高速装配线仍装元件蓝图。用树脂封装复购件，用红石酸蚀刻航电板。
    // 首座装配线用工作台做 9 块。再备 18 个马达和 18 个普通装瓶的密封件，
    // 可给冲压中心、高压设施和蓄电站批产 72 块，不依赖待建的高压设施。
    precision('heavy_engineering', ie + 'heavy_engineering', 4, [
        ['#c:sheetmetals/steel',4], [drive,2], [relay,1], [electrum,1], [motor,1], [seal,1]
    ], resin, 250, 32000, 128)
    precision('control_units', control, 6, [
        [relay,3], [drive,3], [circuit,3], [contact,3], ['immersivegeology:refractory_brick',3], [processor,1]
    ], resin, 500, 48000, 160)
    precision('orbital_frames', frame, 8, [
        [steel,6], [aluminum,6], [drive,2], [control,1]
    ], resin, 250, 40000, 160)
    precision('avionics_boards', board, 8, [
        [processor,3], [capacitor,3], [contact,3], [control,1]
    ], acid, 500, 64000, 160)
    // 联合厂的 51 个不锈钢工程块另有独立订单。处理器来自地面装配器，航电板可在本机批产。
    precision('stainless_engineering', 'immersivegeology:engineering_block_stainless_steel', 4, [
        ['#c:ingots/aluminum',6], [control,2], [ie + 'component_electronic_adv',3],
        [ie + 'circuit_board',2], [board,1], [processor,1]
    ], acid, 500, 64000, 200)

    // 返航余样的去处。不同液体与原料组合避免普通配方误吞返程专料，仍保留地面量产路线。
    precision('lunar_avionics', board, 12, [
        [moon,1], [processor,3], [capacitor,3], [control,1], [eio + 'conductive_alloy_ingot',2]
    ], resin, 500, 80000, 200)
    precision('lunar_seals', seal, 12, [
        [moon,1], [ferricore,2], [plastic,3], [rod,4]
    ], resin, 500, 48000, 160)
})
