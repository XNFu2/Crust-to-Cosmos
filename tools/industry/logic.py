"""厂内分拣、可编程控制和集成隧道。运行 python -B tools/industry_build.py logic。

从存货出发核算（制造业案例的常备件和按单工装）。铁板、线、比较器、触片、
石蜡和机械零件视为库存，单独核算继电器。不计自用设备、奖励或回收。
地面控制器、Tom 主机、便携基座、RF 卡坯均不需要航电。集成动力手压与晾晒
不用自身产物，先做电池再上电动设备。线缆的另一旋转配方也要虚空框架。
精妙双向转换共用滤芯、线圈和装配门槛，保留 item_enabled、原升级序列化器、
抽屉无组件谓词、储能/合成器升级包装和全向连接器绑定，不把带库存的设备拆成材料。

订单 A，一只制导时序器。机座两只共用四铁板、两继电器、四金粒、两石料。
另要一触片、一继电器、四比较器、四红石、四红石火把、一中继器。继电器手工
一批余一只，再订一只时序器只需补一批，余两只。无需射频处理器或航电。
订单 B，八套独立控制支路各备一个网络节点和一张网卡，仅核算十六张卡坯。
按单需铜线32、触片和继电器各16、纸16、金粒16、绿染料32、红石16。
两批高速装配需铜线24、触片和继电器各12、纸12、金粒16、绿染料16，
改消耗500 mB 红石酸，共240刻、96000 FE。首批只做一对时可走工作台。
Tom 滤网最大堆叠为1，不作批量成品。线缆手工两批和蓝图一批均耗两框架
两触片，后者用石蜡与铜线换下四枚结晶碎片和两木棍。生存供货仅静态核对。
route_scan 不识别晾晒盆的 output_item 和无 result 的全向连接器特配。
另核对了树叶掉落浆果、树脂晾晒结晶块与玻璃、全向连接器专用配方。
"""
from copy import deepcopy


