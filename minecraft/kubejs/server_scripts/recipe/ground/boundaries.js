// 第一阶段的出口。保留本章可独立完成的生产线，把后续设备的普通合成入口接到地面工厂。
// 复用原配方 ID，机器拆装、改色、擦除数据等往返配方保持原状。
ServerEvents.generateData('after_mods', event => {
    let control = 'crust_to_cosmos:industrial_control_unit'
    let relay = 'crust_to_cosmos:electromechanical_relay'
    let base = 'immersiveengineering:basic_engineering'
    let steel = '#c:plates/steel'
    let iron = '#c:plates/iron'
    let redstone = '#c:dusts/redstone'
    let shape = (mod, path, item, n, pattern, symbols) => {
        let key = {}
        for (let name of Object.keys(symbols)) {
            let v = symbols[name]
            key[name] = typeof v !== 'string' ? v : v.startsWith('#') ? {tag:v.substring(1)} : {item:v}
        }
        let recipe = {
            type:'minecraft:crafting_shaped', category:'misc', key:key, pattern:pattern,
            result:{id:mod + ':' + item, count:n}
        }
        event.json(mod + ':recipe/' + path, recipe)
    }
    // 物品干线和基础升级可以在第一阶段制作。高流量、跨介质运输在控制单元之后。
    shape('pipez','improved_upgrade','improved_upgrade',2,['GRG','BCB','GRG'],{
        G:'#c:ingots/gold', R:redstone, B:'pipez:basic_upgrade', C:control
    })
    for (let name of ['energy_pipe','fluid_pipe']) {
        shape('pipez', name, name, 16, ['SSS','PCP','SSS'], {
            S:steel, C:control, P:name === 'fluid_pipe' ? 'immersiveengineering:fluid_pipe' : 'immersiveengineering:wirecoil_electrum'
        })
    }
    shape('fluxnetworks','flux_core','flux_core',4,['FOF','ECE','FOF'],{
        F:'fluxnetworks:flux_dust', O:'minecraft:obsidian', E:'minecraft:ender_eye', C:control
    })
    for (let variant of ['storage_controller','framed_storage_controller']) {
        shape('functionalstorage',variant,variant,1,['IRI','DCD','IRI'],{
            I:variant === 'storage_controller' ? '#c:stones' : '#c:nuggets/iron',
            R:'minecraft:comparator', C:control, D:{type:'functionalstorage:tag_without_component',tag:'functionalstorage:drawer'}
        })
    }
    shape('ae2','network/blocks/inscribers','inscriber',1,['IPI','WCI','IPI'],{
        I:steel, P:'minecraft:piston', W:'#c:ingots/copper', C:control
    })
    shape('justdirethings','gooblock_tier1','gooblock_tier1',4,['CSC','FUF','CDC'],{
        C:'minecraft:clay_ball', S:'minecraft:sugar', D:'minecraft:dirt', F:'minecraft:rotten_flesh', U:control
    })
    shape('enderio','void_chassis','void_chassis',2,['IGI','BCB','IGI'],{
        I:iron, G:'#c:dusts/grains_of_infinity', B:base, C:control
    })
    // 早期机芯不能用铜、铁的替代合成越过首件。原始马达也受控，装配器自身不参与启动。
    shape('oritech','crafting/core1','machine_core_1',4,['WRW','BCB','WRW'],{
        W:'#immersiveengineering:treated_wood', R:relay, B:base, C:control
    })
    for (let tier of [2,3]) {
        for (let alt of ['', 'alt']) {
            let metal = tier === 2 ? (alt ? 'iron' : 'copper') : (alt ? 'nickel' : 'steel')
            shape('oritech','crafting/core' + tier + alt,'machine_core_' + tier,2,['MGM','UCU','MGM'],{
                M:'#c:ingots/' + metal, G:tier === 2 ? '#c:gems/lapis' : redstone, C:control,
                U:'oritech:machine_core_' + (tier - 1)
            })
        }
    }
    shape('oritech','crafting/core4','machine_core_4',2,['MGM','UCU','MGM'],{
        M:'#oritech:plating', G:'oritech:enderic_compound', U:'oritech:machine_core_3', C:control
    })
    shape('oritech','motor/motorcraft','motor',4,['SWS','NCN','SWS'],{
        S:steel, W:'oritech:magnetic_coil', N:'#c:ingots/nickel', C:control
    })
    // 月面取样后的原子锻造、机壳、灌注机与电路由后续工业配方统一处理。
})
