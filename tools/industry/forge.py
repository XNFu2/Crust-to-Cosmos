"""配电、仪控、机修与化工。只处理在装 JAR，入口见 tools/industry_build.py。

首单按 METAL_ORDER 的 27 钢开机、再压两板及 24 技术块订单。风车、动能机、低压芯、
普通接线、手剪、铁钢件、压板模、基础传送带均可在触片之前制作。杆模用手制
钢杆校准，线模用手剪铜线，齿轮模用铁机械零件，不要求已经压出样品。
旧 IE 蓝图同料多产物在高速装配线上要锁配方，模具按功能分料。元件蓝图不
扩页。精密配方按 PrecisionAssemblerLogic/JeiCategory 至多六入两出，原料
冲突仍建议锁定。IE CommonSetup 的回收清单中有管道、桶、钣金、杆、线、
工具和枪械零件，勿对这些产品降料。扩产出整套设备时按各零件分别计数。

两笔空仓订单，按 GROUND_REWORK 界定的外购件计算，不折算建厂成本。
1. STAGE1_EXTENSIONS 的一组 8 个镍铬线圈都要 8 个二级机芯。常规绕线
16 批耗镍铬丝 64、钢杆 16、耐火砖 32。高速烘制两批只需 56 卷，先浸渍
绕线三批出 48 卷，再手做两批。共耗 56 丝、14 杆、20 砖（含烘制的 4 砖）、
1500 mB 蒸馏水、2000 mB 树脂、224000 FE。用线模分别需 32 和 28 镍铬锭。
2. launch.json 的蓄电站指定 9 高压电容和 5 高压线圈。各留 1 手制，
高速线跑两批电容、一批线圈，控制单元 9→7、酸 9000→7000 mB、高压线卷
30→26、电磁线圈和航电板各 5→4。另付 2 基础电容、2 耐火砖、500 mB 润滑油、
168000 FE。石墨板仍要 9，钢件仍要 5。以上均无奖励、无余件，能耗只计新增
装配步骤。阀门和散热器等仍能从普通工艺起步，精密线停机不锁复建。
流体出口堵塞与实机并行未测。
"""
from copy import deepcopy

IE = "immersiveengineering:"
IP = "immersivepetroleum:"
IT = "immersivetechnology:"
IM = "immersive_mechanical:"
CTC = "crust_to_cosmos:"

# 短名默认 IE。标准板材/线材始终走公共标签，附属模组专用件用精确 ID。
PARTS = {
    "relay": CTC + "electromechanical_relay", "contact": CTC + "pressed_contact",
    "seal": CTC + "sealed_circuit", "control": CTC + "industrial_control_unit",
    "brick": "immersivegeology:refractory_brick", "wax": IP + "paraffin_wax",
    "gear": IE + "component_iron", "drive": IE + "component_steel",
    "tube": IE + "electron_tube", "board": IE + "circuit_board",
    "electronic": IE + "component_electronic", "advanced": IE + "component_electronic_adv",
    "basic": IE + "basic_engineering", "light": IE + "light_engineering",
    "heavy": IE + "heavy_engineering", "logic": IE + "rs_engineering",
    "pipe": IE + "fluid_pipe", "belt": IE + "conveyor_basic",
    "insulator": "#" + IE + "connector_insulator", "timber": "#" + IE + "treated_wood",
    "canvas": "#c:fabric_hemp", "leather": "#c:leathers", "glass": "#c:glass_blocks",
    "red": "#c:dusts/redstone", "grip": IE + "wooden_grip",
    "lv": IE + "wirecoil_copper", "mv": IE + "wirecoil_electrum",
    "hv": IE + "wirecoil_steel", "signal": IE + "wirecoil_redstone",
    "wrap": IE + "wirecoil_copper_ins", "jacket": IE + "wirecoil_electrum_ins",
    "node": IE + "connector_redstone", "lamp": IE + "light_bulb",
}
for _key, _tag in {"p": "plates", "w": "wires", "r": "rods", "i": "ingots",
                   "s": "sheetmetals", "n": "nuggets", "d": "dusts"}.items():
    for _metal in ("iron", "steel", "copper", "silver", "electrum", "constantan", "nickel",
                   "aluminum", "lead", "treated_wood", "plastic", "netherite"):
        PARTS[_key + "_" + _metal] = "#c:" + _tag + "/" + _metal


def ident(name):
    return PARTS.get(name, name if ":" in name else IE + name)


def ingredient(name):
    value = ident(name)
    if value.startswith("#"):
        return {"tag": value[1:]}
    return {"item": value}


def split_amount(token):
    count, sep, name = token.partition("*")
    return (name, int(count)) if sep else (token, 1)


def sized(token):
    name, count = split_amount(token)
    return {"basePredicate": ingredient(name), "count": count}


def stack(token):
    name, count = split_amount(token)
    return {"id": ident(name), "count": count}


