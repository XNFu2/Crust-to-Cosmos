// 仅覆盖附属的原 ID。地面公用件不反向依赖油田、AE、EIO 或 Oritech。
ServerEvents.generateData('after_mods', event => {
    let ie = 'immersiveengineering:'
    let ip = 'immersivepetroleum:'
    let it = 'immersivetechnology:'
    let im = 'immersive_mechanical:'
    let ic = 'immersiveconvergence:'
    let wire = 'more_immersive_wires:'
    let relay = 'crust_to_cosmos:electromechanical_relay'
    let contact = 'crust_to_cosmos:pressed_contact'
    let control = 'crust_to_cosmos:industrial_control_unit'
    let drive = ie + 'component_steel'
    let steel = '#c:plates/steel'
    let stainless = '#c:plates/stainless_steel'
    let core = 'oritech:machine_core_2'
    let motor = 'oritech:motor'
    let chassis = 'enderio:void_chassis'
    let refractory = 'immersivegeology:refractory_brick'
    let engineering = it + 'technology_engineering'
    let write = (id, data) => event.json(id.replace(':', ':recipe/'), data)
    let shape = (id, count, pattern, symbols, conditions) => {
        let key = {}
        for (let symbol of Object.keys(symbols)) {
            let name = symbols[symbol]
            key[symbol] = name.startsWith('#') ? {tag:name.substring(1)} : {item:name}
        }
        let data = {
            type:'minecraft:crafting_shaped', category:'misc', pattern:pattern, key:key,
            result:{id:id.replace(':crafting/', ':'), count:count}
        }
        if (conditions) data['neoforge:conditions'] = conditions
        write(id, data)
    }
    let present = mod => [{type:'neoforge:mod_loaded', modid:mod}]
    let enabled = [{type:'immersiveconvergence:ie_enabled'}]

    // 热工。一个控制单元带四个技术工程块，保留燃气与蒸汽机组的规模差。
    shape(it + 'crafting/technology_engineering', 4, ['PSP','KCK','PSP'], {
        P:'#c:sheetmetals/copper', S:drive, K:contact, C:control
    }, enabled)
    shape(it + 'crafting/reinforced_coke_brick', 4, ['BPB','PFP','BPB'], {
        B:'#immersivetechnology:coke_brick', P:steel, F:refractory
    }, enabled)
    // 两种不锈钢共用标签，保留 IG 的首炉、电弧回收及后续板材加工。
    write(it + 'arcfurnace/alloy_stainless_steel', {
        type:ie + 'arc_furnace', 'neoforge:conditions':[{type:'neoforge:false'}]
    })
    // IT 的酸使用独立流体标签。保留其自身粗硝酸盐工艺，不把廉价酸并入 IG。
    write(it + 'mixer/sulfuric_acid', {
        type:ie + 'mixer', energy:12800, fluid:{amount:1000, tag:'minecraft:water'},
        inputs:[{basePredicate:{tag:'c:dusts/sulfur'}, count:4}],
        result:{amount:1000, id:it + 'sulfuric_acid'}
    })
    // 一批盐浆的 3000 mB 氢只能支持四次点火，尾气合计供一次蒸馏水换热。
    write(it + 'gas_turbine/hydrogen', {
        type:it + 'gas_turbine', inputAmount:750, inputTag:it + 'hydrogen',
        output:{amount:250, id:it + 'flue_gas'}, time:10
    })
    // 物品和流体销毁器需先接入对应阀。保留用于排空副产物的地面路径。
    for (let row of [['item','valve_limiter','#c:chests'], ['fluid','valve_fluid',ie + 'fluid_pump'],
        ['energy','valve_load',ie + 'coil_hv']]) {
        shape(it + 'crafting/trash_' + row[0], 1, ['PVP','PBP',' S '], {
            P:'#c:plates/iron', V:it + row[1], B:row[2], S:'#c:sheetmetals/iron'
        })
    }
    // 太阳能集热板和核工程专件后移；热交换器、蒸馏器和燃烧锅炉不需要它们。
    shape(it + 'crafting/solar_panel', 4, ['GTG','DCD','GTG'], {
        G:'#c:glass_panes/colorless', T:engineering, D:'#c:dusts/coal_coke', C:core
    }, enabled)
    shape(it + 'crafting/nuclear_engineering', 4, ['PTP','UCU','PTP'], {
        P:stainless, T:engineering, U:'#c:ingots/uranium', C:chassis
    })
    shape(it + 'crafting/reactor_cladding', 1, ['PPP','PFP','PPP'], {P:stainless, F:refractory})
    shape(it + 'crafting/fuel_element', 1, ['UMU','UKU','UMU'], {
        U:it + 'pellet_uranium', M:'#c:plates/magnox', K:contact
    })

    // 收敛的敞口桶是冷却塔用料；钢桶保留密封和耐热的材料差异。沿用可选注册条件。
    for (let grade of ['open','steel']) {
        let open = grade === 'open'
        let id = ic + 'barrel_' + grade
        let parts = {
            S:'#immersiveconvergence:slab/sheetmetal_' + (open ? 'iron' : 'steel'),
            B:'#immersiveconvergence:sheetmetal/' + (open ? 'iron' : 'steel'),
            P:ie + 'fluid_pipe'
        }
        if (!open) parts.F = refractory
        shape(id, 1, open ? ['S S','B B','BPB'] : ['SSS','BFB','BPB'], parts,
            [{type:'immersiveconvergence:ie_enabled'}, {type:'neoforge:item_exists', item:id}])
    }

    // 炼化。每批原油 60 mB，润滑油 10 mB 和加氢石蜡产量不变。脱硫优于直接燃烧。
    write(ip + 'distillationtower/oil', {
        type:ip + 'distillation', energy:2048, time:2, input:{amount:60, tag:'c:crude_oil'},
        results:[{amount:15,id:ip + 'naphtha'}, {amount:15,id:ip + 'kerosene'},
            {amount:20,id:ip + 'diesel_sulfur'}, {amount:10,id:ip + 'lubricant'}],
        byproducts:[{chance:0.07,output:{id:ip + 'bitumen'}}]
    })
    write(ip + 'fuels/diesel_sulfur', {type:ie + 'generator_fuel', burnTime:160, fluidTag:'c:diesel_sulfur'})
    write(ip + 'hydrotreater/sulfur_recovery', {
        type:ip + 'hydrotreater', energy:32000, time:100, input:{amount:1000,tag:'c:diesel_sulfur'},
        secondary_input:{amount:500,tag:'minecraft:water'}, result:{amount:1000,id:ip + 'diesel'},
        secondary_result:{output:{count:2,id:ie + 'dust_sulfur'}}
    })
    shape(ip + 'flarestack', 1, ['IFI','CAC','VPR'], {
        I:steel, F:'minecraft:flint_and_steel', C:drive, A:ie + 'fluid_placer',
        V:it + 'valve_fluid', P:ie + 'fluid_pipe', R:relay
    })
    shape(ip + 'speedboat', 1, ['RME','PPP'], {
        R:relay, M:drive, E:ie + 'light_engineering', P:'#immersiveengineering:treated_wood'
    })

    // 机械扩展。高压电容和连接器先有实际用途，再升级到超高压。
    shape(im + 'large_battery_core', 1, ['PHP','HCH','PHP'], {
        P:'#c:sheetmetals/steel', H:ie + 'capacitor_hv', C:chassis
    })
    shape(im + 'coil_nichrome', 1, ['WWW','WCW','WWW'], {
        W:im + 'nichrome_wire_coil', C:core
    })
    shape(im + 'ehv_wire_coil', 4, [' W ','WCW',' W '], {
        W:im + 'aluminum_conductor_steel_reinforced', C:ie + 'wirecoil_steel'
    })
    for (let suffix of ['', '_relay']) {
        shape(im + 'connector_ehv' + suffix, 2, [' P ','GCG','HKH'], {
            P:steel, G:ie + 'insulating_glass', C:core,
            H:ie + 'connector_hv' + suffix, K:contact
        })
    }
    shape(im + 'turret_laser', 1, [' F ','MED','ABC'], {
        F:ie + 'toolupgrade_railgun_scope', M:motor, E:ie + 'tesla_coil', D:ie + 'component_electronic_adv',
        A:ie + 'capacitor_hv', B:ie + 'turntable', C:ie + 'rs_engineering'
    })

    // 两套 ME 架空线均消耗实际线缆。端点要求网络处理器，中继只负责延长距离。
    let ae = 'ae2:'
    let me = 'immeng:'
    for (let dense of [false, true]) {
        let prefix = dense ? 'ae_dense_' : 'ae_'
        let cable = dense ? '#ae2:covered_dense_cable' : '#ae2:glass_cable'
        let crystal = dense ? ae + 'fluix_block' : '#c:gems/fluix'
        let substrate = dense ? ae + 'sky_stone_block' : 'minecraft:deepslate'
        let processor = dense ? ae + 'engineering_processor' : ae + 'logic_processor'
        shape(wire + prefix + 'coil', 4, ['WCW','CSC','WCW'], {
            W:'#c:wires/aluminum', C:cable, S:'#c:rods/steel'
        }, present('ae2'))
        shape(wire + prefix + 'connector', 4, [' F ','BPB','BCB'], {
            F:crystal, B:substrate, P:processor, C:cable
        }, present('ae2'))
        shape(wire + prefix + 'relay', 8, [' F ','BKB'], {
            F:crystal, B:substrate, K:contact
        }, present('ae2'))
        shape(me + 'wirecoil_me' + (dense ? '_dense' : ''), 4, [' C ','CKC',' C '], {
            C:ae + (dense ? 'fluix_covered_dense_cable' : 'fluix_glass_cable'), K:contact
        })
    }
    shape(me + 'connector_me', 4, [' K ','FPF','FCF'], {
        K:contact, F:ae + 'fluix_block', P:ae + 'logic_processor', C:ae + 'fluix_glass_cable'
    })
    shape(me + 'connector_me_relay', 8, [' K ','FCF'], {
        K:contact, F:ae + 'fluix_block', C:ae + 'fluix_crystal'
    })
    let id = 'integrateddynamics:'
    shape(wire + 'id_connector', 4, [' M ','BCB','BWB'], {
        M:id + 'crystalized_menril_chunk', B:id + 'menril_wood', C:chassis, W:id + 'cable'
    }, present('integrateddynamics'))
    shape(wire + 'id_relay', 8, [' M ','BKB'], {
        M:id + 'crystalized_menril_chunk', B:id + 'menril_wood', K:contact
    }, present('integrateddynamics'))
})
