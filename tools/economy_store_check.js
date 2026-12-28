// node tools/economy_store_check.js — collect JS registrations offline, without Minecraft or a save.
let assert = require('node:assert/strict')
let fs = require('node:fs')
let path = require('node:path')
let vm = require('node:vm')
let root = path.resolve(__dirname, '../minecraft/kubejs')
let registered = new Map(), shops = new Map(), hooks = {}
let persistentData = {
    flags: new Set(), getBoolean(key) { return this.flags.has(key) },
    putBoolean(key, value) { assert.equal(value, true); this.flags.add(key) }
}
let title = key => ({ key, equals: other => other.key === key })
function shipment(id, count) {
    return {
        id, count, equals: other => other.id === id && other.count === count,
        resource: () => api.makeItemResource(id)
    }
}
let api = {
    getShopManager: () => api,
    getPurchasingAgent: player => ({
        getUnitsInBasket: offer => player.basket.get(offer) || 0,
        removeFromBasket: offer => player.basket.delete(offer)
    }),
    getServerShopByName: name => ({ isPresent: () => shops.has(name), get: () => shops.get(name) }),
    createServerShop(name, title) {
        assert(!shops.has(name))
        let offers = new Set()
        function matching(side, product) {
            let rows = [...offers].filter(offer => offer[side].some(s => s.id === product.id))
            rows.isEmpty = () => !rows.length
            return rows
        }
        let shop = {
            offers, allOffers: () => offers, getDisplayName: () => title,
            getTradesOffering: product => matching('goods', product),
            getTradesAsking: product => matching('payment', product),
            withdrawOffer(offer, eject) {
                assert.equal(eject, false)
                return offers.delete(offer)
            },
            addOffer(offer) {
                assert.equal(offer.shop, shop)
                assert(offer.stock)
                assert.equal(offer.goods.length, 1)
                offers.add(offer)
                return { isPresent: () => true }
            }
        }
        shops.set(name, shop)
        return shop
    },
    ftbCoinResource: () => ({ id: 'coin' }), makeBundle: rows => rows,
    makeItemResource: id => ({ id, getStack: () => ({ id, equalsIgnoringCount: item => item.id === id }) })
}
function Offer(shop, goods, payment) {
    return {
        shop, goods, payment, stage: '',
        offering: () => ({ shipments: () => goods }), asking: () => ({ shipments: () => payment }),
        infinite(flag) { this.stock = flag; return this }, isInfiniteOffer() { return this.stock },
        ['gameStage(java.lang.String)'](key) { this.stage = key; return this },
        getGameStage() { return this.stage }, build() { return this },
        isGameStageOK(player) { return !this.stage || player.stages.has(this.stage) }
    }
}
function Menu(id, inventory, source, shop) { this.shop = shop }
Menu.writeMenuData = (buffer, source, selected) => { buffer.shop = selected.get() }
let classes = {
    'api.FTBEconomyAPI': { api: () => api },
    'api.resource.Shipment': { of: (resource, count) => shipment(resource.id, count) },
    'api.shop.TradeOffer$Builder': Offer,
    'registry.menu.ShopMenu': Menu, 'registry.menu.AbstractEconomyMenu': Menu,
    'registry.menu.AbstractEconomyMenu$Source': { command: () => 'command' },
    'registry.block.entity.ShopBlockEntity': { syncToClient(player, shop) { player.synced = shop } },
    'net.minecraft.world.SimpleMenuProvider': function(create) { this.create = create }
}
let scope = {
    global: {}, Java: { loadClass: key => classes[key.replace('dev.ftb.mods.ftbeconomy.', '')] },
    Text: { translate: title }, Item: { of: id => id, exists: () => true },
    FTBQuests: { getServerDataFromPlayer: player => player.team },
    ItemEvents: { rightClicked(id, cb) {
        assert.equal(id, 'ftbeconomy:shop')
        assert(!hooks.portable)
        hooks.portable = cb
    } },
    PlayerEvents: { loggedIn: cb => hooks.login = cb },
    FTBTeamsEvents: { playerJoinedParty: cb => hooks.join = cb, playerLeftParty: cb => hooks.leave = cb },
    StartupEvents: { registry(kind, register) {
        assert.equal(kind, 'item')
        register({ create(id, builder) {
            assert.equal(builder, 'meinfinitycell:infinity_cell')
            assert(!registered.has(id))
            return {
                itemType(target) { registered.set(id, target); return this },
                texture(loc) {
                    assert.equal(loc, id.replace(':', ':item/'))
                    assert(fs.existsSync(path.join(root, 'assets', loc.replace(':', '/textures/') + '.png')))
                }
            }
        } })
    } },
    ServerEvents: { loaded: cb => hooks.load = cb, commandRegistry: cb => hooks.registry = cb }
}
for (let file of ['startup_scripts/economy_cells.js', 'server_scripts/economy_store.js']) {
    vm.runInNewContext(fs.readFileSync(path.join(root, file), 'utf8'), scope, { filename: file })
}
let load = () => hooks.load({ server: { persistentData, scheduleInTicks(n, cb) { assert(n > 0); cb() } } })
scope.Item.exists = id => id !== 'ae2:cell_component_64k'
assert.throws(load, /Missing 64k component/)
assert(!shops.has('ctc_cells'))
scope.Item.exists = () => true
load()
let supplies = shops.get('ctc_supplies'), orders = shops.get('ctc_decor')
let original = [...supplies.offers].find(o => o.goods[0].id === 'immersiveengineering:hammer')
let firstOrder = [...orders.offers][0]
assert(original && firstOrder)
supplies.offers.delete([...supplies.offers].at(-1))
orders.offers.delete([...orders.offers].at(-1))
shops.set('other_shop', {})
load()
assert(supplies.offers.has(original) && orders.offers.has(firstOrder))
assert.deepEqual(shops.get('other_shop'), {})
assert.equal(shops.size, 4)
assert.equal(registered.size, 10)
let permitted = 'dirt snow_block stone_bricks bricks deepslate_bricks gravel sand glass white_concrete black_concrete'
for (let key of permitted.split(' ')) {
    assert.equal(registered.get('crust_to_cosmos:infinity_' + key + '_cell'), 'minecraft:' + key)
}
let cells = new Set([...registered.keys(), 'meinfinitycell:infinity_cobblestone_cell', 'meinfinitycell:infinity_water_cell'])
let radio = fs.readFileSync(path.join(root, 'server_scripts/field_events.js'), 'utf8')
let read = file => JSON.parse(fs.readFileSync(path.join(root, file), 'utf8'))
let locales = ['zh_cn', 'en_us'].map(key => read('assets/crust_to_cosmos/lang/' + key + '.json'))
let station = read('data/crust_to_cosmos/recipe/economy/receiving_station.json')
assert.equal(station.type, 'minecraft:crafting_shapeless')
assert.deepEqual(station.result, { id: 'ftbeconomy:receiving_station', count: 1 })
assert(read('assets/ftbeconomy/lang/zh_cn.json')['block.ftbeconomy.receiving_station'])
let shopRecipe = read('data/crust_to_cosmos/recipe/economy/shop.json')
assert.equal(shopRecipe.type, 'minecraft:crafting_shapeless')
assert.deepEqual(shopRecipe.ingredients.map(i => i.item || '#' + i.tag).sort(),
    ['#c:plates/iron', '#minecraft:signs', 'minecraft:chest', 'minecraft:paper'])
