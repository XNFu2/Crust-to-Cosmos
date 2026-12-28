// 单独覆盖设备入口。保留组件复制、原产量及下游升级配方。
ServerEvents.generateData('after_mods', event => {
    let C = 'crust_to_cosmos:industrial_control_unit'
    let K = 'oritech:machine_core_1'
    let M = 'immersiveengineering:component_iron'
    let R = 'crust_to_cosmos:electromechanical_relay'
    let P = 'enderio:pulsating_alloy_ingot'
    let shape = (id, rows, materials, count, copy) => {
        let key = {}
        for (let letter of Object.keys(materials)) {
            let value = materials[letter]
            key[letter] = value.startsWith('#') ? {tag:value.substring(1)} : {item:value}
        }
        let recipe = {
            type:'minecraft:crafting_shaped', category:'misc', key:key, pattern:rows,
            result:{id:id.endsWith('tile_transporter_empty_alt') ? 'cyclic:tile_transporter_empty' : id, count:count}
        }
        event.json(id.replace(':', ':recipe/'), copy ? {type:'mcjtylib:copy_components', recipe:recipe} : recipe)
    }

    // cyclic
    shape('cyclic:lever_remote', ['C  ',' b ','  P'], {C:C,b:'minecraft:stone_button',P:P}, 1)
    shape('cyclic:wireless_item', ['Cbc','ded','fbP'], {C:C,b:'minecraft:diamond',c:'cyclic:item_pipe',d:'minecraft:comparator',e:'cyclic:gem_amber',f:'minecraft:iron_bars',P:P}, 1)
    shape('cyclic:wireless_fluid', ['Cbc','ded','fbP'], {C:C,b:'minecraft:bucket',c:'cyclic:fluid_pipe',d:'minecraft:comparator',e:'cyclic:gem_amber',f:'minecraft:iron_bars',P:P}, 1)
    shape('cyclic:wireless_energy', ['Cbc','ded','fbK'], {C:C,b:'minecraft:nether_brick',c:'cyclic:energy_pipe',d:'minecraft:comparator',e:'cyclic:gem_amber',f:'minecraft:iron_bars',K:K}, 1)
    shape('cyclic:miner', ['abC','ded','Kgg'], {a:'#c:storage_blocks/lapis',b:'minecraft:iron_pickaxe',C:C,d:'#c:nuggets/copper',e:'minecraft:diamond',K:K,g:'#c:storage_blocks/flint'}, 1)
    shape('cyclic:user', ['aba','CKe','fff'], {a:'#c:ingots/gold',b:'minecraft:dispenser',C:C,K:K,e:'minecraft:tripwire_hook',f:'#c:storage_blocks/flint'}, 1)
    shape('cyclic:tile_transporter_empty', [' C ','Pcd','ddd'], {C:C,P:P,c:'minecraft:clay',d:'minecraft:leather'}, 1)
    shape('cyclic:tile_transporter_empty_alt', [' C ','Pcd','ddd'], {C:C,P:P,c:'#c:slimeballs',d:'minecraft:leather'}, 1)
    shape('cyclic:teleport', ['Cbb','cdc','ePe'], {C:C,b:'cyclic:conveyor',c:'#c:end_stones',d:'cyclic:gem_amber',e:'minecraft:calcite',P:P}, 1)
    shape('cyclic:ender_book', ['Cbc','cdc','cbP'], {C:C,b:'minecraft:end_rod',c:'cyclic:ender_eye_block',d:'minecraft:book',P:P}, 1)
    shape('cyclic:charm_world', ['Cbc','dPb','fdb'], {C:C,b:'#c:feathers',c:'minecraft:quartz_block',d:'minecraft:gold_ingot',P:P,f:'cyclic:gem_amber'}, 1)
    event.json('cyclic:recipe/solidifier/solidifier_charm_home', {'type':'cyclic:solidifier','ingredients':[{'item':C},{'item':P},{'item':'cyclic:gem_amber'}],'energy':{'rfpertick':200,'ticks':100},'mix':{'tag':'c:ender','amount':2000},'result':{'count':1,'id':'cyclic:charm_home'}})
    shape('cyclic:generator_item', ['Cbc','ded','Kbc'], {C:C,b:'#c:nuggets/copper',c:'minecraft:hopper',d:'minecraft:repeater',e:'#c:storage_blocks/ender_eye',K:K}, 1)
    shape('cyclic:generator_fluid', ['Cbc','ded','Kbc'], {C:C,b:'minecraft:piston',c:'minecraft:lava_bucket',d:'minecraft:repeater',e:'minecraft:magma_block',K:K}, 1)
    shape('cyclic:generator_food', ['Cbc','ded','Kbc'], {C:C,b:'minecraft:cake',c:'minecraft:target',d:'minecraft:redstone_torch',e:'#c:nuggets/copper',K:K}, 1)
    shape('cyclic:generator_solar', ['Cbc','cdc','ceK'], {C:C,b:'minecraft:lapis_lazuli',c:'#c:nuggets/copper',d:'cyclic:gem_amber',e:'minecraft:bone_block',K:K}, 1)
    shape('cyclic:generator_fuel', ['aba','cMc','aba'], {a:'minecraft:coal_block',b:'minecraft:piston',c:'minecraft:repeater',M:M}, 1)
    shape('cyclic:crafter', ['Cbc','ded','cbM'], {C:C,b:'minecraft:crafting_table',c:'minecraft:amethyst_block',d:'minecraft:sticky_piston',e:'cyclic:gem_amber',M:M}, 1)
    shape('cyclic:forester', ['a a','bcb','dMd'], {a:'minecraft:observer',b:'#minecraft:logs',c:'cyclic:gem_amber',d:'#c:ingots/copper',M:M}, 1)
    shape('cyclic:fisher', ['aba','bMb','aba'], {a:'#c:chests/trapped',b:'minecraft:cobweb',M:M}, 1)
    shape('cyclic:collector_fluid', ['Cbc','dKd','fff'], {C:C,b:'#c:storage_blocks/lapis',c:'#c:storage_blocks/iron',d:'minecraft:bucket',K:K,f:'minecraft:hopper'}, 1)
    shape('cyclic:structure', ['abC','ded','Mgg'], {a:'minecraft:redstone_block',b:'minecraft:quartz',C:C,d:'minecraft:dropper',e:'cyclic:gem_amber',M:M,g:'minecraft:observer'}, 1)
    shape('cyclic:breaker', ['aba','cMc','eee'], {a:'minecraft:diorite',b:'minecraft:dropper',c:'#c:nuggets/copper',M:M,e:'#c:storage_blocks/cobblestone'}, 1)
    shape('cyclic:placer', ['aba','cMc','eee'], {a:'minecraft:andesite',b:'minecraft:dropper',c:'#c:nuggets/copper',M:M,e:'#c:storage_blocks/cobblestone'}, 1)
    shape('cyclic:disenchanter', [' a ','CcM','eee'], {a:'cyclic:gem_obsidian',C:C,c:'minecraft:enchanting_table',M:M,e:'cyclic:obsidian_pressure_plate'}, 1)
    shape('cyclic:anvil', ['aaC','cdc','Mff'], {a:'minecraft:diamond',C:C,c:'minecraft:redstone',d:'cyclic:gem_obsidian',M:M,f:'minecraft:iron_block'}, 1)
    shape('cyclic:anvil_magma', ['Cbb',' c ','Mef'], {C:C,b:'minecraft:magma_block',c:'#c:storage_blocks/cobblestone',M:M,e:'cyclic:fireball',f:'minecraft:obsidian'}, 1)
    shape('cyclic:solidifier', ['aba','cMc','eee'], {a:'#c:storage_blocks/lapis',b:'minecraft:quartz',c:'#c:glass/colorless',M:M,e:'cyclic:obsidian_pressure_plate'}, 1)
    shape('cyclic:melter', ['aMa','cdc','eee'], {a:'minecraft:redstone_block',M:M,c:'#c:glass/colorless',d:'minecraft:furnace',e:'minecraft:obsidian'}, 1)
    shape('cyclic:crusher', ['aMa','cdc','aea'], {a:'#c:storage_blocks/cobblestone',M:M,c:'minecraft:stonecutter',d:'#c:storage_blocks/flint',e:'#c:nuggets/copper'}, 1)
    shape('cyclic:sprinkler', ['aRa','cdc','a a'], {a:'cyclic:glass_terra',R:R,c:'minecraft:cauldron',d:'cyclic:hopper_fluid'}, 1)
    shape('cyclic:prospector', [' ab',' ca','R  '], {a:'minecraft:light_blue_stained_glass',b:'minecraft:diamond',c:'#c:storage_blocks/cobblestone',R:R}, 1)
    event.json('cyclic:recipe/uncrafter', {type:'minecraft:crafting_shaped', 'neoforge:conditions':[{type:'neoforge:false'}]})

    // actuallyadditions
    shape('actuallyadditions:laser_relay', ['Cbc','ded','cbP'], {C:C,b:'#c:storage_blocks/redstone',c:'#c:obsidians',d:'actuallyadditions:restonia_crystal',e:'actuallyadditions:advanced_coil',P:P}, 4)
    shape('actuallyadditions:phantom_itemface', ['Cb ','cdc',' eP'], {C:C,b:'#c:chests/wooden',c:'minecraft:phantom_membrane',d:'actuallyadditions:ender_casing',e:'actuallyadditions:advanced_coil',P:P}, 1)
    shape('actuallyadditions:player_interface', ['abC','dad','Pfa'], {a:'actuallyadditions:ender_casing',b:'minecraft:wither_skeleton_skull',C:C,d:'actuallyadditions:empowered_diamatine_crystal',P:P,f:'actuallyadditions:advanced_coil'}, 1)
    shape('actuallyadditions:vertical_digger', ['Cbc','bdb','ceK'], {C:C,b:'#c:storage_blocks/redstone',c:'actuallyadditions:iron_casing',d:'actuallyadditions:empowered_void_crystal',e:'#actuallyadditions:drills',K:K}, 1)
    shape('actuallyadditions:lens_of_the_miner', ['aCc','Wef','ghi'], {a:'#c:gems/diamond',C:C,c:'#c:ingots/iron',W:'oritech:magnetic_coil',e:'actuallyadditions:lens',f:'actuallyadditions:black_quartz',g:'#c:gems/quartz',h:'#c:gems/lapis',i:'#c:gems/emerald'}, 1)
    shape('actuallyadditions:drill_upgrade_five_by_five', ['aCa','cdc','aMa'], {a:'actuallyadditions:diamatine_crystal',C:'crust_to_cosmos:sealed_circuit',c:'actuallyadditions:empowered_enori_crystal',d:'actuallyadditions:advanced_coil',M:'oritech:motor'}, 1)
    shape('actuallyadditions:drill_upgrade_speed_iii', ['aCa','cdc','aWa'], {a:'actuallyadditions:empowered_enori_crystal',C:'crust_to_cosmos:sealed_circuit',c:'oritech:motor',d:'actuallyadditions:empowered_diamatine_crystal',W:'powah:capacitor_hardened'}, 1)
    shape('actuallyadditions:wings_of_the_bats', ['Cbc','cdc','cbP'], {C:C,b:'actuallyadditions:diamatine_crystal_block',c:'actuallyadditions:bats_wing',d:'actuallyadditions:ender_star',P:P}, 1)
    shape('actuallyadditions:teleport_staff', ['Cbc',' d ','deP'], {C:C,b:'actuallyadditions:empowered_diamatine_crystal',c:'#c:ender_pearls',d:'actuallyadditions:ender_casing',e:'actuallyadditions:single_battery',P:P}, 1)
    shape('actuallyadditions:greenhouse_glass', ['aCa','cdc','aMa'], {a:'#c:glass_blocks',C:C,c:'#minecraft:saplings',d:'actuallyadditions:empowered_palis_crystal',M:M}, 2)
    shape('actuallyadditions:ring_of_growth', ['Cbc','bdb','cbM'], {C:C,b:'actuallyadditions:empowered_enori_crystal',c:'#c:seeds',d:'actuallyadditions:ring',M:M}, 1)
    shape('actuallyadditions:heat_collector', ['Cbc','ded','cfK'], {C:C,b:'minecraft:repeater',c:'minecraft:iron_bars',d:'actuallyadditions:advanced_coil',e:'actuallyadditions:enori_crystal',f:'actuallyadditions:iron_casing',K:K}, 1)
    shape('actuallyadditions:bio_reactor', ['Cbc','cdc','cbK'], {C:C,b:'actuallyadditions:iron_casing',c:'actuallyadditions:empowered_enori_crystal',d:'#minecraft:saplings',K:K}, 1)
    shape('actuallyadditions:leaf_generator', ['Cbc','ded','cfK'], {C:C,b:'actuallyadditions:iron_casing',c:'actuallyadditions:enori_crystal',d:'actuallyadditions:empowered_restonia_crystal_block',e:'#minecraft:leaves',f:'actuallyadditions:advanced_coil',K:K}, 1)
    shape('actuallyadditions:lava_factory_controller', ['Cbc','dcd','eeK'], {C:C,b:'actuallyadditions:iron_casing',c:'actuallyadditions:advanced_coil',d:'actuallyadditions:empowered_enori_crystal_block',e:'minecraft:lava_bucket',K:K}, 1)
    shape('actuallyadditions:crusher_double', ['Mbc','ded','cbc'], {M:M,b:'actuallyadditions:advanced_coil',c:'#c:cobblestones',d:'actuallyadditions:crusher',e:'actuallyadditions:iron_casing'}, 1)
    shape('actuallyadditions:farmer', ['aMa','cdc','aca'], {a:'actuallyadditions:enori_crystal_block',M:M,c:'#c:seeds',d:'actuallyadditions:iron_casing'}, 1)
    shape('actuallyadditions:long_range_breaker', ['aaa','CcM'], {a:'actuallyadditions:breaker',C:C,c:'actuallyadditions:void_crystal',M:M}, 1)
    shape('actuallyadditions:drill_core', ['aMa','cdc','aca'], {a:'actuallyadditions:enori_crystal',M:M,c:'actuallyadditions:basic_coil',d:'actuallyadditions:restonia_crystal'}, 1)

    // aatiers
    shape('aatiers:iron_display_stand', ['aRa','aca','aaa'], {a:'minecraft:iron_ingot',R:R,c:'actuallyadditions:display_stand'}, 1)
    shape('aatiers:gold_display_stand', ['aaa','aba','aMa'], {a:'minecraft:gold_ingot',b:'aatiers:iron_display_stand',M:M}, 1)
    shape('aatiers:diamond_display_stand', ['aCa','aca','aMa'], {a:'minecraft:diamond',C:C,c:'aatiers:gold_display_stand',M:M}, 1)

    // rftoolscontrol
    shape('rftoolscontrol:advanced_network_card', ['Cbc','ded','cbP'], {C:C,b:'#c:ender_pearls',c:'minecraft:redstone',d:'minecraft:emerald',e:'rftoolscontrol:network_card',P:P}, 1)
    shape('rftoolscontrol:cpu_core_2000', ['Cbc','bdb','cbM'], {C:C,b:'rftoolsbase:dimensionalshard',c:'minecraft:redstone',d:'rftoolscontrol:cpu_core_1000',M:M}, 1)
    shape('rftoolscontrol:craftingstation', ['Mbc','ded','cbc'], {M:M,b:'rftoolscontrol:card_base',c:'minecraft:redstone',d:'minecraft:crafting_table',e:'rftoolsbase:machine_frame'}, 1)

    // rftoolspower
    shape('rftoolspower:dimensionalcell_simple', ['Cbc','ded','PbK'], {C:C,b:'minecraft:diamond',c:'minecraft:redstone_block',d:'minecraft:quartz',e:'rftoolsbase:machine_frame',P:P,K:K}, 1)
    shape('rftoolspower:dimensionalcell', ['Cbc','ded','PgK'], {C:C,b:'minecraft:diamond',c:'minecraft:redstone_block',d:'minecraft:prismarine_shard',e:'rftoolsbase:machine_frame',P:P,g:'minecraft:emerald',K:K}, 1)
    shape('rftoolspower:endergenic', ['Cbc','ded','cbK'], {C:C,b:'#c:ender_pearls',c:'minecraft:diamond',d:'rftoolsbase:infused_enderpearl',e:'rftoolsbase:machine_frame',K:K}, 1)
    shape('rftoolspower:blazing_generator', ['Cbc','ded','cbK'], {C:C,b:'rftoolsbase:infused_diamond',c:'#c:rods/blaze',d:'minecraft:redstone_block',e:'rftoolsbase:machine_frame',K:K}, 1)

    // rftoolsutility
    shape('rftoolsutility:redstone_receiver', ['Cbc','ded','cfP'], {C:C,b:'#c:ender_pearls',c:'minecraft:redstone',d:'minecraft:comparator',e:'rftoolsbase:machine_base',f:'minecraft:redstone_block',P:P}, 1)
    shape('rftoolsutility:matter_receiver', ['Cbb','cdc','PfK'], {C:C,b:'#c:ingots/iron',c:'minecraft:redstone',d:'rftoolsbase:machine_frame',P:P,f:'#c:ender_pearls',K:K}, 1)
    shape('rftoolsutility:matter_transmitter', ['Cbb','cdc','PfK'], {C:C,b:'#c:ender_pearls',c:'minecraft:redstone',d:'rftoolsbase:machine_frame',P:P,f:'#c:ingots/iron',K:K}, 1)
    shape('rftoolsutility:charged_porter', ['Cb ','bcb','Pbe'], {C:C,b:'#c:ender_pearls',c:'minecraft:redstone_block',P:P,e:'#c:ingots/iron'}, 1)
    shape('rftoolsutility:spawner', ['Cbc','def','cgK'], {C:C,b:'minecraft:rotten_flesh',c:'minecraft:redstone',d:'#c:ender_pearls',e:'rftoolsbase:machine_frame',f:'#c:rods/blaze',g:'#c:bones',K:K}, 1)
    shape('rftoolsutility:crafter1', [' M ','bcb',' d '], {M:M,b:'minecraft:crafting_table',c:'rftoolsbase:machine_frame',d:'minecraft:redstone_torch'}, 1)
    shape('rftoolsutility:crafter2', [' C ','bcb',' M '], {C:C,b:'minecraft:crafting_table',c:'rftoolsutility:crafter1',M:M}, 1, true)
    shape('rftoolsutility:environmental_controller', ['Cbc','def','cgK'], {C:C,b:'minecraft:diamond_block',c:'#c:ender_pearls',d:'minecraft:gold_block',e:'rftoolsbase:machine_frame',f:'minecraft:iron_block',g:'minecraft:emerald_block',K:K}, 1)

    // rftoolsbase
    shape('rftoolsbase:machine_infuser', ['aCa','cdc','aea'], {a:'rftoolsbase:dimensionalshard',C:C,c:'minecraft:diamond',d:'rftoolsbase:machine_frame',e:'minecraft:redstone'}, 1)
})
