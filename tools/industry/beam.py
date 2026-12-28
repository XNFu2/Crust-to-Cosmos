"""粒子碰撞与返航扩环。静态核对用 python -B tools/industry_build.py arc beam。

13×13 示范环有 20 个轨道位置。先做 16 个环，将 1 个改成传感器，另装 4 台
直线型马达。两台控制器在轨道旁。37×37 环沿用全部设备，只需再做 48 个环。
原机和 NEP 的结果处理都只取第一项。碰撞每侧只投一件，time 表示速度和下限。
"""
from copy import deepcopy

O = "oritech:"
C = "crust_to_cosmos:"


def ingredient(name):
    return {"tag": name[1:]} if name.startswith("#") else {"item": name}


def build(jar, existing):
    rows = {}

    def put(key, value):
        if key in rows or key in existing:
            raise ValueError("Duplicate beam recipe " + key)
        rows[key] = value

    def layout(key, pattern, count, **parts):
        row = deepcopy(jar[key])
        if row["type"] != "minecraft:crafting_shaped":
            raise ValueError("Unexpected controller or guide recipe " + key)
        row["pattern"] = pattern.split("/")
        row["key"] = {letter: ingredient(name) for letter, name in parts.items()}
        row["result"]["count"] = count
        put(key, row)

    craft = O + "crafting/"
    girder, glass = O + "metal_girder_block", O + "industrial_glass_block"
    coil, diode = O + "magnetic_coil", "morered:diode"
    ring, crystal = O + "accelerator_ring", C + "beam_crystal"
    wire = "#c:wires/copper"

    # 四批导向环和两批直线型马达共用一批六个工业承重梁、两批八个电磁线圈。
    layout(craft + "acceleratorring", " G /IDI/ C ", 4,
           G=girder, I=glass, D=diode, C=coil)
    layout(craft + "particlemotor", "CDC/MGM/IWI", 2,
           C=coil, D="enderio:double_layer_capacitor", M=O + "motor", G=girder,
           I="enderio:industrial_insulation", W=wire)
    layout(craft + "particlecontroller", "WAW/PDP/ M ", 1,
           W=wire, A=C + "avionics_board", P=O + "machine_plating_block",
           D="minecraft:dropper", M="morered:multiplexer")
    layout(craft + "particlesensor", "ROP", 1,
           R=ring, O="minecraft:observer", P="morered:pulse_gate")

    # 保留原生 5000 J 的过充水晶及其深钻、升级用途。首航材料单独用一对精确输入。
    collision = deepcopy(jar[O + "particle/overcharged_crystal"])
    if collision["type"] != O + "particle_collision":
        raise ValueError("Check Oritech collision serializer")
    collision.update(ingredients=[ingredient(O + "enderic_compound"),
                                  ingredient("actuallyadditions:empowered_restonia_crystal")],
                     results=[{"id": crystal, "count": 1}], time=250)
    put(C + "beam/crystal", collision)

    # 大环的三批导向环各消耗一枚小环产品。手作仍可补零，首环不依赖扩环配方。
    put(C + "beam/guide_bank", {
        "type": C + "precision_assembly", "blueprint": "components",
        "inputs": [{"basePredicate": ingredient(part), "count": count} for part, count in [
            (girder, 3), (glass, 4), (diode, 2), (O + "superconductor", 1),
            (crystal, 1), (C + "cryogenic_manifold", 1)]],
        "fluid_input": {"fluid": "immersiveengineering:phenolic_resin", "amount": 250},
        "outputs": [{"id": ring, "count": 16}], "energy": 96000, "time": 240,
    })

    # NEP 的控制器调度真环。单方块矩阵仍须用它与矩阵核心在实体环碰撞。
    layout("nep:particle_collision_core", "COC/SMS/COP", 1,
           C="nep:matrix_circuitry", O=O + "overcharged_crystal", S=O + "superconductor",
           M="ae2:molecular_assembler", P=C + "parallel_processor")
    return rows
