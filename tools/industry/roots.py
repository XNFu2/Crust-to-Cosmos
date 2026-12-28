"""地面副线和发射场备料。数据格式取自实例 Horse Powered 2.7.13、FD 1.3.4、
Cyclic 1.14.2、Iron Furnaces 4.3.2 的 recipe JSON。保留手磨、劈木、炉渣、
原管线和首单电源。木漏斗衔接见 workshop.py。磨麦固定得粉，缺草秆可直接切麦。
马力压缩机的 bottling 能倒回，故浸渍只用合成和结晶，避免从其他来源倒出油。
手工不要求有马，蜂蜡浸布仍可用。泥炭田靠近水转化，配方表只显示烧成一步。

地面一组输送带用帆布 2、皮革 1、铁轨 4、红石 1、铜线 1。八组需皮革 8。
用腐肉要晾 8 次；另可用 8 张帆布和一桶种子油制人造革。压 48 粒麦种得一桶，
压缩机可存 3 桶。改用结晶器每 2 张帆布配 1 根线和 125 mB 油得 2 张，
四次用 500 mB，省一半油。只需一张又没有油时可晾腐肉，余油可供复写纸。
开局自行收泥炭。每份生物质团熔成 500 mB，够结晶 3 份富集泥炭。
投产收割机后可另做一台，和一台物质发电机一起装进发射场的泥炭农场。

发射场 1 发 4 收。手工每套消耗遥控杆 1、继电器 1、触片 2、
中继器 2、红石 4、铜线 4、骨块 1、石英 2。再装四套时，手工要再做
4 只继电器、8 片触片。精密装配 16 个接收器用酚醛树脂 250 mB、骨块 4、
石英 6、铜线 6、红石 12；4 个发信器用红石酸 250 mB、遥控杆 4、中继器 6、
触片 6、继电器 3、铜线 6，合计 68000 FE、280 tick。遥控杆仍吃四套控制单元
和脉冲合金，不能用批次降到地面阶段。费用按已有装配机和流体管网，不计厂房。

静态检查范围不含机器槽位交互、桶返还、动态战利品和第三方自动回收。
任务不要求吃食物或交付心脏，不改带数据的护符升级、炉子升级逻辑和发电增强。
"""
from copy import deepcopy