def build(jar, existing):
    result = {}

    def put(key, recipe):
        if key in existing or key in result or jar.get(key) == recipe:
            raise ValueError(key)
        result[key] = recipe

    def craft(name, rows, names):
        # 沿用原配方的序列化器、复制槽、转向、条件和输出组件。@x 复用复杂输入。
        key = name if ":" in name else IE + "crafting/" + name
        recipe = deepcopy(jar[key])
        base = recipe.get("baseRecipe", recipe)
        assert base["type"] in ("minecraft:crafting_shaped", IE+"turn_and_copy", IE+"shaped_fluid"), key
        pattern = rows.replace(".", " ").split("/")
        symbols = list(dict.fromkeys("".join(pattern).replace(" ", "")))
        assert len(set(map(len, pattern))) == 1 and len(pattern) <= 3 and len(pattern[0]) <= 3, key
        assert len(symbols) == len(names.split()), (key, symbols, names)
        base["pattern"] = pattern
        base["key"] = {s: base["key"][mat[1:]] if mat.startswith("@") else ingredient(mat)
                       for s, mat in zip(symbols, names.split())}
        put(key, recipe)

    def print_parts(name, inputs):
        key = IE + "blueprint/" + name
        recipe = deepcopy(jar[key])
        recipe["inputs"] = [sized(t) for t in inputs.split()]
        assert len(recipe["inputs"]) <= 6
        put(key, recipe)

    # 压机与装配台。用可手制的量规校准模具，不拿同一模具的机加工产品做前置。
    print_parts("mold_rod", "3*p_steel wirecutter r_steel")
    print_parts("mold_wire", "3*p_steel wirecutter w_copper")
    print_parts("mold_gear", "3*p_steel wirecutter gear")
    print_parts("mold_bullet_casing", "3*p_steel wirecutter empty_casing")
    print_parts("mold_packing_4", "3*p_steel wirecutter minecraft:crafting_table 2*r_iron")
    print_parts("mold_packing_9", "3*p_steel wirecutter minecraft:piston drive")
    print_parts("mold_unpacking", "3*p_steel wirecutter minecraft:sticky_piston gear")
    print_parts("electron_tube", "glass p_nickel w_copper red w_lead")
    print_parts("circuit_board", "p_plastic p_copper w_electrum")
    print_parts("component_electronic_adv", "board 2*tube w_aluminum contact")
    print_parts("light_bulb", "glass i_copper #c:paper w_steel minecraft:bamboo")
    # 首座高速线的两件蓝图架可用手制马达和基础电容，装配器和合金炉都能批量补货。
    craft("blueprint_shelf", "RSR/WMW/PBP", "r_steel drive timber oritech:motor p_steel enderio:basic_capacitor")
    craft("screwdriver", "..R/.P./W..", "r_iron p_iron r_treated_wood")
    craft("maintenance_kit", "SCG/FFF/.L.", "screwdriver wirecutter gear canvas leather")
    craft("toolbox", "APA/RCR/AGA", "p_aluminum grip #c:dyes/red crate gear")
    craft("sample_drill", ".F./SGS/LPL", "steel_fence steel_scaffolding_standard gear light pipe")
    craft(IP+"projector", "S../ILE/.TW", "glass i_iron lantern electronic p_copper timber")

    # 低压绕组用防腐芯和线绑扎，首台压机前可手剪铜线。中压再加触片。
    craft("wirecoil_copper", ".W./WSW/.WF", "w_copper r_treated_wood #c:strings")
    craft("wirecoil_electrum", ".W./WSW/.WC", "w_electrum r_treated_wood contact")
    craft("wirecoil_steel", "PWP/ASA/PWP", "n_steel w_steel w_aluminum r_steel")
    craft("wirecoil_redstone", "TWT/RSR/TWT", "n_copper w_aluminum red r_treated_wood")
    craft("wirecoil_electrum_ins", "FWF/WGW/FWF", "canvas mv slag_glass")
    craft("wirecoil_structure_rope", "FWF/WSW/FWF", "#c:fiber_hemp minecraft:string r_treated_wood")
    craft("wirecoil_structure_steel", ".W./WSW/PWP", "w_steel r_steel n_iron")
    craft("connector_structural", "PRP/.G./R.R", "i_steel r_steel gear")
    craft("connector_lv_relay", ".C./ITI/.C.", "i_copper insulator r_treated_wood")
    craft("connector_mv", ".E./ICI/IEI", "i_electrum insulator contact")
    craft("connector_mv_relay", ".E./IGI/.W.", "i_electrum insulator slag_glass w_electrum")
    craft("connector_hv", ".A./IGI/ICI", "i_aluminum insulator insulating_glass contact")
    craft("connector_hv_relay", "ASA/GCG/GAG", "i_aluminum r_steel @c contact")
    craft("connector_redstone", "NNN/IRI/.W.", "n_electrum insulator red w_copper")
    craft("coil_mv", "WWW/WGW/WWW", "mv gear")
    # 五机共用高压线圈。第一批航电板来自普通元件蓝图，独立于高速装配线。
    craft("coil_hv", "WMW/WDW/WBW", "hv oritech:magnetic_coil drive crust_to_cosmos:avionics_board")
    craft("transformer", "LMH/ICI/PGP", "connector_lv component_electronic connector_mv i_iron coil_mv p_iron relay")
    craft("transformer_hv", "LMH/GCG/PBP", "connector_mv seal connector_hv insulating_glass coil_hv p_steel relay")
    craft("breaker_switch", ".L./ICI/.R.", "minecraft:lever insulator i_copper relay")
    craft("current_transformer", "ICI/WVW/PEP", "insulator connector_mv wrap voltmeter i_iron electronic")
    craft("redstone_breaker", "HEH/IBI/.R.", "connector_hv electronic p_iron breaker_switch minecraft:repeater")
    craft("capacitor_lv", "CRC/ABA/.W.", "i_copper @r p_lead basic w_lead")
    craft("charging_station", "GPG/TET/WLW", "glass p_iron tube relay timber coil_lv")
    craft("electromagnet", "IRI/WCW/PEP", "i_iron r_steel lv contact p_iron electronic")
    craft("tesla_coil", "PWP/AGA/BCB", "p_aluminum hv advanced gear coil_mv capacitor_hv")
    craft("windmill_sail", "FFF/FRF/SFS", "canvas r_treated_wood minecraft:string")
    craft("waterwheel_segment", ".S./SBS/BCB", "r_treated_wood timber n_copper")
    craft("watermill", ".W./WGW/.W.", "waterwheel_segment drive")
    craft(IM+"nichrome_wire_coil", ".N./NSN/BNB", IM+"wire_nichrome r_steel brick")
    craft(IM+"aluminum_conductor_steel_reinforced", ".A./PSP/.A.", "w_aluminum n_steel w_steel")

    # 信号取样、联锁和反馈，传感器在计时和分批之前即可单独安装。
    craft("connector_bundled", "AWA/WNW/AWA", "w_aluminum signal node")
    craft("connector_probe", ".G./ETE/.N.", "#c:glass_panes electronic tube node")
    craft("redstone_state_cell", "NTN/.R./.S.", "node tube relay p_iron")
    craft("redstone_timer", "NTN/ECE/.R.", "node tube electronic minecraft:clock relay")
    craft("redstone_switchboard", "NWN/PEP/LSL", "node signal p_steel electronic minecraft:lever redstone_state_cell")
    craft("circuit_table", "SSS/ETD/PBP", "#immersiveengineering:treated_wood_slab electronic craftingtable screwdriver p_copper light")
    craft("logic_unit", "TNT/EWE/PRP", "tube node electronic basic p_iron relay")
    craft("machine_interface", "WRW/ABA/PNP", "w_aluminum red advanced basic p_steel connector_probe")
    craft("siren", ".P./PGP/NRN", "p_iron gear node relay")
    craft("item_batcher", "GHG/EBE/.N.", "gear hatch electronic basic node")
    craft("turntable", "PGP/WBW/.R.", "p_iron gear lv basic relay")
    craft("electric_lantern", "IPI/GLG/IWI", "n_iron p_iron #c:glass_panes lamp wrap")
    craft("floodlight", "GLG/SMS/IRI", "#c:glass_panes lamp p_silver gear i_iron relay")
    craft("fluorescent_tube", "WGW/DED/WGW", "w_aluminum glass #c:dusts/glowstone graphite_electrode")
    craft("cagelamp", "IGI/WLW/IRI", "n_iron glass w_copper lamp red")

    # 管件沿用每八根六铁板及原容器回收量，阀体由传动件驱动。
    craft("fluid_pump", "IRI/IGI/PPP", "p_iron relay gear pipe")
    craft("pipe_valve", ".L./PGP/CRC", "minecraft:lever pipe gear r_iron red")
    craft("fluid_placer", "IBI/BPB/IBI", "p_iron minecraft:iron_bars pipe")
    craft("wooden_barrel", "SSS/W.W/WRW", "#immersiveengineering:treated_wood_slab timber r_iron")
    craft("metal_barrel", "SSS/IPI/III", "slab_sheetmetal_iron s_iron pipe")
    craft("jerrycan", "RPI/IBI/III", "r_iron pipe p_iron minecraft:bucket")
    craft("radiator", "ICI/PWP/ICI", "s_steel p_constantan pipe @b")
    craft("furnace_heater", "PWP/WSW/BRB", "p_copper lv s_iron brick relay")
    craft("blastfurnace_preheater", "IPI/CRC/IHI", "s_iron pipe p_constantan brick furnace_heater")
    craft("hatch", "IRI/RGR/IRI", "p_iron r_iron gear")
    craft("strip_curtain", "RPR/FFF/FFF", "#c:rods/all_metal p_iron hemp_fabric")
    craft("conveyor_dropper", "IBI/.H.", "@t belt hatch")
    craft("conveyor_extract", ".S./WCG/.R.", "strip_curtain basic belt gear relay")
    craft("conveyor_vertical", "BI/BG/BI", "belt @i gear")
    craft("conveyor_splitter", "BIB/.B./.R.", "belt i_iron relay")
    craft("conveyor_redstone", "BR/TC", "belt relay minecraft:redstone_torch node")
    craft("reinforced_crate", "WPW/RCR/WHW", "timber p_steel r_steel crate hatch")
    craft("cloche", "GLG/GPG/IBI", "glass lamp pipe gear basic")
    craft("fiberboard", "WWW/WRW/WFW", "#c:dusts/wood @b #c:fiber_hemp")
    craft("ersatz_leather", "FFF/FHF/FSF", "canvas minecraft:honeycomb minecraft:string")
    craft(IP+"ersatz_leather", "FFF/SWS/FFF", "canvas #c:wax/paraffin #c:fiber_hemp")
    craft(IP+"oil_can", "RPD/IBI/III", "r_iron pipe #c:dyes/red p_iron minecraft:bucket")
    craft(IP+"upgrade_icebreaker", "PIP/IBI/.D.", "p_steel i_steel #c:storage_blocks/steel drive")
    craft(IP+"upgrade_reinforced_hull", "PSP/PBP/PRP", "p_steel s_steel #c:storage_blocks/steel r_steel")
    craft(IP+"upgrade_rudders", "RGR/I.I/I.I", "r_iron gear p_iron")
    craft(IP+"upgrade_tank", "IPI/IBI/.V.", "p_iron pipe metal_barrel pipe_valve")
    craft(IP+"upgrade_paddles", "W.W/RGR/W.W", "timber r_treated_wood gear")

    # 可替换钻头、油路与便携电源。工具改装仍由 IE 负责，不靠合成重置耐久。
    craft("wooden_grip", "TW/CT/TT", "r_treated_wood leather n_copper")
    craft("drill", ".PG/.HG/C.R", "pipe grip heavy gear relay")
    craft("drillhead_iron", "..I/.IP/BGI", "i_iron p_iron #c:storage_blocks/iron gear")
    craft("buzzsaw", "SRG/.HG/.P.", "r_steel gear grip heavy pipe")
    craft("sawblade", "IPI/PGP/IPI", "i_steel p_steel gear")
    craft("rockcutter", "DPD/PSP/DPD", "#c:gems/diamond p_steel sawblade")
    craft("toolupgrade_buzzsaw_spareblades", "RWR/FCF/RWR", "r_iron timber #c:fiber_hemp leather")
    craft("toolupgrade_drill_capacity", "DPD/SVS/SSS", "#c:dyes/red pipe p_steel pipe_valve")
    craft("toolupgrade_drill_waterproof", "DID/IFI/.IP", "#c:dyes/blue p_iron ersatz_leather pipe")
    craft("toolupgrade_drill_damage", ".SI/IG.", "p_steel i_steel gear")
    craft("toolupgrade_drill_fortune", "AIC/IAI/PPG", "@a p_steel contact pipe drive")
    craft("toolupgrade_drill_lube", ".I./IOI/.VP", "p_iron @o pipe_valve pipe")
    craft(IP+"toolupgrade_drill_lube", ".I./IOI/.GP", "p_iron @o gear pipe")
    craft("chemthrower", "PTG/.HG/VB.", "pipe toolupgrade_drill_waterproof grip heavy pipe_valve minecraft:bucket")
    craft("toolupgrade_chemthrower_focus", ".S./PGP/.V.", "p_steel pipe gear pipe_valve")
    craft("toolupgrade_chemthrower_multitank", ".P./TGT/.V.", "pipe toolupgrade_drill_capacity gear pipe_valve")
    craft("earmuffs", ".R./RFR/W.W", "r_iron canvas #minecraft:wool")
    craft("glider", "FSF/RCR/FRF", "canvas wirecoil_structure_rope r_aluminum minecraft:leather_chestplate")
    craft("skyhook", "ISI/.GC/.W.", "i_steel wirecoil_structure_steel gear relay grip")
    craft("toolupgrade_skyhook_insulation", "PWP/RGR", "p_plastic wrap r_aluminum grip")
    craft("toolupgrade_skyhook_mace", ".N./.GN/N.R", "i_netherite drive r_steel")
    craft("toolupgrade_skyhook_slope", "SWS/GEG/.R.", "r_steel lv drive electronic relay")
    craft("powerpack", "SRS/CLC/WEW", "r_treated_wood r_steel connector_lv leather wrap electronic")
    craft("toolupgrade_powerpack_antenna", ".R./WAW/.C.", "r_aluminum w_aluminum connector_lv_relay connector_lv")
    craft("toolupgrade_powerpack_induction", "WTW/CEC/.R.", "jacket tube contact electronic relay")
    craft("toolupgrade_powerpack_magnet", "SIS/WMW/.E.", "r_steel i_iron lv electromagnet advanced")
    craft("toolupgrade_powerpack_tesla", "PPP/WFW/CEC", "p_aluminum mv treated_fence contact advanced")

    # 工厂防护和野外成套装备。保留枪架总装、染色、特殊弹药及组件匹配逻辑。
    craft("razor_wire", "WSW/WFW/PSP", "wire_steel wirecoil_structure_steel treated_fence p_steel")
    craft("gunpart_barrel", "..H/.R./IP.", "#immersiveengineering:tools/hammers r_steel i_steel p_steel")
    craft("gunpart_drum", ".P./PRP/.PC", "p_steel r_steel n_copper")
    craft("gunpart_hammer", "IIF/.R./.P.", "i_steel minecraft:flint r_steel p_steel")
    craft("empty_casing", "P.P/PNP/.P.", "p_copper n_iron")
    craft("empty_shell", "FPF/RCR/.P.", "#c:paper p_copper #c:dyes/red #c:fiber_hemp")
    craft("speedloader", "PRP/RGR/.C.", "p_plastic r_iron gear contact")
    craft("toolupgrade_revolver_bayonet", "SWR/.I.", "sword_steel w_copper r_steel i_steel")
    craft("toolupgrade_revolver_electro", "RTR/WCW", "r_steel tube w_copper contact")
    craft("toolupgrade_revolver_magazine", "PWP/PGP/.D.", "p_steel w_copper gear gunpart_drum")
    craft("railgun", "SCS/MAG/.HG", "i_steel coil_mv electromagnet advanced grip capacitor_hv")
    craft("toolupgrade_railgun_capacitors", "SPS/WCW/SPS", "i_steel p_constantan jacket capacitor_lv")
    craft("toolupgrade_railgun_scope", "RGR/.S./.C.", "r_steel #c:glass_panes minecraft:spyglass contact")
    craft("shield", "PWP/PCP/PGP", "p_steel timber minecraft:shield grip")
    craft("toolupgrade_shield_flash", "PLP/.R.", "p_silver lamp relay")
    craft("toolupgrade_shield_magnet", "ILI/CMC/.R.", "i_iron leather coil_lv electromagnet relay")
    craft("toolupgrade_shield_shock", "CRC/CEC/CRC", "connector_lv r_iron electronic")
    craft("turret_chem", "GSM/ART/PCP", "chemthrower toolupgrade_railgun_scope metal_barrel advanced logic turntable pipe control")
    craft("turret_gun", "GSM/ART/.C.", "revolver toolupgrade_railgun_scope toolupgrade_revolver_magazine advanced logic turntable control")

    # 油品分流。保留每 12000 mB 原油出 2000 mB 润滑油及 2 石蜡的原路线。
    # 精炼机催化剂只作匹配，混合机的固体则会消耗。硝酸盐沿用 IT 专用酸标签。
    def adjust(key, **attrs):
        row = deepcopy(jar[key])
        row.update(attrs)
        put(key, row)

    def mix(key, tokens):
        adjust(key, inputs=[sized(t) for t in tokens.split()])

    mix(IE+"mixer/herbicide", "#c:dusts/sulfur #c:dusts/copper #c:dusts/saltpeter")
    mix(IE+"mixer/concrete", "2*#c:sands #c:gravels #c:clay #c:slag")
    mix(IP+"mixer/napalm", "3*#c:dusts/aluminum "+IP+"bitumen")
    mix(IT+"mixer/crude_nitrate", "4*#c:dusts/saltpeter #c:dusts/coal_coke")
    mix(IT+"mixer/gravel_slurry", "3*#c:gravels #c:slag")
    adjust(IP+"refinery/gasoline", catalyst=ingredient("p_nickel"))
    adjust(IE+"refinery/high_power_biodiesel", catalyst=ingredient("p_constantan"))
    adjust(IE+"bottling/grindingdisk", inputs=[sized(t) for t in
           "mold_gear 6*#c:dusts/aluminum 4*#c:fiber_hemp canvas".split()])
    adjust(IE+"bottling/empty_shell", inputs=[sized(t) for t in
           "mold_bullet_casing 3*n_copper #c:paper".split()])
    # 石油焦粉压榨带出少量含硫柴油，接回脱硫支路。
    adjust(IP+"squeezer/graphite_dust", fluid={"id": IP+"diesel_sulfur", "amount": 40})

    def add(name, **row):
        put(CTC+"forge/"+name, row)

    def blend(name, fluid, volume, inputs, product, amount, energy):
        add("mix/"+name, type=IE+"mixer", fluid={"tag": fluid, "amount": volume},
            inputs=[sized(t) for t in inputs.split()], result={"id": product, "amount": amount}, energy=energy)

    # 蒸馏水替普通水弥补浸取损失，保留原本的水桶合成与常压搅拌。
    blend("electrolyte", IT+"distilled_water", 1000, "3*red", IE+"redstone_acid", 1000, 7200)
    blend("brine", IT+"distilled_water", 1000, "3*#c:dusts/salt", IT+"salt_slurry", 1000, 6400)
    blend("mineral_acid", IT+"distilled_water", 1000, "3*#c:dusts/sulfur", IT+"sulfuric_acid", 1000, 16000)
    blend("slag_grout", IT+"hot_water", 1000, "3*#c:sands 2*#c:slag #c:clay", IE+"concrete", 1000, 7200)

    def bath(name, fluid, volume, inputs, products):
        add("bath/"+name, type=IE+"bottling_machine", fluid={"amount": volume, "tag": fluid},
            inputs=[sized(t) for t in inputs.split()], results=[stack(t) for t in products.split()])

    # 用浸渍代替干裹。裸线拆包配方仍然一比一，不能少投线圈。
    bath("copper_insulation", "c:creosote", 250, "4*lv 2*canvas", "4*wrap")
    bath("medium_insulation", "c:phenolic_resin", 125, "4*mv canvas", "4*jacket")
    bath("matted_board", "c:phenolic_resin", 500, "5*#c:dusts/wood canvas", "6*fiberboard")
    bath("coated_curtain", "c:creosote", 250, "3*canvas 2*r_iron", "3*strip_curtain")
    bath("saltpeter_fertilizer", IT+"crude_nitrate", 250, "2*#c:slag #c:dusts/sulfur", "5*fertilizer")
    bath("acid_fertilizer", IT+"nitric_acid", 125, "#c:slag minecraft:bone_meal", "4*fertilizer")
    bath("graphite_rods", "c:phenolic_resin", 500, "mold_rod 4*dust_hop_graphite", "graphite_electrode mold_rod")
    bath("gasket", "c:plantoil", 250, "2*canvas 2*strip_curtain", "4*ersatz_leather")
    bath("drill_pump", "c:lubricant", 500, "pipe_valve 2*p_iron", "toolupgrade_drill_lube")
    bath("insulated_lining", "c:phenolic_resin", 500, "5*blastbrick 4*p_steel brick", "5*blastbrick_reinforced")

    # 高速装配线。每种工艺只设一套有效批量，输出配比与厂房中使用的数量相对照。
    def line(name, inputs, products, fluid, mb, energy, ticks):
        ins = [sized(t) for t in inputs.split()]
        outs = [stack(t) for t in products.split()]
        assert 1 <= len(ins) <= 6 and 1 <= len(outs) <= 2, name
        assert len({tuple(i["basePredicate"].items()) for i in ins}) == len(ins), name
        add("assembly/"+name, type=CTC+"precision_assembly", blueprint="components", inputs=ins,
            fluid_input={"fluid": fluid, "amount": mb}, outputs=outs, energy=energy, time=ticks)

    resin = IE+"phenolic_resin"
    acid = IE+"redstone_acid"
    creosote = IE+"creosote"
    lube = IP+"lubricant"
    distilled = IT+"distilled_water"
    # 标准件：装配台省钢，高速线进一步省铜，按批留库存。
    line("bushings", "8*p_iron 2*p_copper 2*r_iron", "4*gear", lube, 125, 18000, 90)
    line("shafts", "8*p_steel 2*p_copper 2*r_steel", "4*drive", lube, 250, 26000, 120)
    line("bearings", "6*p_iron 6*p_steel 3*p_copper wax", "3*gear 3*drive", creosote, 500, 32000, 140)
    line("valves", "4*glass 3*p_nickel 3*w_copper 3*w_lead", "12*tube", acid, 500, 18000, 100)
    line("filaments", "4*glass 2*w_steel 2*i_copper 2*minecraft:bamboo", "12*lamp", distilled, 250, 12000, 60)
    line("contacts", "4*fiberboard 3*#c:gems/quartz 4*w_electrum 4*w_copper", "4*electronic", acid, 500, 24000, 100)
    line("bakelite", "4*board 5*tube 3*contact 2*i_aluminum", "4*advanced", resin, 500, 36000, 140)
    line("base", "8*i_iron 6*timber 2*brick", "8*basic", creosote, 250, 16000, 80)
    line("light", "8*s_iron 3*gear 3*w_copper 2*basic", "8*light", lube, 250, 24000, 120)
    line("logic", "8*s_iron 4*w_copper 2*relay", "8*logic", acid, 500, 24000, 120)
    line("boiler_jacket", "8*s_copper 3*drive 4*contact 2*control 2*brick",
         "8*immersivetechnology:technology_engineering", distilled, 1000, 64000, 200)
    line("heaters", "6*p_copper 5*lv 2*s_iron 3*brick 2*relay", "2*furnace_heater", resin, 250, 20000, 100)
    line("preheat", "6*s_iron 2*furnace_heater 2*pipe 3*p_constantan 2*brick",
         "2*blastfurnace_preheater", lube, 250, 32000, 120)
    line("cooling", "8*s_steel 3*p_constantan 3*pipe", "8*radiator", distilled, 1500, 20000, 100)
    line("drive_train", "8*s_steel 5*coil_mv 2*drive 2*control", "8*generator", lube, 500, 56000, 200)
    line("thermopile", "4*i_steel 8*p_constantan 2*coil_lv 2*contact",
         "2*thermoelectric_generator", distilled, 500, 32000, 160)
    line("dynamos", "3*relay 2*gear 4*i_iron 2*coil_lv", "2*dynamo", lube, 250, 24000, 100)

    # 电网大单。高压分路受绝缘玻璃与控制单元约束，特高压和镍铬保留机芯。
    line("low_reel", "16*w_copper 3*r_treated_wood canvas", "16*lv", creosote, 250, 10000, 64)
    line("medium_reel", "16*w_electrum 3*r_treated_wood 2*contact", "16*mv", resin, 250, 16000, 80)
    line("armored_reel", "8*w_steel 8*w_aluminum 3*r_steel", "16*hv", lube, 250, 20000, 80)
    line("signal_reel", "8*w_aluminum 3*r_treated_wood 8*n_copper", "16*signal", acid, 500, 16000, 80)
    line("wire_rope", "16*w_steel 3*r_steel 4*n_iron", "16*wirecoil_structure_steel", lube, 250, 16000, 80)
    line("transmission", "8*immersive_mechanical:aluminum_conductor_steel_reinforced 2*hv 2*contact 2*insulator insulating_glass i_aluminum",
         "8*immersive_mechanical:ehv_wire_coil 2*connector_hv", resin, 250, 24000, 120)
    line("copper_core", "28*lv 4*i_iron 2*canvas", "4*coil_lv", creosote, 500, 24000, 100)
    line("medium_core", "28*mv 4*gear 2*insulating_glass", "4*coil_mv", resin, 500, 32000, 128)
    line("steel_core", "20*hv 4*drive 3*oritech:magnetic_coil 3*crust_to_cosmos:avionics_board 2*brick",
         "4*coil_hv", lube, 500, 40000, 160)
    line("resistance_ribbon", "16*immersive_mechanical:wire_nichrome 4*r_steel 4*brick",
         "16*immersive_mechanical:nichrome_wire_coil", distilled, 500, 32000, 128)
    line("kiln", "28*immersive_mechanical:nichrome_wire_coil 4*oritech:machine_core_2 2*brick",
         "4*immersive_mechanical:coil_nichrome", resin, 1000, 64000, 200)
    line("low_span", "8*i_copper 9*insulator 2*r_treated_wood",
         "8*connector_lv 8*connector_lv_relay", creosote, 250, 12000, 80)
    line("medium_span", "5*i_electrum 8*insulator 2*contact slag_glass",
         "8*connector_mv 8*connector_mv_relay", resin, 250, 18000, 90)
    line("high_span", "5*i_aluminum 8*insulator 2*insulating_glass 2*contact 3*slag_glass r_steel",
         "8*connector_hv 8*connector_hv_relay", resin, 500, 24000, 100)
    line("grid_expansion", "2*connector_hv 2*connector_hv_relay 3*insulating_glass 2*oritech:machine_core_2 2*contact 2*p_steel",
         "2*immersive_mechanical:connector_ehv 2*immersive_mechanical:connector_ehv_relay", resin, 250, 24000, 120)
    line("lv_cells", "8*i_copper 7*p_lead 4*basic 3*w_lead", "4*capacitor_lv", acid, 3000, 30000, 120)
    line("mv_cells", "8*i_electrum 4*p_nickel 4*p_iron 4*basic 3*contact", "4*capacitor_mv", acid, 3000, 42000, 160)
    line("hv_cells", "8*i_aluminum 4*p_aluminum 4*#c:plates/hop_graphite 4*light 3*control enderio:basic_capacitor",
         "4*capacitor_hv", acid, 3000, 64000, 200)
    line("battery_bank", "8*s_steel 7*capacitor_hv 2*enderio:void_chassis 2*contact",
         "2*immersive_mechanical:large_battery_core", acid, 1500, 80000, 240)
    line("step_down", "2*coil_mv 2*connector_mv 2*connector_lv 2*electronic 2*relay 4*p_iron",
         "2*transformer", lube, 250, 30000, 120)
    line("grid_supply", "2*coil_hv 2*connector_hv 2*connector_mv 2*seal 3*insulating_glass 2*relay",
         "2*transformer_hv", lube, 500, 48000, 160)

    # 信号与操作台。端子、定时和传感分开，控制柜接回不同车间。
    line("signal_jacks", "12*n_electrum 6*insulator 4*w_copper", "16*node", acid, 500, 12000, 80)
    line("multicore", "6*w_aluminum 6*signal 2*node", "2*connector_bundled", resin, 125, 12000, 80)
    line("detectors", "4*node 4*#c:glass_panes 4*tube 6*electronic", "4*connector_probe", acid, 250, 18000, 90)
    line("feedback", "2*connector_probe 3*advanced 2*basic 4*w_aluminum 2*p_steel",
         "2*machine_interface", acid, 250, 30000, 100)
    line("latches", "6*node 4*tube 3*relay 4*p_iron", "4*redstone_state_cell", resin, 250, 16000, 80)
    line("timers", "4*node 2*tube 3*electronic 2*minecraft:clock 2*relay", "2*redstone_timer", resin, 250, 16000, 80)
    line("relay_panels", "4*node 2*signal 3*p_steel 2*electronic 2*redstone_state_cell 4*minecraft:lever",
         "2*redstone_switchboard", resin, 250, 22000, 100)
    line("logic_rack", "6*tube 4*node 6*electronic 4*basic 6*p_iron 3*relay", "4*logic_unit", acid, 500, 32000, 128)
    line("disconnects", "2*breaker_switch 3*p_iron 2*minecraft:repeater 4*connector_hv 2*electronic",
         "2*redstone_breaker", acid, 500, 24000, 100)
    line("alarms", "6*p_iron 2*gear 3*node 2*relay", "2*siren", resin, 250, 18000, 90)
    line("coils", "4*i_iron 2*r_steel 3*lv 2*contact 4*p_iron 2*electronic", "2*electromagnet", resin, 250, 16000, 80)
    line("grow_lamps", "8*lamp 8*wrap 6*p_iron 12*#c:glass_panes 16*n_iron", "8*electric_lantern", resin, 250, 20000, 100)
    line("reflectors", "2*lamp 3*p_silver 2*gear 4*#c:glass_panes 2*relay 4*i_iron", "2*floodlight", resin, 250, 24000, 120)
    line("seedbeds", "8*glass 2*lamp 2*pipe 3*gear 2*basic", "2*cloche", distilled, 1000, 24000, 120)

    # 管网和输送。牵引带逐条扣除；中转和限流消耗的控制件不从成品返还。
    line("pump_pair", "6*p_iron 2*relay 2*gear 5*pipe w_copper", "2*fluid_pump", lube, 250, 18000, 100)
    line("metering", "6*p_iron 2*node 4*pipe 2*gear 2*relay", "4*immersivetechnology:valve_fluid", lube, 250, 20000, 100)
    line("regulators", "6*p_iron 2*node 4*belt 2*gear 2*relay", "4*immersivetechnology:valve_limiter", lube, 250, 20000, 100)
    line("load_switch", "6*p_steel 2*node 4*connector_hv 2*drive 2*control",
         "4*immersivetechnology:valve_load", resin, 500, 32000, 128)
    line("belt", "4*ersatz_leather 4*i_iron 2*red canvas", "16*belt", lube, 250, 16000, 80)
    line("extractors", "4*strip_curtain 4*basic 4*belt 3*gear 3*relay", "4*conveyor_extract", lube, 250, 24000, 120)
    line("dividers", "12*belt 3*i_iron 3*relay", "12*conveyor_splitter", lube, 250, 16000, 90)
    line("hoists", "12*belt 6*r_iron 3*gear", "12*conveyor_vertical", lube, 250, 18000, 100)
    line("gates", "4*belt 3*relay 4*minecraft:redstone_torch 3*node", "4*conveyor_redstone", resin, 250, 20000, 100)
    line("trapdoors", "6*p_iron 3*r_steel 2*gear 2*belt", "2*conveyor_dropper", lube, 125, 14000, 80)
    line("weighing", "3*gear 2*hatch 3*electronic 2*basic 2*node", "2*item_batcher", lube, 250, 24000, 120)
    line("slewing", "4*p_iron 2*gear 3*lv 2*basic 2*relay", "2*turntable", lube, 250, 16000, 80)
    line("charging", "4*glass 2*p_iron 3*tube 2*relay 4*timber 2*coil_lv", "2*charging_station", acid, 250, 20000, 100)
    line("cutters", "4*i_steel 3*p_steel gear", "sawblade", lube, 250, 16000, 80)
    line("agitator", "2*steel_fence 3*steel_scaffolding_standard 2*gear 4*light 2*pipe",
         "2*sample_drill", lube, 500, 32000, 160)
    line("sails", "18*canvas 4*r_treated_wood 6*minecraft:string", "4*windmill_sail", creosote, 500, 14000, 100)
    line("blades", "20*timber 24*r_treated_wood", "8*windmill_blade", creosote, 500, 14000, 100)
    line("paddles", "20*#immersiveengineering:treated_wood_slab 10*r_treated_wood 4*n_copper", "4*waterwheel_segment", creosote, 250, 12000, 100)


    # 蒸汽回收和石化联产。热水来自换热器，蒸馏和锅炉仅回收其中一部分焓。
    def copy_process(name, source, **changes):
        row = deepcopy(jar[source])
        row.update(changes)
        put(CTC+"forge/"+name, row)

    copy_process("heat/condensate", IT+"distiller/water", inputTag=IT+"hot_water",
                 result={"id": distilled, "amount": 600}, chance=0.25, energy=12000)
    copy_process("heat/reheat", IT+"heat_exchanger/water_fluegas", input0Tag=IT+"hot_water",
                 output0={"id": IT+"steam", "amount": 475})
    copy_process("heat/hot_gravel", IT+"heat_exchanger/water_fluegas", input0Tag=IT+"gravel_slurry",
                 input0Amount=1000, output0={"id": IT+"heated_gravel_slurry", "amount": 500}, energy=2400)
    copy_process("heat/hot_salt", IT+"heat_exchanger/water_fluegas", input0Tag=IT+"salt_slurry",
                 input0Amount=1000, output0={"id": IT+"heated_salt_slurry", "amount": 500}, energy=2400)
    copy_process("heat/solar_hot_water", IT+"solar_tower/water", inputTag=IT+"hot_water",
                 output={"id": IT+"steam", "amount": 475}, requiredTemp=550.0)
    copy_process("refinery/steam_coke", IP+"coking/petcoke", inputfluid={"tag": IT+"steam", "amount": 250},
                 resultfluid={"amount": 36, "id": IP+"diesel_sulfur"})
    copy_process("refinery/resin", IE+"refinery/resin", catalyst=ingredient("p_nickel"),
                 input1={"amount": 8, "tag": "c:benzol"}, result={"amount": 10, "id": resin})
    copy_process("refinery/acetaldehyde", IE+"refinery/acetaldehyde",
                 input1={"amount": 4, "tag": IT+"steam"}, result={"amount": 9, "id": IE+"acetaldehyde"})
    # 机壳及面板保留原条件，核材本身与燃料元件不予放大。
    line("solar_rack", "12*#c:glass_panes/colorless 6*immersivetechnology:technology_engineering 5*#c:dusts/coal_coke 3*oritech:machine_core_2",
         "12*immersivetechnology:solar_panel", resin, 500, 64000, 200)
    line("panel_lining", "12*#immersivetechnology:coke_brick 12*p_steel 2*brick",
         "12*immersivetechnology:reinforced_coke_brick", creosote, 1000, 36000, 140)
    for name, original in (("boiler_jacket", "technology_engineering"), ("panel_lining", "reinforced_coke_brick"),
                           ("solar_rack", "solar_panel")):
        result[CTC+"forge/assembly/"+name]["neoforge:conditions"] = deepcopy(
            existing[IT+"crafting/"+original]["neoforge:conditions"])

    line("service_wiring", "2*coil_lv 2*gear 4*wrap 4*connector_lv 2*relay 2*electronic",
         "2*electromagnet 2*breaker_switch", acid, 250, 24000, 120)
    line("field_service", "2*grip heavy gear pipe relay 2*p_iron",
         "drill toolupgrade_drill_lube", lube, 1000, 24000, 120)
    line("washdown", "4*p_iron pipe 2*ersatz_leather #c:dyes/blue 2*canvas",
         "toolupgrade_drill_waterproof earmuffs", creosote, 250, 12000, 80)
    line("lathe", "4*r_steel 2*gear 2*grip heavy pipe 4*p_steel",
         "buzzsaw sawblade", lube, 500, 32000, 120)
    line("insulated_pack", "2*r_steel 3*connector_lv 2*wrap electronic leather r_aluminum",
         "powerpack toolupgrade_powerpack_antenna", resin, 250, 30000, 120)

    return result
