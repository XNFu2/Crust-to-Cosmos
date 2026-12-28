// Only single, fixed block keys. The water and cobblestone cells already belong to ME Infinity Cell.
global.ctcStoreCells = [
    ['dirt', 600], ['snow_block', 600], ['stone_bricks', 720], ['bricks', 840],
    ['deepslate_bricks', 840], ['gravel', 960], ['sand', 960], ['glass', 1080],
    ['white_concrete', 1200], ['black_concrete', 1200]
]

StartupEvents.registry('item', event => {
    for (let row of global.ctcStoreCells) {
        let name = 'infinity_' + row[0] + '_cell'
        event.create('crust_to_cosmos:' + name, 'meinfinitycell:infinity_cell')
            .itemType('minecraft:' + row[0])
            .texture('crust_to_cosmos:item/' + name)
    }
})
