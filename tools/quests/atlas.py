"""Sections describe processes. Source coordinates are hints, never permanent quest identity."""
from collections import defaultdict
if __package__:
    from .routing import layout
else:
    from routing import layout


# The last element is an existing source node whose item supplies the icon.
GUIDES = 4
GROUP_ORDER = (GUIDES, 1, 2, 3)
PAGES = [
    (0, "welcome", "欢迎来到地壳与星海", "先读指南，再从地面时代的第一章出发。", "g_0600"),
    (1, "works", "从燧石到控制单元", "找浅矿、炼钢、接通低压电网，用第一台冲压机做出工业控制单元。", "ground_exit"),
    (1, "ritual", "精魂与灌注", "先取神圣金开动发电机，再把魂染钢送入再构机外壳和首件控制单元。", "ritual_plate"),
    (1, "minerals", "矿物精炼", "从矿脉到精矿，分出铂族副产物，为钨炉衬和钛板备料。", "g_0202"),
    (1, "steel", "钢厂与石油化工", "钢材先扩产，接着用石蜡和成套模具供应下一批控制单元。", "g_0325"),
    (1, "workshop", "作坊与运输", "加工三钛合金、晾晒皮革，给料仓和货运线批量备件。", "workshop_board"),
    (1, "roots", "农场、油坊与再构", "让循环和实用拓展接管收获、压榨、结晶与打包。", "ground_harvest"),
    (1, "stock", "仓储与车间配送", "从第一组抽屉和仓库终端开始，安排传送、过滤和抽取。", "g_0405"),
    (2, "avionics", "航天车间", "从工业控制单元出发，分头准备线圈、树脂、导体和密封件。", "l_board"),
    (2, "heavy", "重型工厂与配电", "装配、冲压、储能、高压加工和联合选矿可按车间瓶颈分别扩建。", "l_line"),
    (2, "solar", "供能与晶体", "先稳定供应充能钢，再让晶体、燃液和光伏承担大功率用电。", "solar_steel"),
    (2, "pneumatic", "气动装配与回收", "从气源、胶乳到印刷电路，给精密装配机供应面板。", "press_board"),
    (2, "logic", "计量、分拣与管廊", "给固体和流体分配去向，用库存信号和时序器控制送料。", "logic_sequencer"),
    (2, "network", "压印与自动合成", "给制导计算机压出第一枚处理器，再把样板接入工厂。", "l_me"),
    (2, "spirit", "幽冥与生物工厂", "从精魂部件到生物模拟、附魔和经验回收。", "spirit_hopper"),
    (2, "launch", "发射场与月面往返", "组装火箭、备氧、登月，带回样本后分离月壤精矿。", "l_engine"),
    (3, "return", "月样与并行加工", "把月面带回的材料送入原子锻造和灌注线，扩建低温与并行设备。", "s_contact"),
    (3, "atom", "裂变、同位素与聚变", "先备化工原料，再接通冷却和废料处理。聚变可留到后面。", "stellar_exit"),
    (3, "matter", "物质网络与引力工程", "刻录矩阵、调剂备件，给分离阵列供应磁体与力场组件。", "matter_matrix"),
    (3, "reef", "遥测与小行星采矿", "组装卫星与共振探头，等待矿船返航，再从矿样中提炼龙精矿。", "reef_ore"),
    (3, "power", "龙能储电与恒星供能", "用稳定器与能量塔搭好蓄电站，让戴森阵列和聚变反应堆接力供电。", "power_receiver"),
    (3, "mill", "电磁分离与等离子精炼", "分离四种氧化物，先造精炼塔，再为两枚远征核心各铸一枚坯料。", "mill_separator"),
    (3, "quantum", "量子合金与远程装配", "聚合一炉量子合金板，给两枚远征探头各留一块。", "quantum_exit"),
    (3, "orbit", "空间站与星际跃迁", "部署空间站，确认气密与供电后启动第一次跃迁。", "orbital_pack"),
    (3, "astro", "轨道货运与激光采矿", "接收卫星供电，锚定货运电梯，在空间站采样并携带样本返回。", "astro_exit"),
    (3, "cosmos", "虚空采晶与远征总装", "让晶体矿机、聚合注入器和扩展合成台共同交付两枚远征核心。", "cosmos_exit"),
    (3, "deep", "星海铸造与创造设备", "三次远征的回货用于星海铸造核心。通关后，保留核心继续制造创造设备。", "deep_exit"),
    (GUIDES, "market", "商店与野外电台", "用钱币添置补给，交付多余的物资赚取钱币。", "guide_shop"),
    (GUIDES, "tools", "实用工具与行装", "从随身背包到装配工具，按需挑选。各项工具沿用所在时代的前置与补给。", "g_0414"),
    (GUIDES, "energy_map", "全厂供电图", "从地面工坊到深空基地，按电源、输配和故障排查分头查找。", "grid_furnator"),
]


