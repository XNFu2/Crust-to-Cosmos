// The telescope accessories stay in the observatory. Only recurring orders consume cargo.
ServerEvents.generateData('after_mods', event => {
    let ar = 'adv_rocketry:'
    let c = 'crust_to_cosmos:'
    let de = 'draconicevolution:'
    let frame = c + 'orbital_frame'
    let circuit = c + 'avionics_board'
    let core = c + 'expedition_core'
    let plate = c + 'meteoric_laminate'
    let prism = c + 'spectral_prism'
    let sample = c + 'paired_sample'
    let orbital = c + 'orbital_sample'
    let billet = c + 'plasma_billet'
    let rotor = c + 'foundry_rotor'
    let forge = c + 'stellar_foundry'
    let local = c + 'recipe/deep/'
    let shape = (name, result, amount, pattern, parts) => {
        let key = {}
        for (let s of Object.keys(parts)) key[s] = {item:parts[s]}
        let recipe = {pattern:pattern, key:key, result:{id:result, count:amount}}
        if (pattern.length > 3) {
            recipe.type = 'extendedcrafting:shaped_table'
        } else {
            recipe.type = 'minecraft:crafting_shaped'
            recipe.category = 'misc'
        }
        event.json(name.indexOf(':') < 0 ? local + name : name, recipe)
    }

    // Start collecting optical data while the factory is still working on the two cores.
    shape(ar + 'recipe/legacy/satellite', ar + 'satellite', 1, [' F ','PBP','SGS'], {
        F:frame, B:circuit, P:ar + 'basic_satellite_solar_panel', S:c + 'servo_actuator', G:c + 'inertial_unit'
    })
    shape(ar + 'recipe/legacy/observatory', ar + 'observatory', 1, ['LOL','BCB','FMF'], {
        L:ar + 'basic_lens', O:ar + 'optical_sensor', B:circuit,
        C:ar + 'user_interface', F:frame, M:'oritech:motor'
    })
    shape(ar + 'recipe/legacy/drill', ar + 'mining_drill', 4, ['FSF','MCH','PDP'], {
        F:frame, S:ar + 'saw_blade_assembly', M:c + 'servo_actuator', H:c + 'reinforced_hose', C:c + 'cryogenic_manifold',
        P:c + 'osmium_contact', D:'minecraft:diamond_pickaxe'
    })

    // Two cores per 9x9 batch. Neither probe is destroyed to make the next instrument.
    shape('ferrous_probe', c + 'ferrous_probe', 1, ['QL ','WEW',' S '], {
        Q:'advanced_ae:quantum_alloy_plate', L:ar + 'optical_sensor', W:'oritech:magnetic_coil', E:core, S:c + 'pressure_seal'
    })
    shape('spectral_probe', c + 'spectral_probe', 1, ['QL ','PEP',' S '], {
        Q:'advanced_ae:quantum_alloy_plate', L:ar + 'lens_block', P:plate, E:core, S:c + 'pressure_seal'
    })
    shape('binary_telescope', c + 'binary_telescope', 1, ['XWY','PGP','TBT'], {
        X:c + 'beam_crystal', Y:orbital, W:c + 'warp_trace', P:prism, G:c + 'guidance_array', T:plate, B:c + 'parallel_processor'
    })
    event.json(local + 'meteoric_laminate', {
        type:'immersiveengineering:metal_press', energy:9600,
        input:{item:c + 'meteoric_blank'}, mold:'immersiveengineering:mold_plate',
        result:{id:plate, count:1}
    })
    event.json(local + 'spectral_prism', {
        type:'mekanism:enriching', input:{item:c + 'spectral_geode', count:1},
        output:{id:prism, count:1}
    })

    // Refit either probe for the second pair of plates. The first three drive
    // chambers went into the table and the expedition cores.
    shape('foundry_rotor', rotor, 1, [
        '    N    ',
        '  Q      ',
        '    S  B ',
        '    F    ',
        'N  FDF  N',
        '    F    ',
        ' B       ',
        '      Q  ',
        '    N    '
    ], {
        D:c + 'drive_chamber', F:c + 'field_coil', N:c + 'guidance_array',
        S:orbital, B:billet, Q:'advanced_ae:quantum_alloy_plate'
    })

    // One item hatch holds one order. Neither recipe can run on the other's inputs.
    let insert = (name, count, ticks, third, fourth) => {
        event.json(local + name, {
            type:ar + 'processing', machine:'precision_assembler', ticks:ticks, energy:512,
            inputs:[{item:sample, count:count}, {item:orbital, count:1}, third, fourth],
            outputs:[{id:c + 'phase_insert', count:count}]
        })
    }
    insert('phase_insert', 1, 600, {item:plate, count:1}, {item:prism, count:1})
    insert('phase_insert_batch', 4, 1200, {item:billet, count:2}, {item:'matteroverdrive:integration_matrix', count:1})

    let fusion = (name, catalyst, items, result, count, energy) => {
        event.json(local + name, {
            type:de + 'fusion_crafting', techLevel:'wyvern', totalEnergy:energy,
            catalyst:catalyst, ingredients:items.map(id => ({
                ingredient:{item:id}, consume:id !== forge
            })), result:{id:result, count:count}
        })
    }
    fusion('stellar_foundry', {item:rotor}, [
        plate, prism, sample, sample, c + 'isotope_matrix', c + 'field_coil',
        c + 'parallel_processor', c + 'industrial_control_unit'
    ], forge, 1, 160000000)

    // Seed comes from the normal dragon-heart process. Keep a nugget for the next batch.
    let draconium = de + 'draconium_core'
    fusion('seeded_awakening', {type:de + 'stack', items:de + 'draconium_block', count:4}, [
        forge, sample, de + 'awakened_draconium_nugget', draconium, draconium, draconium, draconium, draconium
    ], de + 'awakened_draconium_block', 4, 80000000)

    // Post-campaign alternatives keep the SPS running without requiring two solid
    // antimatter pellets (2,000 mB) to build a machine for a 4 mB first order.
    let mek = 'mekanism:'
    let circuitTier = mek + 'ultimate_control_circuit'
    let alloy = mek + 'alloy_atomic'
    fusion('sps_shells', {item:mek + 'hdpe_sheet'}, [
        forge, plate, prism, sample, c + 'isotope_matrix', mek + 'pellet_plutonium', mek + 'pellet_polonium', alloy
    ], mek + 'sps_casing', 12, 96000000)
    fusion('nucleosynthesizer', {item:mek + 'steel_casing'}, [
        forge, sample, c + 'isotope_matrix', mek + 'laser', circuitTier, circuitTier, alloy, alloy
    ], mek + 'antiprotonic_nucleosynthesizer', 1, 128000000)

    // The alternate batch still needs a nucleosynthesizer and antimatter to make UU.
    // No waste byproduct here: only the original pressurized reaction generates waste.
    let scrap = 'mekmm:scrap_box'
    fusion('crystal_blanks', {item:sample}, [
        forge, plate, prism, 'mekanism:alloy_atomic', scrap, scrap, scrap, scrap
    ], 'mekmm:empty_crystal', 64, 64000000)
})