def build(jar, existing):
    recipes = {}

    def load(key):
        if key in existing or key in recipes:
            raise ValueError("duplicate recipe " + key)
        obj = recipes[key] = deepcopy(jar[key])
        return obj.get("recipe", obj)

    def ingredient(name):
        return {"tag": name[1:]} if name.startswith("#") else {"item": name}

    def mount(key, mask, **parts):
        """Overlay named components on the shipped grid. Dots retain the original cells."""
        obj = load(key)
        old = obj["pattern"]
        lines = mask.split("/")
        if len(lines) < len(old) or set(obj["key"]) & set(parts) or not set(parts) <= set(mask):
            raise ValueError(key)
        lines = ["".join(old[y][x] if c == "." else c for x, c in enumerate(line))
                 for y, line in enumerate(lines)]
        keys = obj["key"] | {k: ingredient(v) for k, v in parts.items()}
        obj["key"] = {k: v for k, v in keys.items() if any(k in line for line in lines)}
        obj["pattern"] = lines
        if set("".join(lines)) - {" "} != set(obj["key"]) or len(set(map(len, lines))) != 1:
            raise ValueError(key)
        return obj

    def assemble(key, *parts):
        obj = load(key)
        obj["ingredients"].extend(ingredient(name) for name in parts)
        if len(obj["ingredients"]) > 9:
            raise ValueError(key)

    def lot(key, output, count, *inputs, fluid=None):
        # Six IE slots. Only high-volume components get a second route.
        material = [ingredient(name) if n == 1 else {"basePredicate": ingredient(name), "count": n}
                    for name, n in inputs]
        result = {"id": output, "count": count}
        if fluid:
            obj = {"type": "crust_to_cosmos:precision_assembly", "blueprint": "components",
                   "inputs": material, "outputs": [result], "time": 120, "energy": 48000,
                   "fluid_input": {"fluid": fluid, "amount": 250}}
        else:
            obj = {"type": "immersiveengineering:blueprint", "category": "components",
                   "inputs": material, "result": result}
        if key in recipes or key in existing:
            raise ValueError(key)
        recipes[key] = obj

    ie = "immersiveengineering:"
    ctc = "crust_to_cosmos:"
    tom = "toms_storage:"
    pipe = "pipez:"
    base = "rftoolsbase:"
    rf = "rftoolscontrol:"
    util = "rftoolsutility:"
    power = "rftoolspower:"
    dyn = "integrateddynamics:"
    craft = dyn + "crafting/"
    part = craft + "part_"
    tun = "integratedtunnels:crafting/part_"
    term = "integratedterminals:crafting/"
    drawer = "functionalstorage:"
    store = "sophisticatedstorage:"
    pack = "sophisticatedbackpacks:"

    relay, contact = ctc + "electromechanical_relay", ctc + "pressed_contact"
    sealed, control = ctc + "sealed_circuit", ctc + "industrial_control_unit"
    avionics, gasket = ctc + "avionics_board", ctc + "pressure_seal"
    wire, plate, steel = "#c:wires/copper", "#c:plates/iron", "#c:plates/steel"
    timber = "#immersiveengineering:treated_wood"
    motor, gear = ie + "component_iron", ie + "component_steel"
    chip, tube = ie + "component_electronic", ie + "electron_tube"
    glass, feed = ie + "insulating_glass", ie + "fluid_pipe"
    belt, coil = ie + "conveyor_basic", ie + "wirecoil_copper"
    insulated, port = ie + "wirecoil_copper_ins", ie + "connector_lv_relay"
    wax, acid = "immersivepetroleum:paraffin_wax", ie + "redstone_acid"
    alloy, chassis = "enderio:pulsating_alloy_ingot", "enderio:void_chassis"
    mesh, module = tom + "item_filter", base + "filter_module"
    card, memory = rf + "card_base", rf + "ram_chip"
    analog, logic = util + "analog", util + "logic"
    item, energy, fluid = pipe + "item_pipe", pipe + "energy_pipe", pipe + "fluid_pipe"
    compare, pulse = "minecraft:comparator", "minecraft:repeater"

    # Tom filters serve RF and the two portable lines.
    mount(tom + "item_filter", "M.M/.W./.P.", M="minecraft:iron_bars", P="minecraft:paper")
    mount(tom + "inventory_cable", "W.W/.c./.I.", W=wire, I=plate)
    mount(tom + "trim", ".W./.C./.I.", W=wire, I=timber)
    mount(tom + "inventory_configurator", "I.K/.W ", I=plate, K=compare, W=wire)
    mount(tom + "inventory_cable_connector", "K../.../MDW", K=contact, M=relay, W=wire)
    mount(tom + "inventory_proxy", ".K./.../.W.", K=tom + "inventory_cable", W=relay)
    mount(tom + "inventory_interface", ".Q./.../K.W", Q=tom + "inventory_cable", K=relay, W=belt)
    mount(tom + "basic_inventory_hopper", ".../B.M", B=belt, M=mesh)
    mount(tom + "open_crate", ".../.C./B.M", B=belt, M=motor)
    mount(tom + "filing_cabinet", ".M./.../.K.", M=mesh, K=tom + "inventory_cable")
    mount(tom + "level_emitter", "M.K/.../ . ", M=relay, K=mesh)
    assemble(tom + "tag_item_filter", rf + "program_card", contact)
    assemble(tom + "poly_item_filter", memory, base + "crafting_card")

    # RFTools board blanks and electromechanical logic. Avoid dependencies on virtual networks.
    mount(base + "machine_base", ".R./P.P", R=relay, P=plate)
    mount(base + "filter_module", " h /Z../ K ", K=mesh, Z=relay)
    mount(base + "crafting_card", "..W/..M", W=wire, M=mesh)
    mount(base + "smartwrench", " K./ . /M  ", K=relay, M=motor)
    mount(base + "information_screen", ".T./.A.", T=tube)
    mount(base + "tablet", ".e./K.L/RB.", K=memory, L=glass, B=sealed)
    mount(rf + "card_base", "W.W/.P./K.L", W=wire, P="minecraft:paper", K=contact, L=relay)
    mount(rf + "ram_chip", "K.K/.M./.T.", K=contact, T=tube)
    mount(rf + "cpu_core_500", ".g./B.N/.K.", B=chip, N=memory, K=contact)
    mount(rf + "cpu_core_1000", ".d./.../K.B", K=sealed, B=memory)
    mount(rf + "program_card", "..K/..W", K=contact, W=wire)
    mount(rf + "network_card", ".o./.../W.K", W=coil, K=relay)
    mount(rf + "network_identifier", " W / M / L ", W=rf + "network_card", L=logic)
    mount(rf + "graphics_card", ".T./.../K.B", T=tube, K=memory, B=chip)
    mount(rf + "programmer", ".q./.../K.T", K=base + "information_screen", T=chip)
    mount(rf + "processor", ".q./.../B.K", B=logic, K=chip)
    mount(rf + "node", ".o./W.L/.M.", W=coil, L=relay)
    mount(rf + "token", ".p./.../K.W", K=mesh, W=wire)
    mount(rf + "tank", ".PK/P../P..", P=feed, K=analog)
    mount(rf + "workbench", " C /B.K/ X ", B=belt, K=base + "crafting_card")
    mount(rf + "console_module", ".M./.../K.T", K=util + "text_module", T=tube)
    mount(rf + "interaction_module", ".../.../K.W", K=util + "button_module", W=relay)
    mount(rf + "vectorart_module", ".M./.../K.T", K=rf + "graphics_card", T=glass)
    mount(rf + "variable_module", " M /.../K.W", K=memory, W=analog)

    # The logic module and sequencer feed both the local machine bank and guidance.
    mount(util + "analog", "K../ W ", K=contact, W=wire)
    mount(util + "logic", "K../.../..L", K=contact, L=relay)
    mount(util + "sequencer", "P../.../..K", P=pulse, K=logic)
    mount(util + "timer", "L../.../..P", L=relay, P=pulse)
    mount(util + "counter", "L../.../..K", L=logic, K=compare)
    mount(util + "sensor", ".../K.L/...", K=wire, L=relay)
    mount(util + "invchecker", " P /K.M/ C ", K=analog, M=mesh)
    mount(util + "wire", ".../ K ", K=wire)
    mount(util + "digit", ".T./K../...", K=analog, T=tube)
    mount(util + "screen", ".T./.../K.B", K=contact, B=plate, T=tube)
    mount(util + "screen_controller", ".o./.../K.B", K=chip, B=logic)
    mount(util + "screen_link", ".../.T./K.R", T=tube, K=contact, R=relay)
    mount(util + "redstone_information", ".o./.../K.L", K=analog, L=coil)
    mount(util + "redstone_transmitter", ".o./.../K.L", K=logic, L=coil)
    # Each screen plug draws its transducer from the equivalent production cell.
    for name, transducer in [
        ("button", relay), ("clock", util + "timer"), ("text", tube), ("redstone", analog),
        ("machineinformation", chip), ("energy", port), ("counter", util + "counter"),
        ("inventory", mesh), ("fluid", feed)
    ]:
        mount(util + name + "_module", ".../K../.Z.", K=transducer)
    for name, transducer in [
        ("inventory", module), ("energy", power + "power_monitor"),
        ("fluid", ie + "fluid_sorter"), ("counter", memory)
    ]:
        mount(util+name + "plus_module", "Ko /.../ oB", K=transducer, B=card)
    mount(util + "tank", ".../.../K.L", K=feed, L=analog)
    mount(util + "crafter3", "NT /.../ TB", N=rf + "cpu_core_1000", B=base + "crafting_card")
    mount(util + "destination_analyzer", ".../.../K.B", K=rf + "network_identifier", B=util + "screen_link")
    mount(util + "dialing_device", "K../.../..B", K=util + "sequencer", B=control)
    mount(util + "simple_dialer", ".../.../K.B", K=logic, B=relay)
    mount(util + "advanced_charged_porter", "K../.../..B", K=util + "simple_dialer", B=avionics)
    mount(util + "matter_beamer", "K../.../..B", K=sealed, B=module)
    mount(util + "matter_booster", " R /.../KR ", K=power + "power_core1")
    mount(util + "syringe", "..K/.../...", K=feed)
    mount(util + "module_template", ".T./.../.B.", T=chip, B=control)
    mount(util + "moduleplus_template", ".../.../..B", B=avionics)

    # Captive power, fired and ender generators, and the controlled buffer between factories.
    mount(power + "coalgenerator", ".../.../K.B", K=motor, B=port)
    mount(power + "blazing_agitator", ".../.../K.B", K=gear, B=util + "timer")
    mount(power + "blazing_infuser", ".../.../K.B", K=sealed, B=feed)
    mount(power + "power_core1", " d /.../KrB", K=coil, B=port)
    mount(power + "power_core2", ".../K.B/...", K=insulated, B=sealed)
    mount(power + "power_core3", ".../K.B/...", K=ie + "wirecoil_electrum", B=control)
    mount(power + "cell1", "L../.../..B", L=relay, B=coil)
    mount(power + "cell2", "L../.../..B", L=power + "power_level", B=insulated)
    mount(power + "cell3", "L../.../..B", L=power + "power_monitor", B=ie + "wirecoil_electrum")
    mount(power + "dimensionalcell_advanced", "L../.../..B", L=power + "powercell_card", B=avionics)
    mount(power + "power_level", " P /K.L/ R ", K=analog, L=port)
    mount(power + "power_monitor", " P /K.L/ R ", K=logic, L=port)
    mount(power + "powercell_card", ".../.K./..B", K=card, B=contact)
    mount(power + "ender_monitor", " o /K.L/...", K=power + "power_level", L=util + "counter")
    mount(power + "pearl_injector", " C /K.L/ H ", K=util + "sequencer", L=module)

    # Keep all recolouring channels intact. The uncoloured routing trunk is a different network.
    mount("xnet:controller", ".../K.L/...", K=logic, L=control)
    mount("xnet:router", ".../K.L/...", K=rf + "network_card", L=control)
    mount("xnet:netcable_routing", ".../K.L/...", K=insulated, L=contact)
    mount("xnet:connector_routing", "..K/.../L..", K=relay, L="xnet:netcable_routing")
    mount("xnet:redstone_proxy", "K../.../..L", K=logic, L=util + "wire")
    mount("xnet:antenna_base", " . /L.K/...", L=steel, K=port)
    mount("xnet:antenna", ".../.../K.L", K=coil, L=contact)
    mount("xnet:antenna_dish", ".../.../K.L", K=alloy, L=avionics)
    mount(pipe + "filter_destination_tool", ".K./.../.B.", K=module)
    mount(pipe + "gas_pipe", ".K./.../.L.", K=fluid, L=gasket)
    mount(pipe + "universal_pipe", ".../K.L/...", K=gear, L=gasket)
    mount(pipe + "advanced_upgrade", ".K./.../.L.", K=module, L=logic)
    mount(pipe + "ultimate_upgrade", ".K./.../.L.", K=avionics, L=rf + "network_card")

    # Drying and squeezing start manually. The same crystal stock feeds cards, batteries or cable.
    chunk, battery = dyn + "crystalized_menril_chunk", dyn + "energy_battery"
    cable, variable = dyn + "cable", dyn + "variable"
    source, sink = dyn + "variable_transformer_input", dyn + "variable_transformer_output"
    director = dyn + "logic_director"
    mount(craft + "squeezer", ".../K L/T.T", K=motor, L="minecraft:piston", T=timber)
    mount(craft + "drying_basin", ".../.K./T.T", K=feed, T=timber)
    mount(craft + "energy_battery", ".B./K.L/...", K=insulated, L=port)
    assemble(craft + "coal_generator", motor, relay)
    mount(craft + "mechanical_drying_basin", "KO /.../ OL", K=control, L=fluid)
    mount(craft + "mechanical_squeezer", "KD /.../ OL", K=control, L=gear)
    assemble(craft + "proto_chorus", chunk, "minecraft:glowstone_dust")
    mount(craft + "variable", ".K./.../.W.", K=contact, W=wire)
    mount(craft + "variable_transformer_input", " V /.../KVL", K=relay, L=compare)
    mount(craft + "variable_transformer_output", " V /.../KVL", K=relay, L=pulse)
    mount(craft + "variablestore", ".B./K.L/...", K=memory, L=variable)
    assemble(craft + "logic_programmer", logic, variable, chip)
    mount(craft + "logic_director", ".K./.../.L.", K=sealed, L=variable)
    mount(craft + "materializer", ".../K.L/...", K=card, L=relay)
    mount(craft + "proxy", ".../K.L/...", K=rf + "network_identifier", L=cable)
    mount(craft + "delay", ".K./.../.B.", K=util + "timer", B=cable)
    mount(craft + "enhancement_offset", ".../.../KDL", K=memory, L=analog)
    mount(craft + "labeller", "K../ ../.  ", K=rf + "token")
    mount(craft + "wrench", "K../ ../.  ", K=contact)
    lot(craft + "cable_rotated", cable, 24, (chunk,8), (chassis,2), (contact,2), (wax,1), (wire,1))

    # Readers require the appropriate probe, writers the actuator. No prerequisite on a terminal.
    mount(part + "inventory_reader", " K /.../ L ", K=mesh, L=compare)
    mount(part + "inventory_writer", " K /.../ L ", K=item, L=belt)
    mount(part + "fluid_reader", ".../.../KWL", K=feed, L=analog)
    mount(part + "machine_reader", ".../.../K.L", K=chip, L=analog)
    mount(part + "machine_writer", ".../.../K.L", K=motor, L=logic)
    mount(part + "redstone_reader", ".../.../ K ", K=analog)
    mount(part + "redstone_writer", ".../.../ K ", K=util + "wire")
    mount(part + "network_reader", ".../.../ K ", K=rf + "network_card")
    mount(part + "block_reader", ".../.../.K.", K="minecraft:observer")
    mount(part + "world_reader", ".O./.../K.L", K=dyn + "part_block_reader", L="minecraft:clock")
    mount(part + "extradimensional_reader", ".../.../K.L", K=director, L=rf + "network_identifier")
    mount(part + "audio_reader", " X /.../K.L", K=analog, L=tube)
    mount(part + "audio_writer", " X /.../K.L", K=util + "sequencer", L=coil)
    mount(part + "effect_writer", " X /.../K.L", K="minecraft:dispenser", L=relay)
    mount(part + "entity_reader", " X /.../K.L", K=util + "sensor", L=mesh)
    mount(part + "entity_writer", " X /.../K.L", K="minecraft:dispenser", L=module)
    mount(part + "static_light_panel", ".../.../K.L", K=glass, L=tube)
    mount(part + "dynamic_light_panel", ".../.../ K ", K=analog)
    mount(part + "display_panel", ".../.../K.L", K=util + "screen", L=memory)
    for suffix in ("", "_copy"):
        mount(dyn + "special/part_connector_omni_directional" + suffix, "KL /.../ LB", K=control, B=alloy)

    # Preserve both parts of the original interface and each World operator, including the picks.
    for medium, pipework, reader, writer, meter, world_in, world_out in [
        ("item", item, "inventory_reader", "inventory_writer", module, "minecraft:hopper", "minecraft:dropper"),
        ("fluid", fluid, "fluid_reader", "machine_writer", ie + "fluid_sorter", feed, "minecraft:dispenser"),
        ("energy", energy, "machine_reader", "redstone_writer", power + "power_monitor", port, insulated)
    ]:
        mount(tun + "interface_" + medium, ".../K.L", K=pipework, L=cable)
        assemble(tun + "interface_filter_" + medium, meter, variable)
        assemble(tun + "importer_" + medium, dyn + "part_" + reader, pipework)
        assemble(tun + "exporter_" + medium, dyn + "part_" + writer, pipework)
        assemble(tun + "importer_world_" + medium, world_in, dyn + "part_world_reader")
        assemble(tun + "exporter_world_" + medium, world_out, dyn + "part_block_reader")
    assemble(tun + "importer_world_block", dyn + "part_block_reader", gear)
    assemble(tun + "exporter_world_block", dyn + "part_block_reader", motor)
    mount(tun + "player_simulator", ".K./.../ L ", K=rf + "interaction_module", L=avionics)
    mount(term + "part_terminal_storage", ".../.../.K.", K=dyn + "variablestore")
    mount(term + "terminal_storage_portable", ".../K L", K=rf + "network_card", L=battery)
    mount("integratednbt:nbt_extractor", ".../.../ K ", K=dyn + "materializer")
    mount("integratednbt:nbt_extractor_remote", ".../.../ K ", K=dyn + "proxy")

    # Keep the drawer predicate: a linked/filled drawer is not a cheap upgrade blank.
    mount(drawer + "linking_tool", "K../.../..L", K=rf + "network_identifier", L=contact)
    mount(drawer + "configuration_tool", "K../.../..L", K=logic, L=mesh)
    for name in ("controller_extension", "framed_controller_extension"):
        mount(drawer+name, "K../.../..L", K=control, L=tom + "inventory_cable")
    for name in ("simple_compacting_drawer", "framed_simple_compacting_drawer"):
        mount(drawer+name, ".K./.../.L.", K=motor, L=plate)
    for name in ("compacting_drawer", "compacting_framed_drawer"):
        mount(drawer+name, ".K./.../.L.", K=gear, L=relay)
    mount(drawer + "armory_cabinet", ".C./.../K.L", K=tom + "filing_cabinet", L=module)
    # Free pusher/puller conversion sets direction to north. Price both directions alike.
    for name, mask in (("puller_upgrade", ".../T../K.L"), ("pusher_upgrade", "K.L/T../...")):
        mount(drawer + name, mask, K=item, L=mesh, T=belt)
    mount(drawer + "collector_upgrade", ".../K.L/...", K=module, L=motor)
    mount(drawer + "redstone_upgrade", ".B./.../K.L", K=analog, L=relay)
    mount(drawer + "void_upgrade", "K../.../..L", K=module, L=logic)
    mount(drawer + "water_generator_upgrade", ".../K.L/...", K=fluid, L=motor)
    mount(drawer + "dripping_upgrade", ".../K.L/...", K=feed, L=gear)
    assemble(drawer + "obsidian_upgrade", ie + "fluid_sorter", control)

    # Local ports are separate from programmable links; both link variants pay for the same bus.
    mount(store + "controller", ".../K.L/...", K=relay, L=tom + "inventory_cable")
    mount(store + "storage_link", "..K/..L", K=control, L=tom + "inventory_cable")
    assemble(store + "storage_link_from_controller", control, tom + "inventory_cable", contact)
    # minecraft:storage_*_from_* cycles input -> output -> IO -> input without materials.
    for name, mask in (("input", "T../K.L/..."), ("output", "T../K.L/..."), ("io", "TK./.../.L.")):
        mount(store + "storage_" + name, mask, K=item, L=module, T=belt)
    mount(store + "storage_tool", "K../.../...", K=compare)
    mount(store + "tank", ".../.K./.L.", K=feed, L=plate)
    mount(store + "upgrade_base", ".../.K./...", K=plate)
    mount(pack + "upgrade_base", ".../.../.K.", K=plate)
    mount(store + "compression_upgrade", " I /.../K.L", K=gear, L=relay)
    mount(store + "hopper_upgrade", ".../.../K.L", K=item, L=mesh)
    mount(store + "advanced_hopper_upgrade", ".../.../K.L", K=module, L=logic)

    # Paired upgrade paths can be converted by the mod. Charge the same functional part on both.
    # Never insert a second upgrade into an upgrade_next_tier grid (component source is ambiguous).
    for ns in (store, pack):
        def upgrade(name, mask, **parts):
            mount(ns + name + "_upgrade", mask, **parts)

        upgrade("filter", ".S./.../.K.", K=mesh)
        upgrade("advanced_filter", ".../K.L", K=module, L=relay)
        upgrade("pickup", ".../.../K.T", K=belt, T=relay)
        upgrade("advanced_pickup", ".../.../K.L", K=mesh, L=motor)
        upgrade("magnet", ".../.../.K.", K=coil)
        upgrade("advanced_magnet", ".../.../.K.", K=insulated)
        mount(ns + "advanced_magnet_upgrade_from_basic", ".../.../K.L", K=module, L=insulated)
        upgrade("compacting", ".../.../K.L", K=motor, L=base + "crafting_card")
        upgrade("advanced_compacting", ".../.../K.L", K=logic, L=module)
        upgrade("void", ".../.../K.L", K=mesh, L=relay)
        upgrade("advanced_void", ".../.../K.L", K=module, L=logic)
        upgrade("pump", "K../.../..L", K=feed, L=motor)
        upgrade("advanced_pump", ".../.../K.L", K=fluid, L=ie + "fluid_sorter")
        upgrade("xp_pump", ".../.../K.L", K=util + "fluid_module", L=sealed)
        upgrade("alchemy", ".../K.L/...", K=feed, L=glass)
        upgrade("advanced_alchemy", ".../.../K.L", K=util + "timer", L=ie + "fluid_sorter")
        upgrade("feeding", ".../.../K.L", K=mesh, L=relay)
        upgrade("advanced_feeding", ".../.../K.L", K=module, L=util + "invchecker")
        upgrade("crafting", ".../K.L/...", K=base + "crafting_card", L=plate)
        upgrade("stonecutter", ".../K.L/...", K=motor, L=plate)

    # Portable equipment has separate insert, withdrawal and maintenance mechanisms.
    for name, port_part in (("deposit", belt), ("restock", mesh), ("refill", relay)):
        mount(pack + name + "_upgrade", ".../.../K.L", K=item, L=port_part)
        mount(pack + "advanced_" + name+"_upgrade", ".../.../K.L", K=module, L=logic)
    mount(pack + "tank_upgrade", ".K./.../.L.", K=feed, L=plate)
    mount(pack + "battery_upgrade", ".R./K.L/...", K=insulated, L=port)
    mount(pack + "advanced_tool_swapper_upgrade", ".../.../K.L", K=module, L=motor)
    mount(pack + "smithing_upgrade", ".../K.L/...", K=gear, L=steel)
    mount(pack + "anvil_upgrade", ".../K.L/...", K=motor, L=steel)
    mount(pack + "inception_upgrade", ".../.../.K.", K=control)
    mount(pack + "mob_catcher_upgrade", ".../K.T/...", K=mesh, T=motor)
    mount(pack + "advanced_mob_catcher_upgrade", ".../K.L/...", K=module, L=sealed)

    # FilterItem stacks to one. Only unbound card stock is produced in lots.
    lot(ctc + "logic/card_blanks", card, 8, (wire,12), ("minecraft:paper",6), (contact,6),
        (relay,6), ("#c:dyes/green",8), ("minecraft:gold_nugget",8), fluid=acid)
    lot(ctc + "logic/variable_sheets", variable, 64, (chunk,14), (contact,2), (wire,2),
        ("minecraft:paper",2), fluid=acid)

    return recipes