assert.deepEqual(shopRecipe.result, { id: 'ftbeconomy:shop', count: 1 })
let chapters = path.join(root, '../config/ftbquests/quests/chapters')
let quests = new Map()
for (let file of fs.readdirSync(chapters).filter(name => name.startsWith('ctc_') && name.endsWith('.snbt'))) {
    let source = fs.readFileSync(path.join(chapters, file), 'utf8').replaceAll('\r', '')
    for (let block of source.split('\n\tquests: [').at(-1).split('\n\t\t{').slice(1)) {
        let id = block.match(/\n\t\t\tid: "([\dA-F]{16})"/)?.[1]
        if (id) quests.set(id, { era: file.slice(4, 6), tasks: block.split('tasks: [').at(-1) })
    }
}
let total = 0, seen = new Set([...registered.values(), 'minecraft:cobblestone', 'minecraft:water'])
let gates = new Set(), rates = new Map()
let tools = new Set(['immersiveengineering:hammer', 'immersiveengineering:wirecutter', 'immersiveengineering:voltmeter',
    'pipez:wrench', 'crust_to_cosmos:geological_radar', 'ae2:network_tool', 'adv_rocketry:linker',
    'mekanism:geiger_counter', 'mekanism:dosimeter', 'draconicevolution:crystal_binder'])
