// 通过 KubeJS 虚拟数据包覆写修复模组内置的坏标签（例如联动标签缺少 required: false 导致缺失引用报错）
// 后续如遇同类需要清空或覆写的标签修复，可直接在此文件中追加

ServerEvents.generateData('after_mods', event => {
    let brokenTagsToClear = [
        // justdynathings 联动 Phasorite Networks 的标签未标记可选，整合包未安装 phasoritenetworks
        'justdynathings:tags/item/compat/phasoritenetworks/buddings'
    ]

    for (let tagPath of brokenTagsToClear) {
        event.json(tagPath, {
            replace: true,
            values: []
        })
    }
})
