// 从一阶虚空采矿机到首批两枚远征核心。回货只提升后续两道工序的批量。
ServerEvents.generateData('after_mods', event => {
    let ctc = 'crust_to_cosmos:'
    let et = 'envirotech:'
    let env = 'envirocore:'
    let de = 'draconicevolution:'
    let ec = 'extendedcrafting:'
    let ie = 'immersiveengineering:'
    let coil = ctc + 'field_coil'
    let array = ctc + 'guidance_array'
    let chamber = ctc + 'drive_chamber'
    let parallel = ctc + 'parallel_processor'
    let manifold = ctc + 'cryogenic_manifold'
    let contact = ctc + 'osmium_contact'
    let isotope = ctc + 'isotope_matrix'
    let erodium = env + 'erodium_crystal'
    let kyronite = env + 'kyronite_crystal'
    let pladium = env + 'pladium_crystal'
    let steel = '#c:plates/stainless_steel'
    let titanium = '#c:plates/titanium'
    let basic = de + 'basic_crafting_injector'
    let core = de + 'draconium_core'
    let input = id => id.startsWith('#') ? { tag: id.substring(1) } : { item: id }
    let write = (id, recipe) => event.json(id.replace(':', ':recipe/'), recipe)
    let order = name => ctc + 'cosmos/' + name
    let shape = (id, result, count, pattern, symbols) => {
        let key = {}
        for (let symbol of Object.keys(symbols)) {
            let value = symbols[symbol]
            key[symbol] = Array.isArray(value) ? value.map(input) : input(value)
        }
        let recipe = {
            type: pattern.length > 3 ? ec + 'shaped_table' : 'minecraft:crafting_shaped',
            pattern: pattern, key: key, result: { id: result, count: count }
        }
        // 不指定 EC 精确台阶，保留高阶台代做小图案的能力。
        if (id.startsWith(ec)) {
            recipe['neoforge:conditions'] = [{ type: 'cucumber:feature_flag', flag: ec + 'tables' }]
        }
        write(id, recipe)
    }
    let fusion = (id, result, count, level, energy, catalyst, parts) => {
        write(id, {
            type: de + 'fusion_crafting', techLevel: level, totalEnergy: energy,
            catalyst: input(catalyst),
            ingredients: parts.map(part => ({ consume: true, ingredient: input(part) })),
            result: { id: result, count: count }
        })
    }

    // 回样即能开采。升级时只消耗前一阶控制器，先用旧矿机攒好新框架所需晶体。
    let miner = tier => et + tier + '_void_miner_ccu'
    shape(et + 'block/void_miner/ct_litherite', miner('litherite'), 1, ['CAC', 'BMB', 'DLD'], {
        C: env + 'litherite_crystal', A: env + 'laser_diode', B: contact,
        M: ctc + 'industrial_control_unit', D: ctc + 'lunar_concentrate', L: env + 'laser_core'
    })
    shape(et + 'block/void_miner/ct_erodium', miner('erodium'), 1, ['CAC', 'BMB', 'CLC'], {
        C: erodium, A: parallel, B: coil, M: miner('litherite'), L: env + 'laser_core'
    })
    shape(et + 'block/void_miner/ct_kyronite', miner('kyronite'), 1, ['KAK', 'IMC', 'KLK'], {
        K: kyronite, A: array, I: isotope, M: miner('erodium'), C: manifold, L: env + 'laser_core'
    })

    // 一阶晶体程序产出 erodium。入门不用同位素、二阶晶体或任何聚合件。
    shape(de + 'machines/crafting_core', de + 'crafting_core', 1, ['EPE', 'DCD', 'SMS'], {
        E: erodium, P: parallel, D: '#c:gems/diamond', C: core, S: steel, M: manifold
    })
    shape(de + 'machines/basic_crafting_injector', basic, 4, ['ECE', 'WPW', 'SMS'], {
        E: erodium, C: core, W: ie + 'coil_mv', P: parallel, S: steel, M: manifold
    })
    let windings = [ie + 'wirecoil_electrum', ie + 'wirecoil_electrum', erodium, erodium,
        'mekanism:alloy_reinforced', 'mekanism:alloy_reinforced', contact]
    fusion(order('field_coil'), coil, 4, 'draconium', 8000000, core, windings.concat([manifold]))
    fusion(order('field_coil_from_meteorite'), coil, 8, 'wyvern', 12000000, core,
        windings.concat([ctc + 'meteoric_laminate']))

    // 批量升级保留每个原框架和装配机互连件。少量补件可继续使用原方。
    shape(order('erodium_frames'), env + 'erodium_frame', 4, ['FIF', 'GCG', 'FIF'], {
        F: env + 'litherite_frame', I: env + 'erodium_interconnect', G: '#c:ingots/gold', C: coil
    })
    shape(order('kyronite_frames'), env + 'kyronite_frame', 8, [
        'FQFQF', 'DSISD', 'F A F', 'DSISD', 'FQFQF'
    ], {
        F: env + 'erodium_frame', I: env + 'kyronite_interconnect', A: array,
        Q: '#c:gems/quartz', D: '#c:gems/diamond', S: steel
    })

    // Tempad 的位置卡接受任意染料和一个铁锭。双份黑铁保持原单价并分开样板。
    write(ec + 'black_iron_ingot', {
        type: 'minecraft:crafting_shapeless',
        ingredients: ['#c:ingots/iron', '#c:ingots/iron', '#c:dyes/black', '#c:dyes/black'].map(input),
        result: { id: ec + 'black_iron_ingot', count: 2 }
    })
    // 先在 5×5 做导航阵列，再逐级制造更大的工作台。5×5、7×7 都留给旧线。
    shape(ec + 'advanced_table', ec + 'advanced_table', 1, ['BAB', 'TPT', 'CSC'], {
        B: ec + 'advanced_component', A: ec + 'advanced_catalyst',
        T: [ec + 'basic_table', ec + 'basic_auto_table'], P: parallel, C: coil, S: ec + 'black_iron_slate'
    })
    let optics = {
        K: kyronite, G: 'ae2:quartz_glass', L: 'ae2:logic_processor', A: 'ae2:calculation_processor',
        S: steel, P: parallel, E: 'ae2:engineering_processor'
    }
    shape(order('guidance_array'), array, 4, [
        'KGLGK', 'SASAS', 'LPEPL', 'SASAS', 'KGLGK'
    ], optics)
    shape(order('guidance_array_from_prism'), array, 8, [
        ' K G K ', ' S L S ', '  AEA  ', 'GLPXPLG', '  AEA  ', ' S L S ', ' K G K '
    ], {
        K: kyronite, G: 'ae2:quartz_glass', L: 'ae2:logic_processor', A: 'ae2:calculation_processor',
        S: steel, P: parallel, E: 'ae2:engineering_processor', X: ctc + 'spectral_prism'
    })
    shape(ec + 'elite_table', ec + 'elite_table', 1, [
        'BSSSB', ' GPG ', 'SGAGS', ' GNG ', 'BSSSB'
    ], {
        B: ec + 'elite_component', A: ec + 'elite_catalyst', S: ec + 'black_iron_slate',
        G: 'ae2:quartz_glass', P: parallel, N: array
    })

    // 先留六只在架上工作。每次拆两只，聚合完装回，再换下一对。
    fusion(de + 'machines/wyvern_crafting_injector', de + 'wyvern_crafting_injector',
        2, 'draconium', 24000000, basic, [basic, de + 'wyvern_core', array, coil, isotope, pladium])
    fusion(order('drive_chamber'), chamber, 3, 'wyvern', 96000000, isotope, [
        coil, coil, pladium, pladium, manifold, manifold, 'mekanism:alloy_atomic', 'mekanism:alloy_atomic'
    ])
    shape(ec + 'ultimate_table', ec + 'ultimate_table', 1, [
        'B SSS B', ' G T G ', 'S C C S', 'STADATS', 'S P I S', ' G N G ', 'B SSS B'
    ], {
        B: ec + 'ultimate_component', S: ec + 'black_iron_slate', G: 'ae2:quartz_glass',
        T: titanium, C: coil, A: ec + 'crystaltine_ingot', D: chamber, P: parallel,
        I: isotope, N: array
    })
    shape(order('expedition_core'), ctc + 'expedition_core', 2, [
        '  THHHT  ',
        ' PA N AP ',
        'TAF G FAT',
        'H  D D  H',
        'HNGBIBGNH',
        'H  M M  H',
        'TAF G FAT',
        ' PA N AP ',
        '  THHHT  '
    ], {
        T: titanium, H: 'mekanism:hdpe_sheet', P: pladium, A: 'mekanism:alloy_atomic',
        G: 'ae2:quartz_glass', N: array, D: chamber, M: manifold, F: coil, I: isotope, B: ctc + 'plasma_billet'
    })
})
