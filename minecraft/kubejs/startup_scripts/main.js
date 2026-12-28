// Campaign components. New registrations require a restart.
StartupEvents.registry('item', event => {
    for (let part of [
        'electromechanical_relay', 'industrial_control_unit', 'steel_charge', 'steel_charge_bundle', 'pressed_contact', 'sealed_circuit',
        'orbital_frame', 'avionics_board', 'pressure_seal', 'servo_actuator', 'reinforced_hose', 'inertial_unit',
        'lunar_concentrate', 'osmium_contact', 'cryogenic_manifold', 'parallel_processor', 'isotope_matrix',
        'beam_crystal', 'flux_concentrate', 'plasma_billet', 'orbital_cartridge', 'orbital_sample',
        'field_coil', 'guidance_array', 'drive_chamber', 'expedition_core',
        'meteoric_laminate', 'spectral_prism', 'meteoric_blank', 'spectral_geode',
        'ferrous_probe', 'spectral_probe', 'warp_trace', 'binary_telescope', 'paired_sample', 'stellar_foundry',
        'resonance_probe', 'dragon_breccia', 'iridium_nodule', 'dragon_concentrate', 'foundry_rotor', 'phase_insert'
    ]) {
        event.create('crust_to_cosmos:' + part)
            .translationKey('item.crust_to_cosmos.' + part)
            .texture('crust_to_cosmos:item/' + part)
            .tooltip(Text.translate('tooltip.crust_to_cosmos.' + part))
    }
})

