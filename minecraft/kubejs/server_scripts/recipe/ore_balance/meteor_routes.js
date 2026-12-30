// Neo Vitae 1.1.61。保留固定矿物，用同层填料等权替换动态矿物标签和远古残骸。AE2 沿用原配方。
ServerEvents.generateData('after_mods', event => {
    event.json('neovitae:recipe/meteor/diamond', {
        "type": "neovitae:meteor",
        "explosion": 8.0,
        "input": { "tag": "c:gems/diamond" },
        "layers": [
            {
                "fill": "minecraft:diamond_ore",
                "radius": 4
            },
            {
                "fill": "minecraft:cobblestone",
                "minWeight": 1000,
                "radius": 10,
                "weighted": [
                    { "entry": "minecraft:diamond_ore", "weight": 100 },
                    { "entry": "minecraft:emerald_ore", "weight": 75 },
                    { "entry": "minecraft:cobblestone", "weight": 75 }
                ]
            }
        ],
        "syphon": 1000000
    })
    event.json('neovitae:recipe/meteor/iron', {
        "type": "neovitae:meteor",
        "explosion": 14.0,
        "input": { "tag": "c:storage_blocks/iron" },
        "layers": [
            {
                "fill": "minecraft:iron_ore",
                "radius": 8,
                "shell": "minecraft:cobblestone",
                "weighted": [
                    { "entry": "minecraft:gold_ore", "weight": 30 },
                    { "entry": "minecraft:copper_ore", "weight": 200 },
                    { "entry": "minecraft:lapis_ore", "weight": 60 },
                    { "entry": "minecraft:redstone_ore", "weight": 100 }
                ]
            },
            {
                "additionalWeight": 100,
                "fill": "minecraft:stone",
                "minWeight": 1000,
                "radius": 14,
                "weighted": [
                    { "entry": "minecraft:iron_ore", "weight": 400 },
                    { "entry": "minecraft:gold_ore", "weight": 30 },
                    { "entry": "minecraft:copper_ore", "weight": 200 },
                    { "entry": "minecraft:lapis_ore", "weight": 60 },
                    { "entry": "minecraft:redstone_ore", "weight": 100 },
                    { "entry": "minecraft:stone", "weight": 100 }
                ]
            }
        ],
        "syphon": 1000000
    })
    event.json('neovitae:recipe/meteor/nether', {
        "type": "neovitae:meteor",
        "explosion": 12.0,
        "input": { "tag": "c:dusts/glowstone" },
        "layers": [
            {
                "fill": "minecraft:netherrack",
                "minWeight": 500,
                "radius": 16,
                "weighted": [
                    { "entry": "minecraft:glowstone", "weight": 100 },
                    { "entry": "minecraft:nether_quartz_ore", "weight": 150 },
                    { "entry": "minecraft:nether_gold_ore", "weight": 60 },
                    { "entry": "minecraft:netherrack", "weight": 80 }
                ]
            },
            {
                "fill": "minecraft:blackstone",
                "minWeight": 1000,
                "radius": 10,
                "shell": "minecraft:glowstone",
                "weighted": [
                    { "entry": "minecraft:blackstone", "weight": 60 },
                    { "entry": "minecraft:nether_quartz_ore", "weight": 150 },
                    { "entry": "minecraft:bone_block", "weight": 100 },
                    { "entry": "minecraft:chiseled_polished_blackstone", "weight": 300 },
                    { "entry": "minecraft:gilded_blackstone", "weight": 200 },
                    { "entry": "minecraft:polished_blackstone", "weight": 400 }
                ]
            }
        ],
        "syphon": 1000000
    })
    event.json('neovitae:recipe/meteor/nether_star', {
        "type": "neovitae:meteor",
        "explosion": 18.0,
        "input": { "item": "minecraft:nether_star" },
        "layers": [
            {
                "additionalWeight": 40,
                "fill": "minecraft:netherrack",
                "radius": 18,
                "shell": "minecraft:crying_obsidian",
                "weighted": [
                    { "entry": "minecraft:diamond_ore", "weight": 200 },
                    { "entry": "minecraft:emerald_ore", "weight": 150 },
                    { "entry": "minecraft:netherrack", "weight": 120 },
                    { "entry": "minecraft:gold_ore", "weight": 150 },
                    { "entry": "minecraft:iron_ore", "weight": 150 },
                    { "entry": "minecraft:redstone_ore", "weight": 120 },
                    { "entry": "minecraft:lapis_ore", "weight": 120 },
                    { "entry": "minecraft:netherrack", "weight": 500 }
                ]
            }
        ],
        "syphon": 1000000
    })
    event.json('neovitae:recipe/meteor/stone', {
        "type": "neovitae:meteor",
        "explosion": 30.0,
        "input": { "tag": "neovitae:vitae_stone" },
        "layers": [
            {
                "fill": "minecraft:stone",
                "minWeight": 400,
                "radius": 32,
                "shell": "minecraft:cobblestone",
                "weighted": [
                    { "entry": "minecraft:coal_ore", "weight": 150 },
                    { "entry": "minecraft:iron_ore", "weight": 50 },
                    { "entry": "minecraft:stone", "weight": 150 }
                ]
            }
        ],
        "syphon": 1000000
    })
})
