// 地面工业。使用原配方 ID 改写，避免留下另一条同名低成本合成。
// 后续章节只在边界配置中依赖本章成品，地面工艺没有返航材料前置。
ServerEvents.generateData('after_mods', event => {
    let ie = 'immersiveengineering:'
    let ig = 'immersivegeology:'
    let ip = 'immersivepetroleum:'
    let it = 'immersivetechnology:'
    let ctc = 'crust_to_cosmos:'
    let relay = ctc + 'electromechanical_relay'
    let controller = ctc + 'industrial_control_unit'
    let contact = ctc + 'pressed_contact'
    let copperWire = '#c:wires/copper'
    let steel = '#c:plates/steel'
    let iron = '#c:plates/iron'
    let insulator = ig + 'refractory_brick'
    let motor = ie + 'component_iron'
    let drive = ie + 'component_steel'
    let electronic = ie + 'component_electronic'
    let sealed = ctc + 'sealed_circuit'
    let belt = ie + 'conveyor_basic'
    let redstone = '#c:dusts/redstone'
    let treated = '#immersiveengineering:treated_wood'
    let input = id => id.startsWith('#') ? { tag: id.substring(1) } : { item: id }
    let write = (id, json) => event.json(id.replace(':', ':recipe/'), json)
    let shape = (id, result, count, pattern, symbols) => {
        let key = {}
        for (let symbol of Object.keys(symbols)) key[symbol] = input(symbols[symbol])
        write(id, {
            type: 'minecraft:crafting_shaped', category: 'misc', pattern: pattern,
            key: key, result: { id: result, count: count }
        })
    }
    let parts = (name, result, count, ingredients) => {
        let inputs = ingredients.map(i => typeof i === 'string' ? input(i) : {basePredicate: input(i[0]), count: i[1]})
        write(ctc + 'blueprint/' + name, {
            type: ie + 'blueprint', category: 'components', inputs: inputs,
            result: { id: result, count: count }
        })
    }

    // 一次布线能做 4 个继电器。主线不需要石油、钻石、后期塑料或电路板。
    shape(ctc + 'crafting/relay', relay, 4, [' W ', 'IRI', ' W '], {W:copperWire, I:iron, R:redstone})
    parts('relay_batch', relay, 8, [[copperWire, 3], [iron, 3], redstone, ip + 'paraffin_wax'])
    // 电工能卖电子元件，工程师小屋也可能供应外壳和晶体。两种灌注金属都在封装时消耗。
    parts('sealed_circuit', sealed, 1, [
        electronic, ie + 'insulating_glass', 'actuallyadditions:restonia_crystal',
        'malum:hallowed_gold_nugget', 'malum:soul_stained_steel_nugget'
    ])
    parts('industrial_control_unit', controller, 1, [relay, drive, sealed, contact, insulator])
    // 一批三套装置共用绝缘材料和触片。石化线只增加批量收益。
    parts('insulated_control_units', controller, 3, [
        [relay, 2], [drive, 2], [sealed, 2], [contact, 2], [insulator, 2], ip + 'paraffin_wax'
    ])

    // 循环的低价短管保持可用。皮带负责拾取掉落物、冲压与传送，管道负责厂内干线。
    let pipe = 'pipez:'
    shape(pipe + 'item_pipe', pipe + 'item_pipe', 16, ['III', 'BRB', 'III'], {I:iron, B:belt, R:redstone})
    shape(pipe + 'basic_upgrade', pipe + 'basic_upgrade', 2, [' W ', 'IRI', ' W '], {
        W:'#c:nuggets/gold', I:iron, R:relay
    })
    // 机电继电器用于独立的自动分流工位。
    for (let pair of [['sorter', belt], ['fluid_sorter', ie + 'fluid_pipe']]) {
        shape(ie + 'crafting/' + pair[0], ie + pair[0], 2, [' R ', 'PCP', ' B '], {
            R:relay, P:pair[1], C:motor, B:ie + 'basic_engineering'
        })
    }

    // Tom 的第一套终端只依赖地面材料。更高档无线终端仍需原有升级。
    let tom = 'toms_storage:'
    shape(tom + 'inventory_connector', tom + 'inventory_connector', 1, ['WMW', 'CRC', 'WIW'], {
        W:treated, M:motor, C:'#c:chests', R:relay, I:iron
    })
    shape(tom + 'storage_terminal', tom + 'storage_terminal', 1, ['WRW', 'CGC', 'WIW'], {
        W:treated, R:relay, C:'#c:chests', G:'#c:glass_blocks/colorless', I:copperWire
    })
    shape(tom + 'crafting_terminal', tom + 'crafting_terminal', 1, ['ECE',' T ','WMW'], {
        E:electronic, C:'minecraft:crafting_table', T:tom + 'storage_terminal', W:copperWire, M:motor
    })

    // RFTools 保留控制、供电和实用设备。
    shape('rftoolsbase:machine_frame', 'rftoolsbase:machine_frame', 2, ['IGI','MRM','IGI'], {
        I:iron, G:'#c:dyes/blue', M:motor, R:relay
    })
    shape('actuallyadditions:atomic_reconstructor', 'actuallyadditions:atomic_reconstructor', 1,
        ['IRI', 'WCW', 'IMI'], {I:iron, R:relay, W:copperWire, C:'actuallyadditions:iron_casing', M:motor})

    // 工程设备复用金属与电控，避免以原油副产作石油勘探自身的前置。
    shape(ip + 'seismic_survey_tool', ip + 'seismic_survey', 1, ['SBH','RBR','MLM'], {
        S:ie + 'steel_scaffolding_standard', B:ie + 'gunpart_barrel', H:ie + 'gunpart_hammer',
        R:relay, M:motor, L:ie + 'light_engineering'
    })
    shape(ip + 'auto_lubricator', ip + 'auto_lubricator', 2, [' G ', 'GRG', 'WPW'], {
        G:'#c:glass_blocks', R:relay, W:treated, P:ie + 'fluid_pipe'
    })
    shape(ip + 'gas_generator', ip + 'gas_generator', 1, ['ISI','GBC','ISI'], {
        I:iron, S:steel, G:ie + 'generator', B:ie + 'capacitor_lv', C:controller
    })
    // 早期流体阀不再反向要求塑料电路板；高压控制留给主线末端。
    for (let pair of [['valve_fluid', ie + 'fluid_pipe'], ['valve_limiter', belt], ['valve_load', ie + 'connector_hv']]) {
        let power = pair[0] === 'valve_load'
        shape(it + 'crafting/' + pair[0], it + pair[0], 2, ['LRL','PMP','LBL'], {
            L:power ? steel : iron, R:ie + 'connector_redstone', P:pair[1],
            M:power ? drive : motor, B:power ? controller : relay
        })
    }
    shape(it + 'crafting/advanced_coke_oven_baseheater', it + 'advanced_coke_oven_baseheater', 1,
        ['SIS','HRH','SIS'], {S:'#c:sheetmetals/iron', I:insulator, H:ie + 'furnace_heater', R:relay})

    // IG 原有两份对称配方都改，避免另一方向绕过电控；保留原先进电子元件。
    for (let suffix of ['', '_2']) {
        shape(ig + 'crafting/craft_computational_engineering' + suffix,
            ig + 'engineering_block_stainless_steel', 2,
            suffix === '' ? ['AEA','CBC','AEA'] : ['ACA','EBE','ACA'], {
                A:'#c:ingots/aluminum', E:controller, C:ie + 'component_electronic_adv', B:ie + 'circuit_board'
            })
    }
    // 只给镍铬合金补兼容输入，避免全局合并两套铬标签导致循环引用。
    write(ctc + 'arc_furnace/nichrome_from_chromium', {
        type: ie + 'arc_furnace', input: {basePredicate:{tag:'c:ingots/nickel'}, count:4},
        additives:[{tag:'c:ingots/chromium'}], results:[{basePredicate:{tag:'c:ingots/nichrome'}, count:5}],
        energy:307200, time:600
    })
})
