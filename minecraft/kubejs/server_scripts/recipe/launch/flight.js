// Advanced Rocketry: Beyond 1.3.2。首航、补飞和地面救援只用地面产物。
// 原有配方按 ID 覆盖。保留 AR 晶圆路线、跟踪电路、轧片和便携压力罐。
ServerEvents.generateData('after_mods', event => {
    let ar = 'adv_rocketry:'
    let ctc = 'crust_to_cosmos:'
    let ie = 'immersiveengineering:'
    let frame = ctc + 'orbital_frame'
    let board = ctc + 'avionics_board'
    let seal = ctc + 'pressure_seal'
    let casing = ar + 'block_structure_block'
    let motor = ar + 'block_motor_block'
    let panel = ar + 'user_interface'
    let tank = ar + 'fuel_tank'
    let servo = ctc + 'servo_actuator'
    let hose = ctc + 'reinforced_hose'
    let gyro = ctc + 'inertial_unit'
    let steel = '#c:plates/steel'
    let titanium = '#c:plates/titanium'
    let wool = '#minecraft:wool'
    let input = id => id.startsWith('#') ? {tag:id.substring(1)} : {item:id}
    let write = (id, recipe) => event.json(id.replace(':', ':recipe/'), recipe)
    let shape = (path, result, count, pattern, symbols) => {
        let key = {}
        for (let symbol of Object.keys(symbols)) key[symbol] = input(symbols[symbol])
        write(ar + 'legacy/' + path, {
            type:'minecraft:crafting_shaped', category:'misc', pattern:pattern, key:key,
            result:{id:ar + result, count:count}
        })
    }
    let assemble = (id, result, count, ticks, energy, parts) => {
        write(id, {
            type:ar + 'processing', machine:'precision_assembler', ticks:ticks, energy:energy,
            inputs:parts.map(pair => {
                let ingredient = input(pair[0])
                ingredient.count = pair[1]
                return ingredient
            }),
            outputs:[{id:result.indexOf(':') < 0 ? ar + result : result, count:count}]
        })
    }

    // 四台控制器可以并行备料。轧机启动不要求薄片，装配机启动不要求跟踪电路。
    shape('precisionassemblingmachine', 'precision_assembler', 1, ['FIF','ACA','FDF'], {
        F:frame, I:panel, A:board, C:casing, D:ie + 'component_steel'
    })
    shape('rollingmachine', 'rolling_machine', 1, ['FIF','RCR','FMF'], {
        F:frame, I:panel, R:'#c:gears/steel', C:casing, M:motor
    })
    shape('electrolyser', 'electrolyzer', 1, ['PIP','ACA','FWF'], {
        P:seal, I:panel, A:board, C:casing, F:frame, W:ar + 'copper_coil'
    })
    shape('chemicalreactor', 'chemical_reactor', 1, ['PIP','ACA','FMF'], {
        P:seal, I:panel, A:board, C:casing, F:frame, M:motor
    })

    // 以 AE / EIO 的硅装配整板，免去开荒晶体生长。整板须再加工成两枚跟踪电路。
    assemble(ctc + 'launch/silicon_board', 'basic_circuit_plate', 2, 400, 160, [
        ['#c:silicon', 2], ['#c:plates/gold', 2], ['#c:dusts/redstone', 2], [board, 2]
    ])
    // 分总成在普通工作台能独立试制，首套不要求精密装配机、轧机和火箭返料。
    let part = (id, amount, pattern, symbols) => {
        let key = {}
        for (let symbol of Object.keys(symbols)) key[symbol] = input(symbols[symbol])
        write(ctc + 'launch/' + id.substring(ctc.length), {
            type:'minecraft:crafting_shaped', category:'misc', pattern:pattern, key:key,
            result:{id:id, count:amount}
        })
    }
    part(servo, 2, [' R ','CMC','SWS'], {
        R:ctc + 'electromechanical_relay', C:'oritech:magnetic_coil', M:motor,
        S:'powah:steel_energized', W:ie + 'component_steel'
    })
    part(hose, 4, [' P ','TIT',' P '], {
        P:'industrialforegoing:plastic', T:'pneumaticcraft:pressure_tube', I:ie + 'fluid_pipe'
    })
    part(gyro, 1, ['BT ','CLC',' T '], {
        B:ctc + 'beam_crystal', T:ar + 'tracking_circuit', C:ctc + 'pressed_contact', L:'rftoolsutility:sequencer'
    })
    // 首飞可补一批软管，复飞、卫星与矿船也可分批备件。每次只占四格物品输入。
    assemble(ctc + 'launch/servo_run', servo, 4, 400, 160, [
        [motor,2], ['oritech:magnetic_coil',3], ['powah:steel_energized',3], [ie + 'component_electronic_adv',1]
    ])
    assemble(ctc + 'launch/hose_run', hose, 12, 360, 120, [
        ['pneumaticcraft:pressure_tube',4], ['industrialforegoing:plastic',4],
        [ie + 'fluid_pipe',2], ['justdirethings:ferricore_ingot',1]
    ])
    assemble(ctc + 'launch/guidance_run', gyro, 2, 560, 240, [
        [ar + 'tracking_circuit',3], [ctc + 'beam_crystal',1],
        [ctc + 'pressed_contact',3], [ctc + 'lunar_concentrate',1]
    ])
    // 每座物品输入舱有四格。双机成组下线，月面返料只用于升级。
    assemble(ar + 'legacy/engine', 'rocket_motor', 2, 600, 240, [
        [servo, 2], [titanium, 8], [frame, 4], [seal, 4]
    ])
    shape('guidancecomputer', 'guidance_computer', 1, ['TAL','ACA','FAF'], {
        T:gyro, L:'ae2:logic_processor', A:board, C:casing, F:frame
    })
    shape('genericseat', 'seat', 1, ['W W','WFW',' S '], {W:wool, F:frame, S:steel})

    // 五批台面和一批塔架可搭一座 5×5、扫描高度 8 的发射场。
    shape('launchpad', 'launch_pad', 5, ['BCY','FFF','CCC'], {
        B:'#c:dyes/black', C:ar + 'concrete', Y:'#c:dyes/yellow', F:frame
    })
    shape('structuretower', 'structure_tower', 8, ['FRF','RWR','FRF'], {
        F:frame, R:'#c:rods/steel', W:ie + 'wirecoil_electrum'
    })
    shape('rocketbuilder', 'rocket_builder', 1, ['FIF','ACA','FHF'], {
        F:frame, I:panel, A:board, C:casing, H:ie + 'heavy_engineering'
    })
    // 首发允许手提桶加注。固定站便于周转，不消耗机上的燃料箱。
    shape('fuelingstation', 'fueling_station', 1, ['FIF','PAP','RCR'], {
        F:frame, I:panel, P:seal, A:board, R:hose, C:casing
    })

    // 一批三只。参考火箭装六只，胸甲和氧气充装器合用另三只。
    shape('blockfueltank', 'fuel_tank', 3, ['FSF','SPS','FRF'], {
        F:frame, S:'#c:sheets/steel', P:seal, R:hose
    })
    shape('suitworkstation', 'suit_workstation', 1, [' A ','FCF'], {
        A:board, F:frame, C:'minecraft:crafting_table'
    })
    shape('oxygencharger', 'oxygen_charger', 1, ['PIP','TAT','FCF'], {
        P:seal, I:panel, T:tank, A:board, F:frame, C:hose
    })
    shape('spacehelmet', 'space_helmet', 1, ['APA','WGW','SPS'], {
        A:board, P:seal, W:wool, G:ie + 'insulating_glass', S:steel
    })
    shape('spacechestplate', 'space_chestplate', 1, ['WFW','PTP','WAW'], {
        W:wool, F:frame, P:seal, T:tank, A:board
    })
    shape('spaceleggings', 'space_leggings', 1, ['WPW','P P','W W'], {W:wool, P:seal})
    shape('spaceboots', 'space_boots', 1, ['P P','S S'], {P:seal, S:steel})

    // 反应器需要一座物品输入舱和两座独立流体输入舱。用 AR 的两种流体，避免混入其他气体。
    write(ar + 'processing/hydrogenoxygen', {
        type:ar + 'processing', machine:'electrolyzer', energy:512, ticks:200,
        fluid_inputs:[{fluid:'minecraft:water', amount:1000}],
        fluid_outputs:[{id:ar + 'hydrogen', amount:500}, {id:ar + 'oxygen', amount:500}]
    })
    // 胸甲供氧留下的四桶氢够做两批。先出密封件，再把排空的树脂口切到氧气制燃料。
    write(ctc + 'launch/hydrogen_seals', {
        type:ar + 'processing', machine:'chemical_reactor', energy:512, ticks:160,
        inputs:[{item:'justdirethings:ferricore_ingot', count:2}, {tag:'c:plates/plastic', count:4},
            {item:hose, count:3}],
        fluid_inputs:[{fluid:ar + 'hydrogen', amount:2000}, {fluid:ie + 'phenolic_resin', amount:500}],
        outputs:[{id:seal, count:10}]
    })
    // 单个精英马达可把反应缩至 112 刻，仍需 458752 FE，超过原生燃料发电机每桶 432000 FE。
    write(ar + 'processing/rocketfuel', {
        type:ar + 'processing', machine:'chemical_reactor', energy:4096, ticks:448,
        inputs:[{item:seal, count:1}],
        fluid_inputs:[{fluid:ar + 'oxygen', amount:500}, {fluid:ar + 'hydrogen', amount:500}],
        fluid_outputs:[{id:ar + 'rocket_fuel', amount:1000}]
    })

    // 拆回的双机可直接改造，单台基础推力从 10 提到 50。核推进继续使用专用燃料箱和堆芯。
    assemble(ar + 'legacy/advengine', 'advanced_rocket_motor', 1, 800, 360, [
        [ar + 'rocket_motor', 2], [ctc + 'lunar_concentrate', 1], [board, 2], [titanium, 4]
    ])
    shape('nuclearengine', 'nuclear_rocket_motor', 1, ['TDT','PMP','A A'], {
        T:'#c:ingots/titanium_iridium', D:'#c:gems/dilithium', P:seal,
        M:ar + 'advanced_rocket_motor', A:'#c:plates/titanium_aluminide'
    })
    shape('blocknuclearfueltank', 'nuclear_fuel_tank', 1, ['FPF','STS','FPF'], {
        F:frame, P:seal, S:'#c:sheets/titanium', T:tank
    })
})
