"""戴森阵列、龙能调度与聚变备料。python -B tools/industry_build.py stellar_power

戴森两台控制器仍由 device_policy 维护。原生能量核心小单由 cargo 维护。
开工、用电及扩产核算见 docs/STELLAR_POWER.md。
"""

from copy import deepcopy

from ground_check import require

AR = 'adv_rocketry:'
CT = 'crust_to_cosmos:'
DE = 'draconicevolution:'
DY = 'dysoncubeproject:'
EE = 'enviroenergy:'
IE = 'immersiveengineering:'
MK = 'mekanism:'
MG = 'mekanismgenerators:'
MO = 'matteroverdrive:'


def ingredient(item):
    if isinstance(item, dict):
        return item
    return {'tag': item[1:]} if item.startswith('#') else {'item': item}


def fresh(item):
    return {'type': 'neoforge:components', 'items': item, 'components': {}, 'strict': True}


def build(jar, existing):
    rows = {}

    def replace(key, serializer):
        require(key not in existing and key not in rows and jar[key]['type'] == serializer, key)
        rows[key] = deepcopy(jar[key])
        return rows[key]

    def grid(key, pattern, count=None, **changes):
        row = replace(key, 'minecraft:crafting_shaped')
        letters = sorted(set(pattern) - {' ', '/'})
        require(changes.keys() <= set(letters), key)
        row['pattern'] = pattern.split('/')
        row['key'] = {s: ingredient(changes[s]) if s in changes else row['key'][s] for s in letters}
        if count:
            row['result']['count'] = count

    def add(suffix, data):
        key = CT + 'stellar_power/' + suffix
        require(key not in existing and key not in jar and key not in rows, key)
        rows[key] = data

    def order(name, product, count, *inputs, tower=False, energy=192000, ticks=320):
        # 精密装配线用零件蓝图。精炼塔直接输入固体，按满槽 64 并行验算。
        require(len(inputs) == len(set(i for i, n in inputs)), name)
        require(all(1 <= n <= 64 for i, n in inputs), name)
        data = dict(inputs=[dict(basePredicate=ingredient(i), count=n) for i, n in inputs],
                    outputs=[dict(id=product, count=count)], time=ticks, energy=energy)
        if tower:
            require(len(inputs) <= 4 and sum(n for i, n in inputs) <= 16 and count <= 16, name)
            require(energy * 64 <= ticks * 1_048_576, name)
            data.update(type=CT+'plasma_refining_tower', mode='primary')
            add('plasma/' + name, data)
        else:
            data.update(type=CT+'precision_assembly', blueprint='components',
                        fluid_input=dict(fluid=IE+'phenolic_resin', amount=250))
            add('assembly/' + name, data)

    steel, copper = '#c:plates/steel', '#c:plates/copper'
    stainless, titanium = '#c:plates/stainless_steel', '#c:plates/titanium'
    coil, manifold, billet = CT+'field_coil', CT+'cryogenic_manifold', CT+'plasma_billet'
    contact, magnet = CT+'osmium_contact', MO+'s_magnet'
    wafer, panel = AR+'silicon_wafer', AR+'basic_satellite_solar_panel'
    glass, wire = IE+'insulating_glass', IE+'wire_electrum'
    sail, beam = DY+'solar_sail', DY+'beam'
    beam_pack, sail_pack = DY+'beam_package', DY+'solar_sail_package'

    # 两台控制器都要散梁，首发用月返后的锇基触点。包裹可直接发射，不给拆包逆配方。
    for name, part in [('em_railejector_controller', 'B'), ('ray_receiver_controller', 'S')]:
        control = existing[DY+name]
        require(control['key'][part] == ingredient(beam if part == 'B' else sail)
                and control['key']['Z'] == ingredient('oritech:advanced_computing_engine'), name)
    grid(beam, 'STS/BCB/STS', 4, S=steel, T=titanium, C=contact)
    grid(sail, 'GPG/WCW/GPG', 8, G='#c:glass_panes/colorless', P=panel, W=wafer, C=copper)
    grid(beam_pack, ' G /GIG/ G ', I=IE+'wire_copper')
    grid(sail_pack, 'GGG/GIG/GGG', I=IE+'wire_steel')
    order('beam_packs', beam_pack, 4, (beam, 16), (copper, 1), (AR+'energy_cable', 1))
    order('sail_packs', sail_pack, 6, (sail, 48), (steel, 1), (AR+'energy_cable', 1))
    # 一炉梁包和一炉帆包恰好 16 梁、96 帆。每炉按 64 并行只需 12 或 15 格输入。
    order('beam_packs', beam_pack, 4, (stainless, 8), (AR+'titanium_aluminide_ingot', 2),
          (billet, 1), (copper, 1), tower=True, energy=1_280_000, ticks=160)
    order('sail_packs', sail_pack, 12, (wafer, 8), (AR+'solar_cell', 1), (copper, 4),
          (glass, 2), tower=True, energy=1_920_000, ticks=160)

    # 地面光伏与引雷。保留原等级晶圆、互连件、前级电池片和控制器，两个系列各自升级。
    # 参与戴森首发的基础卫星太阳能板不依赖这两条升级线。
    tiers = [
        ('erodium', AR+'optical_sensor', contact, IE+'coil_mv'),
        ('kyronite', AR+'advanced_circuit', coil, magnet),
        ('pladium', AR+'lens_block', CT+'guidance_array', MO+'forcefield_emitter'),
        ('ionite', MO+'industrial_glass', CT+'parallel_processor', manifold),
        ('aethium', AR+'solar_cell', billet, MO+'me_conversion_matrix'),
        ('nanorite', sail, CT+'meteoric_laminate', MO+'integration_matrix'),
        ('xerothium', 'mekanism:enriched_diamond', CT+'spectral_prism', DE+'draconic_energy_core'),
    ]
    previous = 'litherite'
    for tier, lens, controller, arrestor in tiers:
        cell = EE+'block/solar_cell/ct_'+tier
        solar = EE+'block/solar/'+tier
        lightning = EE+'block/lightning/ct_'+tier
        require(jar[cell]['key']['S'] == ingredient(EE+previous+'_solar_cell')
                and jar[solar]['key']['L'] == ingredient(EE+previous+'_solar_ccu')
                and jar[lightning]['key']['C'] == ingredient(EE+previous+'_lightning_ccu'), tier)
        grid(cell, ' A /www/cSc', A=lens)
        grid(solar, 'cCc/CLC/cCA', A=controller)
        grid(lightning, 'cRc/cCc/cAc', A=arrestor)
        previous = tier

    # 留住单件制造和现有飞龙核心配方。装配线按一座站、两座站或一段配电支路供货。
    drac = '#c:ingots/draconium'
    diamond = '#c:gems/diamond'
    red = '#c:storage_blocks/redstone'
    core, wyvern = DE+'draconium_core', DE+'wyvern_core'
    battery, generator = AR+'advanced_battery', DE+'particle_generator'
    stabilizer, pylon = DE+'energy_core_stabilizer', DE+'energy_pylon'
    basic, relay = DE+'basic_relay_crystal', DE+'wyvern_relay_crystal'
    store, dragon = DE+'wyvern_energy_core', DE+'draconic_energy_core'
    order('particles', generator, 6, (red, 20), ('minecraft:blaze_rod', 18), (core, 6),
          (AR+'gold_coil', 6), (magnet, 1))
    order('stabilizers', stabilizer, 6, (diamond, 18), (AR+'energy_cable', 12), (generator, 6),
          (MO+'tritanium_plate', 2), (coil, 1))
    order('wyvern_cells', store, 3, (drac, 12), (battery, 10), (core, 3), (magnet, 2))
    order('core_pair', DE+'energy_core', 2, (drac, 6), (stabilizer, 4), (store, 4),
          (wyvern, 2), (billet, 1), energy=512000, ticks=512)
    order('relay_bank', basic, 12, (diamond, 9), (store, 3), (wire, 6), (AR+'optical_sensor', 1))
    order('pylon_bank', pylon, 6, (drac, 10), (AR+'optical_sensor', 3), (basic, 6),
          (core, 3), (diamond, 3), (contact, 2))
    order('wyvern_relay_bank', relay, 8, (store, 6), (basic, 8), (core, 2),
          (AR+'microwave_transmitter', 1), (MO+'me_conversion_matrix', 1))
    order('module_cores', DE+'module_core', 8, (steel, 28), (AR+'basic_circuit', 16),
          (drac, 8), ('#c:ingots/gold', 14), (AR+'advanced_circuit', 1))
    order('dragon_cells', dragon, 3, ('#c:ingots/draconium_awakened', 12), (store, 8),
          (wyvern, 3), (stabilizer, 3), (MO+'integration_matrix', 1), energy=512000, ticks=512)

    # 聚变扩建保留钋、同位素基片和聚变框架的消耗。燃料和放射性物质仍走原生处理线。
    frame, window = MG+'fusion_reactor_frame', MG+'reactor_glass'
    order('frames', frame, 12, ('#c:pellets/polonium', 12), (CT+'isotope_matrix', 6),
          (MK+'steel_casing', 3), ('#c:alloys/ultimate', 4), (magnet, 1))
    order('ports', MG+'fusion_reactor_port', 6, (frame, 12), (manifold, 5),
          ('#c:circuits/ultimate', 3), (MO+'tritanium_plate', 1))
    order('windows', window, 16, (glass, 6), ('minecraft:glass', 4), ('#c:ingots/lead', 16),
          (MK+'enriched_iron', 8), (MO+'industrial_glass', 1))
    order('focus', MG+'laser_focus_matrix', 4, (window, 8), (MK+'enriched_diamond', 3),
          ('mekmm:reflector', 4), (red, 2), (AR+'optical_sensor', 1))
    add('press/hohlraum', dict(type='mekmm:pressing', primary_input=dict(tag='c:dusts/gold', count=3),
        secondary_input=dict(item=MK+'hdpe_sheet', count=1),
        tertiary_input=dict(item=MK+'alloy_infused', count=1),
        output=dict(id=MG+'hohlraum', count=1)))

    # 聚合升级不覆盖开荒注入器。只有催化剂在原配方中使用计数原料。
    def fusion(path, tier, energy, parts, pristine=False):
        row = replace(DE+path, DE+'fusion_crafting')
        require(row['techLevel'] == tier and 1 <= len(parts) <= 8, path)
        if pristine:
            row['catalyst'] = fresh(row['catalyst']['item'])
        row['totalEnergy'] = energy
        row['ingredients'] = [dict(consume=True, ingredient=ingredient(part)) for part in parts]

    awakened, chaos = DE+'awakened_core', DE+'chaotic_core'
    ingot, fragment = '#c:ingots/draconium_awakened', DE+'large_chaos_frag'
    fusion('machines/draconic_relay_crystal', 'draconic', 16_000_000,
           [store, store, store, store, wyvern, AR+'microwave_transmitter', magnet, MO+'me_conversion_matrix'])
    fusion('tools/wyvern_capacitor', 'wyvern', 16_000_000,
           [store, store, store, store, drac, drac, magnet, coil])
    fusion('tools/draconic_capacitor', 'draconic', 64_000_000,
           [dragon, dragon, dragon, awakened, ingot, ingot, billet, MO+'integration_matrix'], True)
    fusion('tools/chaotic_capacitor', 'chaotic', 256_000_000,
           [DE+'chaotic_energy_core']*3 + [chaos, ingot, ingot, CT+'paired_sample', manifold], True)
    for level, part in [('wyvern', magnet), ('draconic', coil), ('chaotic', billet)]:
        symbol = 'C' if level == 'chaotic' else '#'
        key = DE+'modules/item_'+level+'_energy'
        grid(key, symbol*3+'/ABA/'+symbol+'X'+symbol, X=part, A=fresh(jar[key]['key']['A']['item']))
    for level, part in [('draconic', MO+'integration_matrix'), ('chaotic', CT+'spectral_prism')]:
        key = DE+'modules/item_'+level+'_energy_link'
        grid(key, '#E#/WMW/#CX', X=part, M=fresh(jar[key]['key']['M']['item']))

    # 混沌升级只占七个外围位，可拆一台神龙级注入器用其余七台完成。
    # 首次做混沌核心仍需十二台神龙级注入器。龙蛋留在注入器上，四块大残片每次扣除。
    fusion('machines/chaotic_crafting_injector', 'draconic', 64_000_000,
           [fragment]*4 + ['minecraft:dragon_egg', dragon, MO+'integration_matrix'])
    rows[DE+'machines/chaotic_crafting_injector']['ingredients'][4]['consume'] = False
    rotor, ring = DE+'reactor_prt_in_rotor', DE+'reactor_prt_focus_ring'
    fusion('machines/reactor_injector', 'chaotic', 64_000_000,
           [rotor]*4 + [drac, drac, DE+'flux_gate', coil])
    fusion('machines/reactor_stabilizer', 'chaotic', 96_000_000,
           [dragon, DE+'reactor_prt_rotor_full', ring, ingot, ingot, chaos, MO+'forcefield_emitter', fragment])
    fusion('machines/reactor_core', 'chaotic', 256_000_000,
           [ingot]*4 + [fragment, fragment, MO+'fusion_reactor_coil', billet])
    order('inner_rotors', rotor, 12, (AR+'titanium_coil', 12), (ingot, 36), (core, 12),
          (drac, 20), (billet, 1), energy=512000, ticks=512)
    order('outer_rotors', DE+'reactor_prt_out_rotor', 8, (AR+'steel_fan', 8), (diamond, 20),
          (core, 8), (drac, 16), (MO+'tritanium_plate', 4))
    order('focus_rings', ring, 4, (AR+'lens_block', 12), (diamond, 12), (wyvern, 8),
          (MO+'industrial_glass', 2), energy=512000, ticks=512)
    return rows
