// 第一枚龙芯在远征核心和聚合装置之前。探头在天文台文物槽反复使用。
ServerEvents.generateData('after_mods', event => {
    let ct = 'crust_to_cosmos:'
    let ar = 'adv_rocketry:'
    let recipe = ct + 'recipe/reef/'
    let concentrate = ct + 'dragon_concentrate'
    let manifold = ct + 'cryogenic_manifold'

    event.json(recipe + 'resonance_probe', {
        type: ar + 'processing', machine: 'precision_assembler', ticks: 480, energy: 512,
        inputs: [
            {item: ar + 'composition_sensor', count: 1},
            {item: ct + 'parallel_processor', count: 1},
            {item: ct + 'osmium_contact', count: 1},
            {item: manifold, count: 1}
        ],
        outputs: [{id: ct + 'resonance_probe', count: 1}]
    })

    // 分离阵列和精炼塔也接收这两种中间物，见 tools/industry/mill.py。
    event.json(recipe + 'dragon_concentrate', {
        type: 'oritech:centrifuge_fluid', time: 240,
        ingredients: [{item: ct + 'dragon_breccia'}],
        fluidInput: {fluid: 'oritech:still_sulfuric_acid', amount: 250},
        results: [{id: concentrate, count: 1}]
    })
    event.json(recipe + 'draconium_dust', {
        type: ar + 'processing', machine: 'crystallizer', ticks: 320, energy: 320,
        inputs: [{item: concentrate, count: 1}],
        catalysts: [{item: manifold, count: 1}],
        fluid_inputs: [{tag: 'c:water', amount: 250}],
        outputs: [{id: 'draconicevolution:draconium_dust', count: 2}]
    })
    event.json(recipe + 'iridium_dust', {
        type: 'mekanism:enriching',
        input: {item: ct + 'iridium_nodule', count: 1},
        output: {id: ar + 'iridium_dust', count: 1}
    })
})