def file_stage(key, group):
    # Keep the original chapter file, chapter ID, links and image IDs.
    return 2 if key == "energy_map" else group


def filename(key, group):
    return "ctc_welcome" if not group else f"ctc_{file_stage(key, group):02}_{key}"


# Each source may have different progression gates. Keep early logistics separate
# from launch-era distribution so the first factory never needs the late network.
PARTS = {
    "works":"welcome works", "minerals":"minerals geo", "steel":"utilities gearing", "ritual":"ritual",
    "workshop":"workshop matter_1", "stock":"auxiliary", "roots":"roots_1 roots_2",
    "avionics":"launch_1 arc_1 arc_2 arc_4 arc_5 matter_2 beam_1", "heavy":"forge refining_1",
    "market":"market", "tools":"tools", "energy_map":"energy_map", "solar":"solar", "pneumatic":"press", "logic":"logic arc_3 atom_1 roots_3",
    "network":"aether", "spirit":"spirits spirit arc_6", "launch":"cargo launch_2",
    "return":"stellar_1 arc_7 aether_6 atom_2 refining solar_5", "atom":"stellar_2 atom beam_2",
    "matter":"matter", "mill":"mill", "quantum":"quantum", "astro":"astro", "power":"stellar_power",
    "reef":"deep_1 reef shipping", "orbit":"orbital", "cosmos":"cosmos cargo_5 cargo_6", "deep":"deep_2 infinity finale",
}
LOOKUP = {p:k for k,v in PARTS.items() for p in v.split()}
# Split long checklists into the orders the player will actually work through.
ORDERS = {
    ("ritual","采集与祭坛"): "g_0509 g_0510 g_0501 g_0511 g_0502 g_0512",
    ("ritual","两炉金属"): "g_0503 g_0504",
    ("ritual","精魂工坊"): "g_0513 g_0505 g_0514 g_0515 g_0516 spirit_calx spirit_silk spirit_spool spirit_bench",
    ("heavy","五座重型车间"): "l_line l_press l_bank l_vessel l_ore ref_line ref_press ref_bank ref_vessel ref_ore",
    ("network","第一台终端"): "l_inscriber l_logic l_me",
    ("launch","地面设施"): "l_projector l_structure l_pad l_builder l_seat l_fueling l_rolling l_sheets",
    ("launch","发动机与制导"): "l_precise l_whole l_track l_nav l_inertial l_servo l_hose l_titanium l_engine l_tanks",
    ("launch","发射与返航"): "l_launch l_luna l_sample l_return launch_exit l_upgrade l_relaunch",
    ("avionics","航天材料"): "l_stock l_frame l_fibre l_resin l_plastic l_goo l_ferricore l_solar l_processor l_board l_seal",
    ("return","锇与原子锻造"): "s_plan s_ingot s_contact s_laser s_gate s_forge s_wafer s_engine s_basic",
    ("return","灌注与电路"): "s_infuser s_shell s_enrich s_infused s_manifold s_advanced s_reinforced s_ae s_elite s_obsidian s_atomic s_parallel s_ultimate",
    ("atom","燃料与化工"): "s_yellow s_oxidizer s_fluorite s_rotary s_mix s_isotope s_powder s_separate s_chamber s_substrate s_hdpe s_solar",
    ("deep","三次远征"): "d_probe d_iron d_plate d_probe2 d_spectrum d_prism d_binary d_paired finale_rotor deep_exit",
    ("tools","背包与升级"): "g_0414 g_0415 g_0416 g_0417 g_0434 g_0435 g_0464",
    ("tools","随身行装"): "g_0418 g_0419 g_0420 g_0421 g_0436 g_0437 g_0438",
    ("tools","工地工具"): "g_0422 g_0423 g_0424 g_0425 g_0426",
    ("tools","防护与收纳"): "ritual_meter ritual_armor ritual_faraday ritual_sack ritual_void",
    ("tools","电钻与扩孔"): "g_0455 g_0456 solar_drill_core",
    ("tools","发射 · 检修"): "atom_driver atom_paxel",
    ("tools","深空 · 多用工具"): "atom_tool matter_tool",
    ("roots","收割与控制"): "g_0401 g_0402 g_0411 g_0439 g_0451 ground_harvest",
    ("roots","再构与菜籽油"): "g_0452 g_0321 g_0410 g_0407 g_0408 g_0453 g_0454",
    ("works","冲压与装配"): "g_0304",
    ("works","下矿与砌炉"): "g_0142 g_0143 g_0144",
    ("works","铁矿与工具"): "ground_hopper",
}
MOVE = {n:k for k,keys in ORDERS.items() for n in keys.split()}
TITLES = dict(launch_1="合金与机器", launch_2="供氧与推进剂",stellar_1="扩建与加速",
              stellar_2="反应堆与废料",deep_2="反物质与复制",deep_1="轨道测绘",
              cosmos_2="晶体与大型合成",cargo_6="扩展合成", aether_2="第一条总线",aether_3="驱动器与存储",
              arc_3="信号分流",geo_1="热力工程块", geo_2="高温炉衬")