let parts = [0, 0, 0], toolBudget = [0, 0, 0]
for (let [section, count] of [['supplies', 21], ['decor', 12], ['cells', 12]]) {
    let shop = shops.get('ctc_' + section)
    for (let lang of locales) assert(lang[shop.getDisplayName().key])
    assert.equal(shop.offers.size, count)
    let tiers = [0, 0, 0]
    for (let offer of shop.offers) {
        let selling = section === 'decor'
        let [price, gate] = selling ? offer.goods : offer.payment
        let { id, count: units } = (selling ? offer.payment : offer.goods)[0]
        assert.equal(offer.payment.length, section === 'cells' ? 2 : 1)
        assert(!seen.has(id), 'Duplicate or unlimited resource: ' + id)
        seen.add(id)
        assert(Number.isInteger(units) && units > 0 && units <= 64)
        assert.equal(price.id, 'coin')
        assert(Number.isInteger(price.count) && price.count > 0)
        assert(!radio.includes("'" + id + "'") && !radio.includes('"' + id + '"'), id + ' also accepted by field radio')
        if (section === 'cells') {
            assert(cells.delete(id))
            assert(!radio.includes("'" + registered.get(id) + "'"))
            assert.equal(units, 1)
            assert.equal(offer.stage, '')
            assert.equal(gate.id, 'ae2:cell_component_64k')
            assert.equal(gate.count, 1)
            assert(price.count >= 600 && price.count <= 1200)
            total += price.count
        } else {
            assert(!id.startsWith('minecraft:'), id)
            assert.match(offer.stage, /^ctc_shop_[\dA-F]{16}$/)
            let quest = quests.get(offer.stage.slice(9))
            assert(quest && quest.tasks.includes('id: "' + id + '"') && quest.tasks.includes('type: "item"'),
                'Missing same-item task for ' + id)
            gates.add(offer.stage)
            let tier = Number(quest.era) - 1
            tiers[tier]++
            rates.set(id, price.count / units)
            if (selling) {
                assert(units >= 2 && !tools.has(id) && !/tool|wrench|cell|tank|bucket|hammer|battery|armor/.test(id), id)
                assert(price.count >= [40, 80, 192][tier])
            } else if (tools.delete(id)) {
                assert.equal(units, 1)
                toolBudget[tier] += price.count
            } else {
                assert(price.count / units >= [40, 80, 144][tier])
                parts[tier]++
            }
        }
    }
    if (section !== 'cells') assert.deepEqual(tiers, section === 'decor' ? [4, 4, 4] : [8, 6, 7])
}
assert.equal(cells.size, 0)
assert.equal(tools.size, 0)
assert.deepEqual(parts, [3, 4, 4])
assert.deepEqual(toolBudget, [240, 192, 768])
assert.equal(rates.get('immersiveengineering:component_steel') * 8, 2 * rates.get('immersiveengineering:hammer'))
let parallel = rates.get('crust_to_cosmos:parallel_processor')
assert(2 * rates.get('advanced_ae:quantum_alloy_plate') < parallel + rates.get('advanced_ae:quantum_processor'))
assert(rates.get('mekanism:ultimate_control_circuit') < parallel)
assert.equal(total, 10200)
function literal(name) {
    return { name, executes(callback) { this.run = callback; return this },
        then(branch) { this[branch.name] = branch; return this } }
}
hooks.registry({ commands: { literal }, register: root => hooks[root.name] = root })
let tags = new Set(['another_stage']), complete = new Set(), syncs = 0
let player = {
    basket: new Map(), team: { isCompleted: id => complete.has(id) }, isFake: () => false,
    tell(message) { this.tip = message.key },
    stages: {
        has: key => tags.has(key),
        addNoUpdate(key) { if (tags.has(key)) return false; tags.add(key); return true },
        removeNoUpdate: key => tags.delete(key), sync() { syncs++ }
    },
    'openMenu(net.minecraft.world.MenuProvider,java.util.function.Consumer)'(provider, writer) {
        let buf = {}
        writer(buf)
        assert.equal(provider.create().shop, this.synced)
        assert.equal(buf.shop, this.synced)
    }
}
let checkShop = (section, locked) => {
    let key = section === 'sell' ? 'decor' : section
    if (locked) {
        assert.equal(player.synced, null)
        assert.equal(player.tip, 'shop.crust_to_cosmos.' + key + '.locked')
        for (let locale of ['zh_cn', 'en_us']) {
            let tip = read('assets/ftbeconomy/lang/' + locale + '.json')[player.tip]
            assert.match(tip, /对空气右键|right-click the air/i)
            assert.equal(tip.includes('Shift'), key === 'decor')
        }
    } else {
        assert.equal(player.tip, null)
        assert.equal(player.synced, shops.get('ctc_' + key))
    }
}
let open = (section, locked = false) => {
    let command = section === 'supplies' ? hooks.shop : hooks.shop[section]
    player.tip = player.synced = null
    assert.equal(command.run({ getSource: () => ({ getPlayerOrException: () => player }) }), 1)
    checkShop(section, locked)
}
function portable(section, locked, override = {}) {
    let canceled = 0, cooldown = 0
    let item = Object.freeze({ getItem: () => 'ftbeconomy:shop', count: 1 })
    player.tip = player.synced = null
    player.isShiftKeyDown = () => section === 'decor'
    player.getCooldowns = () => ({ addCooldown(id, ticks) {
        assert.equal(id, item.getItem())
        assert(ticks > 0)
        cooldown++
    } })
    hooks.portable({
        server: {}, player, item, getHand: () => ({ name: () => 'MAIN_HAND' }),
        target: { block: null, entity: null }, cancel() { canceled++ }, ...override
    })
    assert.equal(item.count, 1)
    assert.equal(canceled, section ? 1 : 0)
    assert.equal(cooldown, canceled)
    if (section) checkShop(section, locked)
    else assert.deepEqual([player.tip, player.synced], [null, null])
}
hooks.login({ player })
for (let ignored of [{ server: null }, { getHand: () => ({ name: () => 'OFF_HAND' }) },
    { player: { isFake: () => true } }, { target: { block: {} } }, { target: { entity: {} } }]) {
    portable(null, false, ignored)
}
portable('supplies', true)
portable('decor', true)
for (let command of ['supplies', 'sell', 'decor', 'cells']) open(command, command !== 'cells')
assert.equal(syncs, 0)
complete.add('47C1010000012100')
portable('supplies')
portable('decor', true)
open('supplies')
assert.deepEqual(tags, new Set(['another_stage', 'ctc_shop_47C1010000012100']))
for (let key of gates) complete.add(key.slice(9))
portable('decor')
open('sell')
open('decor')
open('supplies')
assert.equal(syncs, 2)
assert.deepEqual(tags, new Set(['another_stage', ...gates]))
for (let reset of [hooks.join, hooks.leave]) {
    let cell = [...shops.get('ctc_cells').offers][0]
    player.basket.set(cell, 1)
    player.basket.set(original, 2)
    player.basket.set(firstOrder, 4)
    reset({ player })
    assert.deepEqual(tags, new Set(['another_stage']))
    assert.deepEqual(player.basket, new Map([[cell, 1]]))
    hooks.login({ player })
    assert.equal(tags.size, gates.size + 1)
}
complete.clear()
portable('supplies', true)
open('sell', true)
assert.deepEqual(tags, new Set(['another_stage']))

