// MekMM 仅允许复制下列 15 种备件和高级材料，均需保留样品。流体和化学品复制表为空。
ServerEvents.generateData('after_mods', event => {
    // 物品复制机与各级复制工厂共用此表。保留一件样品，uu_amount 是每件成品消耗的化学 UU（mB）。
    event.json('mekmm:data_maps/item/item_replicator', {
        replace: true,
        values: {
            'crust_to_cosmos:sealed_circuit': {uu_amount: 3},
            'crust_to_cosmos:industrial_control_unit': {uu_amount: 4},
            'crust_to_cosmos:pressure_seal': {uu_amount: 3},
            'crust_to_cosmos:servo_actuator': {uu_amount: 5},
            'crust_to_cosmos:orbital_frame': {uu_amount: 5},
            'crust_to_cosmos:avionics_board': {uu_amount: 6},
            'crust_to_cosmos:osmium_contact': {uu_amount: 8},
            'crust_to_cosmos:cryogenic_manifold': {uu_amount: 10},
            'crust_to_cosmos:parallel_processor': {uu_amount: 15},
            // 一份固态 UU 氧化后可补一块精炼坯，三份可补两块量子合金板。
            'crust_to_cosmos:field_coil': {uu_amount: 100},
            'crust_to_cosmos:guidance_array': {uu_amount: 125},
            'crust_to_cosmos:isotope_matrix': {uu_amount: 250},
            'crust_to_cosmos:plasma_billet': {uu_amount: 500},
            'advanced_ae:quantum_alloy': {uu_amount: 250},
            'advanced_ae:quantum_alloy_plate': {uu_amount: 750}
        }
    })

    // 流体和化学品每项均填写 input_amount、uu_amount、output_amount。
    event.json('mekmm:data_maps/fluid/fluid_replicator', {
        replace: true,
        values: {}
    })
    event.json('mekmm:data_maps/mekanism/chemical/chemical_replicator', {
        replace: true,
        values: {}
    })
})
