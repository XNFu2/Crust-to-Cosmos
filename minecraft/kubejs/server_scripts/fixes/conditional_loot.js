// 这些方块表引用了条件注册或已移除的同名物品。物品恢复后直接使用模组原表。
ServerEvents.generateData('after_mods', event => {
    let guard = (mod, version, paths) => {
        if (!Platform.isLoaded(mod) || String(Platform.getInfo(mod).getVersion()) !== version) return
        for (let path of paths) {
            if (!Item.exists(mod + ':' + path)) {
                event.json(mod + ':loot_table/blocks/' + path, {type: 'minecraft:block', pools: []})
            }
        }
    }

    // ComputerCraft、Refined Storage 和 AppliedE 的可选联动。
    guard('more_immersive_wires', '1.1.9', ['cc_connector', 'cc_modem', 'cc_relay', 'rs_connector', 'rs_relay'])
    guard('extendedae', '1.21-2.2.44-neoforge', ['ex_emc_interface'])
    // SFM 的 buffer 方块始终注册，同名物品仅在 IDE 注册。
    guard('sfm', '4.34.0', ['buffer'])
    // 仅旧 ID，保留现有 warped_sprouts 与 endstone_sprouts。
    guard('unusualend', '2.3.1-neo', ['celestial_fluid', 'warped_endstone_sprouts'])
})
