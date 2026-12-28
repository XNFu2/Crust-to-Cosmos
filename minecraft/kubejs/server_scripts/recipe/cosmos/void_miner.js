// 用当前 EnviroTech 的数据格式覆盖原矿池。两个矿石程序共用同一条掉落。
ServerEvents.generateData('after_mods', event => {
    let root = 'envirotech:recipe/envirotech/'
    let pool = (path, item, tier, focus, weight, programs) => {
        let base = {
            dimensions: ['minecraft:overworld'],
            tiers: [1, 2, 3, 4, 5, 6, 7, 8].slice(tier - 1),
            weight: weight
        }
        event.json(root + 'void_miner_drops/ore/' + path, {
            type: 'envirotech:void_miner_drops',
            programs: programs,
            item: { 'raw:item': item, count: 1 },
            config: [base, {
                focus: 'envirotech:' + focus, dimensions: base.dimensions,
                tiers: base.tiers, weight: weight * 8
            }]
        })
    }
    let ore = (path, mineral, tier, focus, weight, program) => {
        pool(path, 'immersivegeology:normal_ore_' + mineral, tier, focus, weight,
            ['envirotech:ore', 'envirotech:' + (program || 'metallic_ore')])
    }

    // 主世界常规料交给旧厂。原版普通矿、深层矿和模组优先标签要同时改。
    ore('overworld/iron', 'hematite', 1, 'white', 750)
    ore('overworld/deepslate_iron', 'magnetite', 1, 'white', 188)
    ore('overworld/copper', 'cuprite', 1, 'orange', 584)
    ore('overworld/deepslate_copper', 'copper', 1, 'orange', 146)

    ore('overworld/aluminum', 'bauxite', 2, 'white', 280)
    ore('overworld/lead', 'galena', 2, 'purple', 160)
    ore('overworld/nickel', 'millerite', 2, 'gray', 120)
    ore('overworld/silver', 'silver', 2, 'light_gray', 80)
    ore('overworld/tin', 'cassiterite', 2, 'gray', 240)
    ore('overworld/zinc', 'sphalerite', 2, 'pink', 120)
    ore('overworld/gold', 'gold', 2, 'yellow', 80)
    ore('overworld/deepslate_gold', 'pyrite', 2, 'yellow', 160)

    // 锇走辉银矿和铂矿加工副产，覆盖默认直接指定 Mek 锇矿的掉落。
    ore('overworld/osmium', 'acanthite', 3, 'light_blue', 48)
    ore('overworld/fluorite', 'fluorite', 3, 'pink', 96, 'gemstone_ore')
    ore('overworld/uranium', 'uraninite', 3, 'green', 48)
    ore('overworld/platinum', 'platinum', 3, 'light_blue', 24)
    ore('overworld/chromium', 'chromite', 3, 'black', 72)
    ore('overworld/molybdenum', 'molybdenite', 3, 'light_gray', 32)
    ore('overworld/vanadium', 'vanadinite', 3, 'red', 32)
    ore('titanium', 'ilmenite', 3, 'white', 80)
    ore('tungsten', 'wolframite', 3, 'black', 48)

    // 另外五个已启用的跨模组金属条目留给综合矿石程序，避免干扰常规供矿。
    let mixed = ['envirotech:ore']
    pool('magnesium', 'immersivetechnology:ore_magnesium', 2, 'white', 96, mixed)
    pool('iridium', 'adv_rocketry:iridium_ore', 3, 'white', 24, mixed)
    pool('uraninite_poor', 'powah:uraninite_ore_poor', 3, 'green', 48, mixed)
    pool('uraninite', 'powah:uraninite_ore', 3, 'green', 24, mixed)
    pool('uraninite_dense', 'powah:uraninite_ore_dense', 3, 'green', 12, mixed)

    // 一阶单个 FE 输入的配置容量为 1024。更换记忆卡时两种主线程序都能用同一电源。
    let program = (name, settings) => {
        let recipe = { type: 'envirotech:void_miner_program' }
        let tiers = ['litherite', 'erodium', 'kyronite', 'pladium', 'ionite', 'aethium', 'nanorite', 'xerothium']
        tiers.forEach((tier, i) => {
            let s = settings[i]
            recipe[tier] = { min_duration: s[0], max_duration: s[1], tick_energy: s[2] }
        })
        event.json(root + 'void_miner_program/' + name, recipe)
    }
    program('crystal', [
        [300, 400, 900], [160, 240, 2000], [100, 160, 2000], [80, 120, 2000],
        [60, 100, 2000], [40, 80, 2000], [30, 60, 2000], [20, 40, 2000]
    ])
    program('metallic_ore', [
        [160, 200, 900], [64, 160, 1400], [32, 100, 1400], [16, 80, 1400],
        [6, 60, 1400], [4, 40, 1400], [2, 20, 1400], [1, 10, 1400]
    ])
})
