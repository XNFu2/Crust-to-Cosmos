// 首飞与复飞的设备在地面即可制备。返航后分开处理月样、IG 浸出副产和锇锭。
ServerEvents.generateData('after_mods', event => {
    let ctc = 'crust_to_cosmos:'
    let ori = 'oritech:'
    let mek = 'mekanism:'
    let gen = 'mekanismgenerators:'
    let ae = 'ae2:'
    let ie = 'immersiveengineering:'
    let ig = 'immersivegeology:'
    let lunar = ctc + 'lunar_concentrate'
    let contact = ctc + 'osmium_contact'
    let manifold = ctc + 'cryogenic_manifold'
    let parallel = ctc + 'parallel_processor'
    let isotope = ctc + 'isotope_matrix'
    let frame = ctc + 'orbital_frame'
    let board = ctc + 'avionics_board'
    let seal = ctc + 'pressure_seal'
    let engine = ori + 'advanced_computing_engine'
    let wafer = ori + 'silicon_wafer'
    let steel = '#c:plates/steel'
    let osmium = '#c:ingots/osmium'
    let basic = mek + 'basic_control_circuit'
    let casing = mek + 'steel_casing'
    let tank = mek + 'basic_chemical_tank'
    let write = (id, data) => event.json(id.replace(':', ':recipe/'), data)
    let input = id => id.startsWith('#') ? {tag:id.substring(1)} : {item:id}
    let stack = (id, count) => ({id:id, count:count})
    let shape = (id, result, count, pattern, symbols, type) => {
        let key = {}
        for (let letter of Object.keys(symbols)) key[letter] = input(symbols[letter])
        write(id, {type:type || 'minecraft:crafting_shaped', category:'misc',
            pattern:pattern, key:key, result:stack(result, count)})
    }
    // The IE automatic workbench lays out the whole category at once. Keep its first row visible.
    let print = 'ctc_orbital'
    write(ctc + 'stellar/orbital_blueprint', {
        type:'minecraft:crafting_shaped', category:'misc', pattern:['TQR','DDD','PPP'],
        key:{T:input('#c:plates/titanium'), Q:input('minecraft:quartz'), R:input('#c:ingots/redstone_alloy'),
             D:input('#c:dyes/blue'), P:input('#c:paper')},
        result:{id:ie + 'blueprint', count:1, components:{'immersiveengineering:blueprint':print}}
    })
    let parts = (name, result, count, materials) => {
        write(ctc + 'blueprint/' + name, {
            type:ie + 'blueprint', category:print,
            inputs:materials.map(v => typeof v === 'string' ? input(v) : {basePredicate:input(v[0]), count:v[1]}),
            result:stack(result, count)
        })
    }
    let precision = (name, result, count, materials, fluid, energy) => {
        write(ctc + 'precision_assembly/' + name, {
            type:ctc + 'precision_assembly', blueprint:print,
            inputs:materials.map(v => ({basePredicate:input(v[0]), count:v[1]})),
            fluid_input:{fluid:ie + fluid, amount:500}, outputs:[stack(result, count)], energy:energy, time:200
        })
    }
    let forge = (id, result, count, materials, time) => write(id, {
        type:ori + 'atomic_forge', ingredients:materials.map(input), results:[stack(result, count)], time:time
    })
    let assemble = (name, result, count, materials) => write(ctc + 'stellar/' + name, {
        type:'extendedae:crystal_assembler',
        input_items:materials.map(v => typeof v === 'string' ? {ingredient:input(v)} : {ingredient:input(v[0]), amount:v[1]}),
        output:stack(result, count)
    })

    // 精确限定月面方块。普通离心副产石英，缺月样或需要矿浆时才值得消耗硫酸。
    for (let sample of ['moon_turf', 'moon_turf_dark', 'lunar_breccia']) {
        let rock = input('adv_rocketry:' + sample)
        write(ctc + 'stellar/centrifuge/' + sample, {
            type:ori + 'centrifuge', ingredients:[rock], time:160,
            results:[stack(lunar, 2), stack('minecraft:quartz', 1)]
        })
        write(ctc + 'stellar/acid/' + sample, {
            type:ori + 'centrifuge_fluid', ingredients:[rock], time:240,
            fluidInput:{amount:250, fluid:ori + 'still_sulfuric_acid'},
            fluidOutputs:[{amount:125, fluid:ori + 'still_mineral_slurry'}], results:[stack(lunar, 4)]
        })
    }
    parts('osmium_contact', contact, 8, [
        ig + 'compound_dust_osmium', osmium, [ctc + 'pressed_contact', 2],
        ie + 'dust_hop_graphite', ctc + 'electromechanical_relay'
    ])
    // 首台锻造器可用铸造合金及地面激光设备。首枚基础控制电路另留一片琥珀金触片。
    // 红石粉、锇锭和触片的锻造配方及后续灌注用量见 tools/industry/chemistry.py。
    shape(ori + 'crafting/atomicforge', ori + 'atomic_forge_block', 1, ['FDF','OLO','BAB'], {
        F:ori + 'flux_gate', D:ori + 'duratium_ingot', O:contact, L:lunar, B:frame, A:board
    })
    shape(mek + 'metallurgic_infuser', mek + 'metallurgic_infuser', 1, ['SFS','OCO','BFE'], {
        S:steel, F:'minecraft:furnace', O:contact, C:basic, B:frame, E:engine
    })
    shape(mek + 'steel_casing', casing, 2, ['SGS','OEO','SBS'], {
        S:steel, G:'#c:glass_blocks/cheap', O:osmium, E:engine, B:frame
    })
    parts('cryogenic_manifold', manifold, 4, [
        [mek + 'alloy_infused', 2], [seal, 2], frame, [ie + 'fluid_pipe', 2], contact, lunar
    ])
    shape(mek + 'chemical_tank/basic', tank, 2, ['SIS','OMO','SIS'], {
        S:steel, I:mek + 'alloy_infused', O:osmium, M:manifold
    })
    // 固液装配的原料与普通蓝图区分开来。断液时不会把预留强化合金、先进电子元件当成普通投入。
    precision('osmium_contacts', contact, 24, [
        [ig + 'compound_dust_osmium', 2], [osmium, 1], [ctc + 'pressed_contact', 3],
        [ie + 'dust_hop_graphite', 1], [ie + 'component_electronic_adv', 1]
    ], 'redstone_acid', 80000)
    precision('cryogenic_manifolds', manifold, 12, [
        [mek + 'alloy_reinforced', 3], [seal, 3], [frame, 2], [ie + 'fluid_pipe', 4], [contact, 2], [lunar, 1]
    ], 'phenolic_resin', 96000)
    precision('steel_casings', casing, 8, [
        [engine, 3], [contact, 2], [frame, 4], [steel, 12], [osmium, 6], ['#c:glass_blocks/cheap', 3]
    ], 'phenolic_resin', 96000)

    // 三种电路都要用上一级电路与相应的灌注合金。原子锻造节约一份合金，不倍增电路。
    let tiers = ['basic','advanced','elite','ultimate']
    let alloys = ['#mekanism:alloys/basic', mek + 'alloy_infused', mek + 'alloy_reinforced', mek + 'alloy_atomic']
    let boards = [null, manifold, ae + 'calculation_processor', parallel]
    for (let i = 1; i < tiers.length; i++) {
        let grade = tiers[i]
        let previous = mek + tiers[i - 1] + '_control_circuit'
        let result = mek + grade + '_control_circuit'
        shape(mek + 'control_circuit/' + grade, result, 1, [' A ','XCX'], {
            A:boards[i], C:previous, X:alloys[i]
        })
        forge(ori + 'atomicforge/compat/mekanism/' + grade + '_control_circuit',
            result, 1, [previous, alloys[i], boards[i]], 20 * i)
        // 原生单槽灌注只检查上一档电路和化学品，无法同时收取外部附件。
        write(mek + 'control_circuit/infused_' + grade, {
            type:mek + 'metallurgic_infusing', 'neoforge:conditions':[{type:'neoforge:false'}]
        })
    }
    let elite = mek + 'elite_control_circuit'
    let ultimate = mek + 'ultimate_control_circuit'
    let engineering = ae + 'engineering_processor'
    parts('parallel_processor', parallel, 4, [engine, elite, [engineering, 2], [wafer, 2], board, lunar])
    // 先用蓝图做首批，才能建水晶装配器。两批蓝图料另加并发处理器，产出相当于三批。
    assemble('parallel_processor', parallel, 12, [
        [engine, 2], [elite, 2], [engineering, 4], [wafer, 4], [board, 2], [lunar, 2], 'extendedae:concurrent_processor'
    ])

    // 同步改写直接升级与安装器。保留 mek_data 和原设备槽，以便工厂升级转移组件。
    let factories = {
        mekanism:{
            combining:'combiner', compressing:'osmium_compressor', crushing:'crusher', enriching:'enrichment_chamber',
            infusing:'metallurgic_infuser', injecting:'chemical_injection_chamber', purifying:'purification_chamber',
            sawing:'precision_sawmill', smelting:'energized_smelter'
        },
        mekmm:{
            centrifuging:'isotopic_centrifuge', crystallizing:'chemical_crystallizer', dissolving:'chemical_dissolution_chamber',
            lathing:'mekmm:cnc_lathe', liquifying:'nutritional_liquifier', oxidizing:'chemical_oxidizer',
            painting:'painting_machine', pigment_extracting:'pigment_extractor', planting:'mekmm:planting_station',
            pressing:'mekmm:presser', pressurised_reacting:'pressurized_reaction_chamber', recycling:'mekmm:recycler',
            replicating:'mekmm:replicator', rolling_mill:'mekmm:cnc_rolling_mill', stamping:'mekmm:cnc_stamper',
            washing:'chemical_washer'
        }
    }
    let factoryParts = [contact, manifold, parallel, isotope]
    let metals = [steel, osmium, '#c:ingots/gold', '#c:gems/diamond']
    for (let i = 0; i < tiers.length; i++) {
        let tier = tiers[i]
        let upgrade = (id, result, device, type) => shape(id, result, 1, ['ACA','IPX','ACA'], {
            A:alloys[i], C:mek + tier + '_control_circuit', I:metals[i], P:device, X:factoryParts[i]
        }, type)
        upgrade(mek + 'tier_installer/' + tier, mek + tier + '_tier_installer', '#minecraft:planks', 'minecraft:crafting_shaped')
        for (let mod of Object.keys(factories)) {
            for (let kind of Object.keys(factories[mod])) {
                let machine = factories[mod][kind]
                let previous = i === 0 ? (machine.includes(':') ? machine : mek + machine)
                    : mod + ':' + tiers[i - 1] + '_' + kind + '_factory'
                upgrade(mod + ':factory/' + tier + '/' + kind, mod + ':' + tier + '_' + kind + '_factory',
                    previous, mek + 'mek_data')
            }
        }
    }
    // 有稳定的触点与密封件供货后，集中装配减轻每台机器重复做升级的负担。
    parts('factory_speed', mek + 'upgrade_speed', 8, [
        ['#c:dusts/osmium', 4], [mek + 'alloy_infused', 8], [contact, 2], manifold, [ae + 'quartz_glass', 4]
    ])
    parts('factory_energy', mek + 'upgrade_energy', 8, [
        ['#c:dusts/gold', 4], [mek + 'alloy_infused', 8], [contact, 2], board, [ae + 'quartz_glass', 4]
    ])

    // 原控制器已吃反应堆壁。同步处理手工与装配两种墙体来源，避免重复覆盖地面策略。
    shape(ori + 'crafting/reactorplatingcrafting', ori + 'reactor_wall', 4, ['SPS','PMP','SNS'], {
        S:steel, P:'#oritech:plating', M:manifold, N:'#c:ingots/nickel'
    })
    write(ori + 'assembler/reactorplatingalt', {
        type:ori + 'assembler', time:160, results:[stack(ori + 'reactor_wall', 6)],
        ingredients:['#oritech:plating', steel, '#c:ingots/nickel', manifold].map(input)
    })
    // 基岩层钻机和钷消耗碰撞产物。保留原生粒子配方，移除电池搭配超导体的手合。
    write(ori + 'motor/overchargedcrystal', {
        type:'minecraft:crafting_shaped', 'neoforge:conditions':[{type:'neoforge:false'}]
    })
    shape(ori + 'crafting/deepdrill', ori + 'deep_drill_block', 1, ['DSD','MCM','FPF'], {
        D:ori + 'duratium_ingot', S:ori + 'overcharged_crystal', M:ori + 'motor',
        C:ori + 'heisenberg_compensator', F:frame, P:parallel
    })
    for (let grade of [5, 6, 7]) {
        let plate = [ori + 'adamant_ingot', ori + 'duratium_ingot', ori + 'prometheum_ingot'][grade - 5]
        let core = [engine, ori + 'dubios_container', ori + 'superconductor'][grade - 5]
        let part = [contact, parallel, isotope][grade - 5]
        shape(ori + 'crafting/core' + grade, ori + 'machine_core_' + grade, 2, ['MXM','UCU','MXM'], {
            M:plate, C:core, X:part, U:ori + 'machine_core_' + (grade - 1)
        })
    }

    // IG 氟石粉只属于 powders。分料给氢氟酸线和核废料压粒线，保留原回转与黄饼链。
    write(ctc + 'stellar/fluorite_dust', {
        type:mek + 'crushing', input:{item:ig + 'powder_fluorite', count:1}, output:stack(mek + 'dust_fluorite', 1)
    })
    // 氟石粉经富集能回到宝石。溶解室投产后每粒制酸量从 IG 的 125 提到 250 mB，块按九粒结算。
    for (let block of [false, true]) {
        let units = block ? 9 : 1
        write(mek + 'processing/uranium/hydrofluoric_acid' + (block ? '_from_block' : ''), {
            type:mek + 'dissolution',
            chemical_input:{amount:units, chemical:mek + 'sulfuric_acid'},
            item_input:{count:1, tag:block ? 'c:storage_blocks/fluorite' : 'c:gems/fluorite'},
            output:{amount:250 * units, id:mek + 'hydrofluoric_acid'}, per_tick_usage:true
        })
    }
    shape(mek + 'isotopic_centrifuge', mek + 'isotopic_centrifuge', 1, ['LPL','CTC','LML'], {
        L:'#c:ingots/lead', P:parallel, C:ultimate, T:tank, M:manifold
    }, mek + 'mek_data')
    shape(gen + 'fission_reactor/casing', gen + 'fission_reactor_casing', 8, ['LSL','MXM','LSL'], {
        L:'#c:ingots/lead', S:steel, M:manifold, X:casing
    })
    shape(gen + 'fission_reactor/control_rod_assembly', gen + 'control_rod_assembly', 1, ['LCL','SPS','SLS'], {
        L:'#c:ingots/lead', S:steel, P:parallel, C:elite
    })
    // 大型活化器同样能处理核废料。升级时沿用含高密度聚乙烯片的普通活化器。
    write('mekmm:large_solar_neutron_activator', {
        'neoforge:conditions':[{type:'neoforge:mod_loaded', modid:'mekanismgenerators'}],
        type:mek + 'mek_data', category:'misc', pattern:['SAS','BRB','TLT'],
        key:{
            S:input(gen + 'advanced_solar_generator'), A:input(mek + 'solar_neutron_activator'),
            B:input('#c:storage_blocks/steel'), R:input(mek + 'robit'),
            T:input('mekmm:ultimate_max_chemical_tank'), L:input(mek + 'laser')
        }, result:stack('mekmm:large_solar_neutron_activator', 1)
    })
    forge(ctc + 'stellar/isotope_matrix', isotope, 8,
        [wafer, mek + 'pellet_plutonium', mek + 'pellet_polonium'], 200)
    // MekMM 的空晶体反应会返还可继续分离的核废料。采气机在首批双球后解锁，保留这条回收用途。
    shape('mekmm:ambient_gas_collector', 'mekmm:ambient_gas_collector', 1, ['APA','TXT','OIO'], {
        A:mek + 'alloy_atomic', P:mek + 'ultimate_pressurized_tube', T:mek + 'ultimate_chemical_tank',
        X:casing, O:'#c:storage_blocks/osmium', I:isotope
    })
    shape(gen + 'reactor/controller', gen + 'fusion_reactor_controller', 1, ['CIC','FTF','FPF'], {
        C:ultimate, I:isotope, F:gen + 'fusion_reactor_frame', T:tank, P:parallel
    })

    // 基础 ME 网络和小订单只用地面航电。不碰 1k～16k 元件、样板或原地拆装配方。
    let glass = ae + 'quartz_glass'
    let calculation = ae + 'calculation_processor'
    let logic = ae + 'logic_processor'
    shape(ae + 'network/blocks/controller', ae + 'controller', 1, ['SFS','AEB','SFS'], {
        S:ae + 'smooth_sky_stone_block', F:ae + 'fluix_crystal', A:board, E:engineering, B:frame
    })
    shape(ae + 'network/crafting/cpu_crafting_unit', ae + 'crafting_unit', 1, ['SCS','WLW','SBS'], {
        S:steel, C:calculation, W:ae + 'fluix_glass_cable', L:logic, B:board
    })
    let growth = 'growthacceleratortiers:'
    for (let kind of ['directional', 'boosted']) {
        let id = growth + kind + '_growth_accelerator'
        let boosted = kind === 'boosted'
        shape(id, id, 1, ['SPS','GAG','NCX'], {
            S:ae + 'speed_card', P:ae + 'fluix_pearl', G:boosted ? '#c:gems/emerald' : '#c:gems/diamond',
            A:ae + 'growth_accelerator', N:'#c:ingots/netherite', C:ae + (boosted ? 'annihilation_core' : 'formation_core'),
            X:boosted ? parallel : engine
        })
    }
    // 高容量门槛放在元件上，使物品、流体、化学品、便携盘与合成存储升级都经过相同投入。
    let part16 = ae + 'cell_component_16k'
    let part64 = ae + 'cell_component_64k'
    let part256 = ae + 'cell_component_256k'
    let cell = ae + 'network/cells/item_storage_components_cell_'
    shape(cell + '64k_part', part64, 1, ['DCD','PGP','OPE'], {
        D:'#c:dusts/glowstone', C:calculation, P:part16, G:glass, O:contact, E:engine
    })
    shape(cell + '256k_part', part256, 1, ['DCD','PGP','MPX'], {
        D:'#c:dusts/sky_stone', C:calculation, P:part64, G:glass, M:manifold, X:parallel
    })
    shape('appmek:chemical_cell_housing', 'appmek:chemical_cell_housing', 2, ['GRG','SMS','OOO'], {
        G:glass, R:'#c:dusts/redstone', S:seal, M:manifold, O:osmium
    })
    // Applied Oritech 有独立的插件和核心。普通插件随航电开放，扩展版的两种安装方式都需要并行处理器。
    for (let kind of ['interface', 'pattern']) {
        let name = kind === 'interface' ? kind : 'pattern_provider'
        let addon = 'applied_oritech:me_' + name + '_addon'
        shape(addon, addon, 1, ['PBP','PMP','LGL'], {
            P:'#c:plates/plastic', B:board, M:ae + name, L:logic, G:'#oritech:plating'
        })
        for (let core of [false, true]) {
            let id = 'applied_oritech:me_extended_' + (core ? kind + '_core' : name + '_addon')
            write(id, {
                'neoforge:conditions':[{type:'neoforge:mod_loaded', modid:'extendedae'}],
                type:'minecraft:crafting_shaped', category:'misc', pattern:[' P ','AEB',' G '],
                key:{
                    P:input(parallel), A:input(core ? ori + 'machine_core_5' : '#oritech:plating'),
                    E:input('extendedae:ex_' + name),
                    B:input(board), G:input(logic)
                }, result:stack(id, 1)
            })
        }
    }
    let crystal = 'extendedae:crystal_assembler'
    shape(crystal, crystal, 1, ['PTB','LML','CKC'], {
        P:parallel, T:ae + 'crafting_terminal', B:board, L:logic, M:'extendedae:machine_frame',
        C:'#ae2:glass_cable', K:ae + 'sky_stone_tank'
    })
    // 保留每级三个下级元件的本金，批量优惠集中在跨线供料与处理器上。
    assemble('storage_64k', part64, 4, [
        [part16, 12], [glass, 4], [calculation, 2], [contact, 2], [engine, 2], [wafer, 4], parallel
    ])
    assemble('storage_256k', part256, 4, [
        [part64, 12], [glass, 4], [calculation, 2], [manifold, 2], [parallel, 2], [ae + 'sky_dust', 4], isotope
    ])
    shape('extendedae:assembler_matrix_frame', 'extendedae:assembler_matrix_frame', 2, ['QLQ','BMF','QPQ'], {
        Q:'#c:gems/quartz', L:'minecraft:lapis_lazuli', B:board, M:'extendedae:machine_frame', F:frame, P:parallel
    })
    let mega = 'megacells:'
    shape(mega + 'crafting/mega_crafting_unit', mega + 'mega_crafting_unit', 1, ['ULU','WAW','UPU'], {
        U:ae + 'crafting_unit', L:logic, W:ae + 'fluix_smart_cable', A:mega + 'accumulation_processor', P:parallel
    })
    shape(mega + 'cells/cell_component_1m', mega + 'cell_component_1m', 1, ['DAD','PGP','IPX'], {
        D:ae + 'sky_dust', A:mega + 'accumulation_processor', P:part256, G:ae + 'quartz_vibrant_glass',
        I:isotope, X:parallel
    })
    // AdvancedAE 会随 ExtendedAE 是否加载而选择另一份配方。保留两个互斥条件。
    for (let extended of [false, true]) {
        let condition = {type:'neoforge:mod_loaded', modid:'extendedae'}
        let materials = [ae + 'crafting_unit', ae + 'singularity', parallel, isotope]
        if (extended) materials.push('extendedae:concurrent_processor')
        else materials.push('advanced_ae:shattered_singularity', 'advanced_ae:shattered_singularity')
        write('advanced_ae:' + (extended ? 'eaequantumunit' : 'quantumunit'), {
            type:'minecraft:crafting_shapeless', category:'misc',
            'neoforge:conditions':[extended ? condition : {type:'neoforge:not', value:condition}],
            ingredients:materials.map(input), result:stack('advanced_ae:quantum_unit', 1)
        })
    }
})
