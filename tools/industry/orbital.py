"""月样进入建站与跃迁设备。站体和站卡的绑定只交给 AR 的打包流程。"""
from copy import deepcopy

from .cargo import AR, CT, ingredient


def build(jar, existing):
    rows = {}

    def machine(name, pattern, **changes):
        key = AR + 'legacy/' + name
        if key in existing or key in rows:
            raise ValueError(key)
        row = deepcopy(jar[key])
        if row['type'] != 'minecraft:crafting_shaped':
            raise ValueError(f'Unexpected station recipe {key}')
        row['pattern'] = pattern.split('/')
        row['key'].update({symbol: ingredient(part) for symbol, part in changes.items()})
        rows[key] = row

    # 保留原火箭建造机与三份双锂粉。打包后还需一台独立的火箭建造机发射。
    machine('stationbuilder', 'udg/dsd/aLa', u='monitoring_station', g='enhanced_motor',
            L=CT+'lunar_concentrate')
    machine('warpcore', 'gcg/pbp/gMg', b='titanium_coil', p='titanium_aluminide_sheet',
            M=CT+'cryogenic_manifold')
    # 双谱导航仪需要跃迁观测记录。控制器留在站上，合成不消耗站卡。
    machine('warpmonitor', 'pip/obo/FcF', o='item_data_storage', b='block_advanced_structure_block',
            F=CT+'inertial_unit')
    return rows