def locate(part, title, q):
    name = q["id"]
    if name == "g_0600":
        return "welcome", ""
    if name in MOVE:
        group, label = MOVE[name]
        return group, (q.get("section") if name == "g_0304" else None) or label
    if part.startswith("forge_") and title == "机修班":
        return "tools", "发射 · 机修班"
    if part.startswith(("arc_", "solar_")) and q["_stage"] == 1:
        return "roots", title
    if part.startswith("refining_") and q["_stage"] == 3:
        return "return", title
    group = LOOKUP.get(part) or LOOKUP[part.rsplit("_",1)[0]]
    return group, q.get("section") or TITLES.get(part, title)


def home(quests):
    # Information is never on the critical path, and awards no XP.
    entry = next(q for q in quests if q["id"] == "g_0600")
    y = _home_y(-5.78)
    entry.update(x=0, y=y, icon="minecraft:compass", title="从这里出发", needs=[], text=[
        "挖沙砾收集燧石碎片，打树叶找木棍。木制和石制工具的原版配方已关闭，用燧石工具和马力砧板开工。",
        "点下方第一列的「从燧石到控制单元」。第一座工厂要能炼钢、供电、冲压，再交付工业控制单元。"])
    tips = [
        ("guide_rock", "immersivegeology:poor_ore_hematite", "在脚下找矿",
         "开局先找浅层贫矿。按当地地表或海床向下约 12～16 格，再横向开探巷。发现贫赤铁矿时，沿矿体找铜和铅。"),
        ("guide_jei", "minecraft:book", "看配方与去向",
         "鼠标指向物品时，默认按 R 看配方，按 U 看用途。遇到多台可用机器，比较每批产量和回收物，再决定先造哪一台。",
         "观察任务旁标有「点击查看搭建图」的机身可用来查结构，无需把整座机器收进背包。"),
        ("guide_routes", "minecraft:map", "读懂这本任务书",
         "按分区编号找工序。同一条产线从左向右读，上下两排是配套工序。圆形是通关步骤，齿轮表示多路汇合，菱形标记里程碑，圆角方块是选修。",
         "把鼠标移到任务上能看到远处的前置。每章上方左边返回首页，右边跳到相关章节。章节列表顶部的「实用指南」收录商店、工具和全厂供电图。"),
        ("guide_zoom", "minecraft:filled_map", "缩放任务图",
         "按住 Ctrl 滚动鼠标滚轮即可缩放任务图。先缩小看完整章节，再放大看任务和连线。"),
        ("guide_items", "minecraft:chest", "投料前先收进背包",
         "物品任务不会收走材料。先把物品放进背包，网络或机器里的库存不算。观察机器时，对准成型的机身一秒。",
         "生产和装备任务会发钱币与随机补给。背包留好空位，在「选择奖励」里点「领取所有奖励」。用 /ftbeconomy balance 查余额。",
         "主手拿商店，对空气右击买补给，潜行时对空气右击卖物资。详见「实用指南」里的「商店与野外电台」。"),
        ("guide_end", "crust_to_cosmos:stellar_foundry", "从月面到星海",
         "带回月球样本后，地面工厂还要供应空间站。登站并启动跃迁，汇合三次远征的回货，造出星海铸造核心即通关。创造设备是通关后的目标。"),
        ("guide_crew", "minecraft:spyglass", "结伴远航",
         "登月后由同一名玩家携带样本乘火箭返回主世界。跃迁时让需要记录这次飞行的队友先登站。出发前备好独立电源，跃迁途中太阳能板会停供。"),
    ]
    for (name,icon,label,*body),x in zip(tips,[-9,-6,-3,-12,3,6,9], strict=True):
        quests.append(dict(id=name, icon=icon, title=label, text=body, items=[{"check":True}], needs=[],
                           _stage=1, _source="tools/quests/atlas.py", x=x, y=y))


