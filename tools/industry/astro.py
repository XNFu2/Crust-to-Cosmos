"""轨道工程。只增加批产单，不替换 cargo 的手工首机或 orbital 的站体配方。"""
from .cargo import AR, CT, IE, MC, ingredient


def build(jar, existing):
    rows = {}

    def batch(name, result, count, ticks, power, *parts, machine='precision_assembler', coolant=None):
        key = CT + 'astro/' + name
        if key in existing or key in rows or key in jar:
            raise ValueError(key)
        if not 1 <= len(parts) <= 4 or len({item for item, _ in parts}) != len(parts):
            raise ValueError(f'One four-slot AR hatch per batch: {name}')
        rows[key] = {
            'type': AR + 'processing', 'machine': machine, 'ticks': ticks, 'energy': power,
            'inputs': [dict(ingredient(item), count=n) for item, n in parts],
            'outputs': [{'id': result if ':' in result else AR + result, 'count': count}],
        }
        if coolant:
            rows[key]['fluid_inputs'] = [{'fluid': AR + 'liquid_methane', 'amount': coolant}]

    # 12 块独立板供地面微波接收，另开一批阵列板供站内使用。
    batch('photovoltaics', 'basic_satellite_solar_panel', 6, 360, 160,
          ('basic_lens', 4), ('#adv_rocketry:silicon_wafers', 4),
          (IE + 'wire_copper', 12), ('#c:plates/gold', 8))
    batch('cell_strings', 'solar_cell', 3, 320, 192,
          ('basic_satellite_solar_panel', 6), ('#c:plates/gold', 4),
          ('block_structure_block', 2), ('energy_cable', 2))
    batch('standalone_panels', 'solar_panel', 3, 400, 192,
          ('solar_cell', 3), ('block_energy_output_block', 3),
          ('battery', 3), ('advanced_circuit', 1))
    batch('station_wing', 'solar_array_panel', 9, 400, 256,
          ('solar_cell', 6), ('structure_tower', 2), ('energy_cable', 2),
          ('control_circuit_board', 1))
    batch('microwave_pair', 'microwave_transmitter', 2, 360, 224,
          ('optical_sensor', 2), ('tracking_circuit', 2), ('aluminum_coil', 2),
          ('#adv_rocketry:silicon_wafers', 4))

    # 太空电梯两端各一枚，不使用带链接的站卡或卫星卡。
    batch('elevator_pair', 'elevator_chip', 2, 480, 256,
          (CT + 'inertial_unit', 1), ('tracking_circuit', 2),
          ('advanced_circuit', 2), (CT + 'avionics_board', 1))
    batch('freight_coils', 'block_coilcopper', 6, 320, 256,
          ('copper_sheet', 36), (IE + 'wirecoil_copper', 4), ('steel_sheet', 2),
          ('energy_cable', 2))

    # 不把随机水晶裂谷当唯一矿源。两种结晶配方用不同固体，避免干式单优先吃掉湿式原料。
    oxides = [('immersivegeology:metal_oxide_aluminum', 8),
              ('immersivegeology:metal_oxide_chromium', 1)]
    batch('ruby_growth', 'ruby_crystal_block', 8, 600, 256,
          *oxides, (CT + 'lunar_concentrate', 1), (MC + 'amethyst_shard', 2),
          machine='crystallizer')
    batch('cold_growth', 'ruby_crystal_block', 16, 400, 256,
          *oxides, (CT + 'lunar_concentrate', 1), (MC + 'packed_ice', 2),
          machine='crystallizer', coolant=1000)
    batch('optical_bank', 'lens_block', 4, 300, 256,
          ('basic_lens', 8), (MC + 'glass', 8), (IE + 'plate_silver', 2),
          (CT + 'servo_actuator', 1))
    batch('emitter_bank', 'vacuum_laser', 8, 480, 384,
          ('ruby_crystal_block', 6), ('lens_block', 6), ('#c:plates/aluminum', 16),
          ('block_structure_block', 4))

    # 装配机只封盒。交付物由玩家在空间站操作运行中的轨道激光器取得。
    batch('cartridge', CT + 'orbital_cartridge', 1, 600, 512,
          (CT + 'meteoric_laminate', 1), (CT + 'spectral_prism', 1),
          (CT + 'lunar_concentrate', 1), ('vacuum_laser', 1))
    # 余样用于下一次卫星补网与天文台升级，保留钛铱合金的材料门槛。
    batch('survey_arrays', 'large_satellite_solar_panel', 4, 360, 384,
          (CT + 'orbital_sample', 1), ('solar_cell', 4), ('control_circuit_board', 2),
          (IE + 'wire_electrum', 4))
    batch('tracking_drives', 'elite_motor', 2, 600, 512,
          (CT + 'orbital_sample', 1), ('enhanced_motor', 2),
          ('#c:sheets/titanium_iridium', 4), ('advanced_circuit', 2))
    return rows