def build(jar, existing):
    out = {}
    root = "crust_to_cosmos:roots/"
    fd, hp, cy = "farmersdelight:", "horsepowered:", "cyclic:"
    furnace, kitchen = "ironfurnaces:", "cookingforblockheads:"
    ie, ctc = "immersiveengineering:", "crust_to_cosmos:"
    straw, canvas, cord = fd+"straw", fd+"canvas", fd+"rope"
    bark, compost, net = fd+"tree_bark", fd+"organic_compost", fd+"safety_net"
    wood, cloth, leather = "#c:dusts/wood", ie+"hemp_fabric", "#c:leathers"
    iron, copper, steel = "#c:plates/iron", "#c:plates/copper", "#c:plates/steel"
    wire, mech, drive = "#c:wires/copper", ie+"component_iron", ie+"component_steel"
    tube, treated, insulation = ie+"fluid_pipe", ie+"stick_treated", ie+"insulating_glass"
    firebrick = "immersivegeology:refractory_brick"
    relay, contact = ctc+"electromechanical_relay", ctc+"pressed_contact"
    sealed, control = ctc+"sealed_circuit", ctc+"industrial_control_unit"
    frame, gasket = ctc+"orbital_frame", ctc+"pressure_seal"
    bio, peat, carbon = cy+"biomass", cy+"peat_unbaked", cy+"carbon_paper"
    oil, oil_can = hp+"seed_oil", hp+"seed_oil_bucket"
    timer, filter_card, belt = cy+"clock", cy+"filter_data", cy+"conveyor"
    basket = fd+"wooden_basket"

    def name(value):
        return value if ":" in value else "minecraft:" + value

    def ing(value):
        return {"tag": value[1:]} if value.startswith("#") else {"item": name(value)}

    def stack(value, n=1):
        return {"id": name(value), "count": n}

    def put(key, value):
        if key in out or key in existing or (key not in jar and not key.startswith(root)):
            raise ValueError(key)
        out[key] = value

    def edit(key):
        data = deepcopy(jar[key])
        put(key, data)
        return data

    def grid(key, pattern, **parts):
        row = edit(key)
        if row["type"] != "minecraft:crafting_shaped":
            raise ValueError(key)
        row.update(pattern=pattern.split("/"), key={k: ing(v) for k,v in parts.items()})

    def mix(key, *items, result=None, count=1):
        if result:
            row = {"type": "minecraft:crafting_shapeless", "result": stack(result, count)}
            put(root+key, row)
        else:
            row = edit(key)
            if row["type"] != "minecraft:crafting_shapeless":
                raise ValueError(key)
        row["ingredients"] = [ing(v) for v in items]

    def cut(key, source, *products):
        row = deepcopy(jar[fd+"cutting/rice_panicle"])
        row.update(ingredients=[ing(source)], result=[{"item": stack(*v)} for v in products])
        put(root+"cut/"+key, row)

    def grind(key, source, product, count, bonus=None, chance=0, time=12):
        row = dict(type=hp+"grinding", ingredient=ing(source), result=stack(product,count), time=time)
        if bonus:
            row.update(secondary=stack(bonus), secondaryChance=chance)
        put(root+"mill/"+key, row)

    def crush(key, source, product, n, bonus, chance, extra=1):
        row = deepcopy(jar[cy+"crusher/bone"])
        row.update(ingredient=ing(source), result=stack(product,n),
                   bonus={"percent": chance, "bonus": stack(bonus,extra)})
        put(root+"crusher/"+key, row)

    def solid(key, liquid, mb, ingredients, product, n=1, ticks=100):
        fluid = {"tag": liquid[1:]} if liquid.startswith("#") else {"fluid": name(liquid)}
        put(root+"set/"+key, {"type": cy+"solidifier", "ingredients": [ing(i) for i in ingredients],
            "mix": dict(fluid, amount=mb), "energy": dict(rfpertick=100,ticks=ticks),
            "result": stack(product,n)})

    # 两种手工起点：切麦保证草秆，磨麦有粉。压榨按整批处理，避免单格大于堆叠上限。
    cut("thresh", "wheat", (straw,1), ("wheat_seeds",1))
    cut("reed", "sugar_cane", (straw,1), ("sugar",1))
    cut("vine", "vine", (cord,1))
    cut("netting", "cobweb", ("string",3))
    cut("hide", "leather", ("rabbit_hide",2))
    cut("canvas", canvas, (straw,2))
    cut("dry_kelp", "dried_kelp_block", ("dried_kelp",6), (cord,2))
    cut("mulch", "moss_block", (bio,1))
    edit(hp+"grinding/wheat_to_flour").update(secondary=stack(straw), secondaryChance=60)
    edit(hp+"grinding/sugar_cane_to_sugar").update(secondary=stack(straw), secondaryChance=35)
    grind("hay", "hay_block", "wheat",8,straw,100,24)
    grind("bark", bark, ie+"dust_wood",1,straw,20)
    grind("dead_branches", "dead_bush", "stick",1,bark,60)
    grind("moss", "moss_carpet", bio,1)
    grind("coir", "cocoa_beans", "brown_dye",1,straw,50)
    grind("bamboo", "bamboo", ie+"dust_wood",1, "stick",25)
    grind("sea_grass", "seagrass", bio,1,straw,20)
    grind("cactus", "cactus", bio,1, "green_dye",25)
    grind("grist", fd+"straw_bale", bio,5,straw,50,24)
    grind("shell", "nautilus_shell", "bone_meal",6, "prismarine_shard",35)
    grind("scute", "armadillo_scute", "bone_meal",2, "rabbit_hide",40)
    grind("rag", "#minecraft:wool_carpets", "string",2)
    grind("fibre", "rabbit_hide", "string",1)
    for key, source, n, result, count in (
        ("canvas", fd+"straw_bale",1,canvas,3),
        ("rope", "vine",3,cord,5),
        ("pulp", bark,4,"paper",2),
        ("hide", "rabbit_hide",3,"leather",1),
        ("fibre_mat", straw,5,net,3),
    ):
        put(root+"press/"+key, {"type":hp+"pressing","ingredient":ing(source),
            "inputCount":n, "result":stack(result,count)})
    put(root+"press/hemp", {"type":hp+"pressing","ingredient":ing(ie+"seed"),
        "inputCount":8, "fluidResult":{"id":oil,"amount":250}})
    # 浸渍、人造革和复写纸。安全网仍原样拆成四根绳。
    mix("oiled_canvas", *([canvas]*8), oil_can, result=ie+"ersatz_leather", count=8)
    # CarbonPaperItem stacks to one. Use a single sheet in crafting and the solidifier.
    mix("charcoal_paper", "paper", "charcoal", oil_can, result=carbon)
    mix("stitched", canvas, canvas, "string", "string", result=fd+"safety_net")
    mix("cord", "#c:fiber_hemp", "#c:fiber_hemp", "string", result=cord,count=6)
    mix("packing", straw, "clay_ball", "clay_ball", "dirt", result="packed_mud")
    mix("firelighter", "flint", bark, straw, result=hp+"flint_and_tinder")
    mix("presscake", "#minecraft:leaves", wood, "bone_meal", "dirt", bio, result=compost)
    mix("leaf_mould", "#minecraft:leaves", "#minecraft:leaves", bark, straw, result=bio,count=3)
    mix("card_stock", straw, wood, hp+"flour", "water_bucket", result="paper",count=3)
    mix(fd+"organic_compost_from_tree_bark", "dirt", "bone_meal", straw, bark, bark, bio)
    mix(fd+"organic_compost_from_rotten_flesh", "dirt", "rotten_flesh", "rotten_flesh",
        "bone_meal", "bone_meal", wood, straw)
    grid(hp+"crafting/press", "PPP/CIC/RWR", P="#minecraft:planks", C=cord,
         I="piston", R="stone_slab", W=canvas)
    grid(hp+"crafting/animal_trap", "WSW/CPC/WNW", W="#minecraft:wooden_slabs", S="smooth_stone",
         C="chain", P="#minecraft:wooden_pressure_plates", N=net)
    grid(hp+"crafting/generator", "SRS/WGW/DCD", S="polished_deepslate_slab", R="lightning_rod",
         W=wire, G=hp+"grindstone", D="polished_deepslate", C=cy+"copper_pressure_plate")
    grid(fd+"wooden_basket", "S S/CRC/SCS", S="stick", C=canvas, R=cord)
    grid(fd+"bamboo_basket", "B B/CNC/BCB", B="bamboo", C=canvas, N=net)
    grid(fd+"lead_from_straw", "RR /RC /  R", R=cord, C=canvas)
    # 泥炭、堆肥。原包两种结晶配方完全相同，现分别吃淤泥与堆肥。
    def machine(device, key, *inputs, count=None):
        row = edit(cy+device+"/"+key)
        row["ingredients"] = [ing(i) for i in inputs]
        if count:
            row["result"]["count"] = count
        return row

    grid(cy+"peat_unbaked", "BPB/SPS/BPB", B=bio,P=cy+"peat_fuel",S=straw)
    grid(cy+"peat_unbaked_dirt", "BDB/CMC/BDB", B=bio,D="dirt",C="charcoal",M="mud")
    grid(cy+"peat_unbaked_grass", "BGB/CPC/BGB", B=bio,G="grass_block",C="charcoal",P=compost)
    grid(cy+"peat_unbaked_podzol", "BPB/CRC/SPS", B=bio,P="podzol",C="charcoal",R=fd+"rich_soil",S=fd+"straw_bale")
    grid(cy+"soil", "DLD/BCB/DLD", D="dirt",L="lily_pad",B=bio,C=compost)
    grid(cy+"terra_preta", "BCB/DPD/BCB", B=bio,C="charcoal",D=compost,P=peat)
    grid(cy+"glass_terra", "GGG/FTF/GGG", G="lime_stained_glass",F=fd+"rich_soil",T=cy+"terra_preta")
    machine("solidifier","solidifier_peat",bio,"charcoal","mud",count=4)
    # 先喂入普通泥土、树叶、线时可能被单槽配方吃掉，多槽生产另选固体。
    machine("solidifier","solidifier_gmelon",compost,"charcoal","packed_mud",count=6)
    machine("solidifier","solidifier_biomass","moss_block",bark,"#minecraft:coals")
    machine("solidifier","solidifier_biomassleaves","vine",wood,straw)
    solid("compost", "#c:biomass",500,["mud",straw,"bone_meal"],compost,2)
    solid("soil", "#c:biomass",750,[compost,"clay_ball","lily_pad"],cy+"soil",6)
    solid("sludge", "#c:biomass",250,["sand","clay_ball",wood],"mud",2)
    solid("packing", "water",250,["clay_ball",wood,straw],"packed_mud",2)
    solid("paper", "water",250,[wood,straw,hp+"flour"],"paper",5)
    solid("oiled_hide", oil,125,[canvas,canvas,"string"],ie+"ersatz_leather",2)
    solid("graphite_paper", oil,125,["charcoal","paper"],carbon,ticks=50)
    solid("coated_paper", "#c:wax",125,["black_dye","paper",bark],carbon,ticks=50)
    solid("pressboard", "#c:wax",250,[canvas,wood,wood],ie+"ersatz_leather")
    solid("braid", "#c:wax",125,["#c:fiber_hemp",straw,straw],cord,8)
    solid("net", "#c:slime",125,[cord,cord,canvas],net,2)
    solid("filter", "#c:redstone",100,[carbon,"iron_nugget","purple_dye"],filter_card,4)
    solid("dry_mat", "#c:biomass",250,[straw,straw,"string"],canvas)
    solid("belt", oil,250,[canvas,leather,"rail"],belt,4)
    # 破碎机保留原有矿物策略。拆解只取回部分最便宜投入，木桶、板条箱和数据卡不拆。
    crush("hay","hay_block","wheat",9,straw,80,3)
    crush("sugar_bagasse","dried_kelp_block","dried_kelp",7,bio,80,2)
    crush("bark",bark,ie+"dust_wood",1,bio,65)
    crush("panicle",fd+"rice_panicle",fd+"rice",1,straw,75,2)
    crush("cobweb","cobweb","string",4, "slime_ball",10)
    crush("saddle","saddle","leather",2,"iron_nugget",50,2)
    crush("horse_armour","leather_horse_armor","leather",4,"leather",50,2)
    crush("spent_net",net,cord,2,"string",40)
    crush("harness",cy+"stirrups","leather",1,"iron_nugget",50,4)
    crush("canvas",canvas,straw,2,bio,35)
    crush("books","book","paper",2,straw,35)
    crush("basket",basket,canvas,1,cord,50)
    crush("pressure_plate",cy+"obsidian_pressure_plate","stone_pressure_plate",1,"obsidian",50)
    crush("fan",cy+"fan","iron_nugget",7,ie+"wire_copper",40)
    crush("sensor",cy+"detector_item","quartz",1,"lapis_lazuli",60)

    # 两只木漏斗均能升级成原版漏斗。流体、过滤和投料从这里分开。
    def part(key, pattern, **parts):
        grid(cy+key, pattern, **parts)

    part("conveyor", "RCR/WLD/RCR", R="rail",C=canvas,W=wire,L=leather,D="redstone")
    part("cask", "LCL/BSB/LCL", L="#minecraft:logs",C=cord,B="barrel",S="sandstone")
    part("tank", "IGI/TCT/IGI", I=iron,G="glass",T=tube,C=cy+"cask")
    part("hopper_fluid", "B B/CHC/ T ", B="brick",C=copper,H="hopper",T=tube)
    part("hopper_gold", "G G/GHG/ F ", G="gold_ingot",H="hopper",F=filter_card)
    part("crate", "IRI/CSC/IRI", I="iron_bars",C="#c:chests/wooden",S="sandstone",R=cord)
    part("crate_mini", "S S/CBC/ S ", S="stick",C=canvas,B="#minecraft:signs")
    part("storage_bag", "LDL/NCN/LDL", L=leather,D="diamond",N=net,C=canvas)
    part("crafting_bag", "CIC/SBT/CLC", C=canvas,I=iron,S=cy+"crafting_stick",
         B=net,T=cord,L=leather)
    part("lunchbox", "CRC/S S/CCC", C="copper_ingot",R=cord,S=canvas)
    part("stirrups", " RC/ CL/II ", R="lead",C=cord,L=leather,I="iron_ingot")
    part("stirrups_reverse", " RC/ SL/GGG", R="lead",C=cord,S=cy+"stirrups",L=leather,G="gold_ingot")
    part("mob_container_empty", "VDV/IGI/NLN", V="#c:vines",D="#c:dyes/cyan",I="ice",
         G="gold_ingot",N=net,L="lead")
    part("flippers", "N N/LCL/DCD", N=net,L=leather,C="clay_ball",D="#c:dyes/cyan")
    part("shield_leather", "PLP/PCP/ R ", P="#minecraft:planks",L=leather,C=canvas,R=cord)
    part("scythe_harvest"," WH/ TW/T  ", W=wire,H="iron_hoe",T=treated)
    part("scythe_forage"," IR/ TI/T  ", I="iron_nugget",R="golden_pickaxe",T=treated)
    part("shearing"," S /SNS/ S ", S="shears",N=net)
    part("harvester","ROR/HMH/WTW", R=relay,O=cy+"obsidian_pressure_plate",H=cy+"scythe_harvest",
         M=mech,W=wire,T=belt)
    part("collector","NLN/DRD/HBH", N=net,L="lapis_lazuli",D="dropper",
         R=relay,H="hopper",B=basket)
    part("magnet_block","WIW/PCP/WIW", W=wire,I=iron,P="#minecraft:planks",C="#c:dyes/purple")
    part("rotator"," P /TMT/WCW", P="piston",T=treated,M=mech,W=wire,C=cy+"copper_pressure_plate")
    part("dropper","WCW/ D /PIP", W=wire,C=timer,D="dropper",P="stone_slab",I=iron)
    part("placer_fluid","WTW/BPB/SMS", W=wire,T=tube,B="bucket",P=cy+"placer",S=steel,M=mech)
    part("packager","TDT/PCP/BFB", T=belt,D=cy+"dropper",P="piston",C=cy+"crafter",
         B=steel,F=filter_card)
    part("trash"," I /NBN/NTN", I=iron,N="iron_nugget",B="#c:chests/wooden",T="iron_trapdoor")
    part("battery_clay","CBC/WAW/CBC", C="copper_ingot",B="brick",W=wire,A="clay_ball")
    part("battery","PWP/BRB/PWP", P="heavy_weighted_pressure_plate",W=wire,B=cy+"battery_clay",R="redstone_block")
    mix(cy+"bundled_pipe",cord,cy+"fluid_pipe",cy+"item_pipe",cy+"energy_pipe")

    # 定时投料、检测、联锁。无线站仍经原 CTC 遥控杆。单件与扩建分别走工作台、精密装配。
    obs, receiver, remote = "observer",cy+"wireless_receiver",cy+"lever_remote"
    part("clock","WRW/ICI/PRP", W=wire,R="redstone",I="iron_nugget",C="repeater",P="stone_slab")
    part("detector_item","LOL/WQW/RFR", L="lapis_lazuli",O=obs,W=wire,Q="quartz",R="redstone",F=filter_card)
    part("detector_entity","DOD/ Q /RFR", D="diamond",O=obs,Q="quartz",R="redstone",F=cy+"entity_data")
    part("detector_moon","OGO/ D /DCD", O=obs,G=cy+"glass_dark",D="daylight_detector",C=timer)
    part("detector_weather","TCT/ O /DRD", T="tripwire_hook",C="lightning_rod",O=obs,D="daylight_detector",R=relay)
    part("wireless_receiver","WRW/RBR/QRQ", W=wire,R="redstone",B="bone_block",Q="quartz")
    part("wireless_transmitter","CRC/WLW/ PR", C=contact,R="repeater",W=wire,L=remote,P=relay)
    part("beacon_redstone","GGG/GRG/BAB", G=cy+"glass_dark",R=receiver,B="redstone_block",A="amethyst_block")
    part("screen","WAW/RGB/ICI", W=wire,A="anvil",R="red_dye",G="green_dye",B="blue_dye",I="iron_bars",C=sealed)
    part("computer_shape","RTR/ISI/PCP", R="repeater",T=cy+"screen",I="iron_block",
         S=cy+"shape_data",P="green_concrete",C=control)
    part("sound_player","NNN/CWR/NNN", N="note_block",C=timer,W=wire,R="redstone")
    part("sound_recorder","WNW/NJN/CDC", W=wire,N="note_block",J="jukebox",C=copper,D=cy+"sound_data")
    part("soundproofing"," W /COC/ W ", W="#minecraft:wool",C=canvas,O="#c:dyes/orange")
    part("fan"," I /IRI/SMW", I=iron,R="repeater",S="stone_slab",M=mech,W=wire)
    part("fan_slab","FFF/CSC", F=cy+"fan",C="smooth_stone_slab",S=cy+"soundproofing")
    part("fireplace","BRB/WFW/BKB", B="brick_slab",R="netherrack",F=cy+"fireball",W=wire,K="#c:storage_blocks/flint")
    part("fire_killer"," T /RBR/WPW", T="tripwire_hook",R="red_dye",B="bucket",W=wire,P="heavy_weighted_pressure_plate")
    part("peat_farm","IPI/FOH/BAB", I=copper,P="dispenser",F=cy+"generator_item",
         O=obs,H=cy+"harvester",B=belt,A=frame)
    part("ender_controller","EOE/PSP/ERE", E="ender_pearl",O="obsidian",P="purpur_block",S=cy+"ender_shelf",R=receiver)
    machine("solidifier","solidifier_glove_climb",cy+"gem_amber","turtle_scute",cy+"stirrups")
    machine("solidifier","solidifier_amber","fire_charge",relay,"magma_block")
    machine("solidifier","solidifier_amberalt","fire_charge","redstone_block","#c:plates/gold")

    def assemble(key, fluid, mb, rf, ticks, result, count, *inputs):
        parts = [{"basePredicate":ing(i), "count":n} for i,n in inputs]
        put(root+"assembly/"+key, {"type":ctc+"precision_assembly", "blueprint":"components",
            "inputs":parts, "fluid_input":{"fluid":fluid,"amount":mb},
            "outputs":[stack(result,count)], "energy":rf, "time":ticks})

    resin, acid = ie+"phenolic_resin", ie+"redstone_acid"
    assemble("receivers",resin,250,28000,120,receiver,16,
             ("bone_block",4),("quartz",6),(wire,6),("redstone",12))
    assemble("transmitters",acid,250,40000,160,cy+"wireless_transmitter",4,
             (remote,4),("repeater",6),(contact,6),(relay,3),(wire,6))
    assemble("clock_bank",acid,125,16000,100,timer,6,
             ("repeater",6),(wire,8),("redstone",8),(iron,2),("stone_slab",8))
    assemble("manifold",resin,250,24000,120,cy+"bundled_pipe",16,
             (cy+"item_pipe",16),(cy+"fluid_pipe",16),(cy+"energy_pipe",16),(cloth,1))
    assemble("sorters",acid,250,32000,140,cy+"detector_item",4,
             (obs,4),("quartz",4),("lapis_lazuli",6),(wire,6),(filter_card,3),("redstone",4))
    assemble("feeders",resin,250,28000,120,cy+"dropper",4,
             ("dropper",4),(timer,3),(wire,6),("stone_slab",6),(iron,4))
    assemble("belts",oil,500,24000,100,belt,32,
             ("rail",12),(cloth,3),(leather,3),(wire,4),("redstone",4))
    assemble("casks",resin,125,16000,100,cy+"cask",8,
             ("barrel",8),("sandstone",4),("#immersiveengineering:treated_wood",8),(cord,4))

    # 供热。保留基础熔炉和旧发电增强件。高温炉原位升级与整炉制作同用一套外壳。
    heater = furnace+"heater"
    grid(heater,"FCF/WBW/FRF", F=firebrick,C="comparator",W=ie+"wirecoil_copper",
         B="redstone_block",R="furnace")
    grid(furnace+"item_heater","WRW/PCP/ F ", W=wire,R=relay,P=copper,C="comparator",F=firebrick)
    grid(furnace+"item_copy"," C /PFP/ R ", C=carbon,P="paper",F="furnace",R="redstone")
    def augment(key, pattern, **parts):
        grid(furnace+"augments/augment_"+key, pattern, **parts)
    augment("blasting","FRF/IPI/FWF", F=firebrick,R=relay,I=iron,P="blast_furnace",W=wire)
    augment("smoking","BRB/CPC/BWB", B="brick",R="redstone",C="campfire",P="smoker",W=wire)
    augment("factory","SCS/HPH/WMW", S=steel,C=control,H="hopper",P="piston",W=belt,M=drive)
    augment("fuel","IGI/FCF/IRI", I=iron,G="glass",F=firebrick,C="coal",R="comparator")
    augment("speed","WCW/PFP/IRI", W=wire,C=timer,P=contact,F=cy+"fan",I=iron,R=relay)
    for tier, alt, pattern, parts in (
        ("crystal","","INI/GXG/GEG",dict(I=insulation,N=sealed,G="glass",E="ender_eye")),
        ("emerald","","EPE/EXE/ECE",dict(E="emerald",P=contact,C=control)),
        ("obsidian","","OYO/YXY/FHF",dict(O="obsidian",Y="blaze_rod",F=firebrick,H=heater)),
        ("obsidian","2","FYF/YXY/OHO",dict(O="obsidian",Y="blaze_rod",F=firebrick,H=heater)),
        ("netherite","","NMN/GXG/NSN",dict(N="netherite_ingot",M="magma_cream",G=gasket,S="#minecraft:soul_fire_base_blocks")),
    ):
        for key in [furnace+"furnaces/"+tier+"_furnace"+alt, furnace+"upgrades/upgrade_"+tier+alt]:
            previous = jar[key]["key"]["X"]
            grid(key,pattern,X="#"+previous["tag"],**parts)

    # 公共厨房自成一支，保留普通锅和炉灶。抽屉接口、冷链、加热单元各有用途。
    def unit(key, pattern, **parts):
        grid(kitchen+key,pattern,**parts)
    unit("connector","SSS/CTC/CCC", S="#c:stones",C="terracotta",T=cy+"item_pipe")
    unit("sink","III/CTC/CBC", I="iron_ingot",C="terracotta",B="water_bucket",T=tube)
    unit("cutting_board"," A / B / S ", A="iron_axe",B=fd+"cutting_board",S="#minecraft:wooden_slabs")
    unit("cooking_table","SSS/CBC/CTC",S="#c:stones",B=kitchen+"crafting_book",C="terracotta",T=kitchen+"cutting_board")
    unit("white_oven","GGG/IFI/BSB",G="black_stained_glass",I="iron_ingot",F="furnace",B="brick",S=fd+"stove")
    unit("toaster"," W /IDI/ILI", W=timer,D="iron_trapdoor",I=iron,L="lava_bucket")
    unit("heating_unit","WRW/ICI/BFB",W=wire,R=relay,I=iron,C="comparator",B="brick",F=firebrick)
    unit("ice_unit","III/SCS/WTW",I=iron,S="snowball",C="comparator",W=wire,T=tube)
    unit("preservation_chamber","GSG/ICI/WRW",G=insulation,S=sealed,I=iron,C="comparator",W=wire,R=relay)
    mix(kitchen+"white_fridge","#c:chests/wooden","iron_door",canvas,"glass")
    grid("applieddelight:me_cooking_pot"," R /TCD/GHS", R="ae2:wireless_receiver",T="ae2:terminal",
         C=fd+"cooking_pot",D="ae2:dense_energy_cell",G=gasket,H=kitchen+"heating_unit",S=sealed)

    # 空罐首件仍可手工制造，批产保留每罐一骨和四铁。保持带组件的升级和锻造不变。
    grid("bhc:canister"," I /IBI/LIL", I=iron,B="#c:bones",L=leather)
    grid("bhc:heart_amulet","R R/GHG/ C ", R=cord,G="glass",H="#c:hearts",C="bhc:canister")
    grid("bhc:blade_of_vitality"," C /SAS/ T ", C="bhc:soul_heart_crystal",S=steel,
         A="bhc:soul_heart_amulet",T=treated)
    grid("bhc:vigor_bow"," CS/ACS/ CS", A="bhc:soul_heart_amulet",C="bhc:soul_heart_crystal",S=cord)
    assemble("canisters",resin,250,28000,120,"bhc:canister",4,(iron,16),("#c:bones",4),(leather,4))
    return out