def home_columns():
    for col,era in enumerate(["Ⅰ　地面时代","Ⅱ　发射时代","Ⅲ　深空时代"],1):
        keys = [key for group,key,*_ in PAGES if group == col]
        if col == 1:
            keys += [None] + [key for group,key,*_ in PAGES if group == GUIDES]
        yield col,era,(col-2)*8.95,keys


def _home_y(y):
    # No autofocus on the index. Keep the extended chapter list centered at 0.
    rows = max(len(keys) for _,_,_,keys in home_columns())
    top = -8.2 - 3.75*3/7
    bottom = -2.95 + (rows-1)*1.2 + 1.12*3/7
    return round(y-(top+bottom)/2,2)


def arrange(rows):
    pages = {key:dict(key=key,title=title,subtitle=sub,icon_key=icon,quests=[],stage=stage,sections=defaultdict(list))
             for stage,key,title,sub,icon in PAGES}
    for part,title,q in rows:
        dest,section = locate(part,title,q)
        page = pages[dest]
        page["quests"].append(q)
        page["sections"][section].append(q["id"])
    home(pages["welcome"]["quests"])
    return pages


# Right-hand shortcut follows the next order, not the position in the sidebar.
NEXT = dict(works="ritual", ritual="avionics", minerals="launch", steel="heavy", workshop="roots", roots="stock", stock="logic",
            avionics="pneumatic", heavy="energy_map", energy_map="solar", solar="launch", pneumatic="launch", logic="network",
            market="tools", tools="energy_map", network="launch", spirit="pneumatic", launch="return", **{"return":"atom"},
            atom="matter", matter="reef", power="mill", mill="cosmos", quantum="orbit", reef="power", orbit="astro", astro="deep", cosmos="quantum", deep="orbit")


def decorations(key, page, pages):
    stage = page["stage"]
    if stage == 0:
        yield "home",0,_home_y(-8.2),30,3.75,"",None
        for col,era,x,keys in home_columns():
            yield "tab0",x,_home_y(-4.35),9.5,1.4,era,None
            for r,dest in enumerate(keys):
                y = _home_y(-2.95+r*1.2)
                if dest is None:
                    yield "tab0",x,y,9.5,1.12,"实用指南",None
                else:
                    tint = 2 if pages[dest]["stage"] == GUIDES else col
                    yield "tab"+str(tint),x,y,9.5,1.12,pages[dest]["title"],dest
    else:
        yield ("", "ground", "launch", "space", "home")[stage],5.5,-5.45,34.4,4.3,"",None
        yield "tab0",-5,-2.25,10.5,1.75,pages["welcome"]["title"],"welcome"
        yield "tab"+str(0 if stage == GUIDES else stage),5.5,-2.25,12,2,page["title"],None
        dest = NEXT[key]
        yield "tab0",16,-2.25,10.5,1.75,pages[dest]["title"],dest
        for label,x,y,w,tint in page["labels"]:
            yield "tab"+str(tint),x,y,w,round(w/6,3),label,None