// Existing-world fixtures use the old published prices, independent of the migration table.
let cellsShop = shops.get('ctc_cells'), savedCells = [...cellsShop.offers]
savedCells[0].payment[0].count = 777
persistentData.flags.clear()
supplies.offers.clear()
orders.offers.clear()
function seed(shop, id, units, price) {
    let offer = new Offer(shop, [shipment(id, units)], [shipment('coin', price)]).infinite(true)
    shop.offers.add(offer)
    return offer
}
let retired = []
for (let [shop, rows] of [
    [supplies, 'bread:8:8 baked_potato:16:14 cookie:24:10 pumpkin_pie:8:18 cake:1:24 torch:32:12 lantern:4:24 scaffolding:32:24'],
    [orders, 'candle:8:12 flower_pot:4:16 glow_item_frame:4:32 ' +
        'white_glazed_terracotta:32:24 blue_glazed_terracotta:32:24 cyan_glazed_terracotta:32:24 ' +
        'orange_glazed_terracotta:32:24 yellow_glazed_terracotta:32:24 magenta_glazed_terracotta:32:24']
]) {
    for (let row of rows.split(' ')) {
        let [name, units, price] = row.split(':')
        retired.push(seed(shop, 'minecraft:' + name, +units, +price))
    }
}
let custom = [
    seed(supplies, 'minecraft:bread', 8, 9),
    seed(supplies, 'minecraft:cookie', 25, 10),
    seed(orders, 'minecraft:candle', 8, 12).infinite(false),
    seed(orders, 'minecraft:flower_pot', 4, 16)['gameStage(java.lang.String)']('other'),
    seed(supplies, 'minecraft:cake', 1, 24),
    seed(supplies, 'minecraft:torch', 32, 12),
    seed(supplies, 'minecraft:lantern', 4, 24),
    seed(supplies, 'immersiveengineering:hammer', 1, 111),
    seed(orders, 'coin', 6, 1)
]
custom[4].payment.push(shipment('minecraft:egg', 1))
custom[5].goods.push(shipment('minecraft:coal', 1))
custom[6].goods[0].resource = () => api.makeItemResource('minecraft:lantern[custom_name="Mine"]')
custom[8].payment[0] = shipment('immersiveengineering:component_steel', 12)
load()
assert.equal(retired.length, 17)
for (let row of retired) assert(!row.shop.offers.has(row))
assert.equal(supplies.offers.size + orders.offers.size, 33 + custom.length - 2)
// Recreating a matching offer after the migration must be safe, even across restarts.
custom.push(seed(supplies, 'minecraft:bread', 8, 8))
load()
for (let row of custom) assert(row.shop.offers.has(row))
assert.equal(cellsShop.offers.size, 12)
for (let row of savedCells) assert(cellsShop.offers.has(row))
assert.equal(savedCells[0].payment[0].count, 777)
assert.deepEqual(shops.get('other_shop'), {})
// Ambiguous duplicate rows and an unrelated shop using a custom title must survive.
persistentData.flags.clear()
let duplicate = seed(supplies, 'minecraft:bread', 8, 8)
let renamed = seed(orders, 'minecraft:candle', 8, 12)
orders.getDisplayName = () => title('custom_store')
load()
for (let row of [...custom, duplicate, renamed]) assert(row.shop.offers.has(row))
console.log('Offline catalog OK: shop recipe, 2 handheld actions, 3 shops, 4 command paths, 11 parts + 10 tools, 12 buybacks,', gates.size,
    'quest gates, 12 cells for', total, 'coins + components. Migration, custom rows and repeat setup OK.')
