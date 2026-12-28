// FTB Economy 21.1.1 stores server shops in the world. Keep the short names (including ctc_decor).
let ctcStoreApi = Java.loadClass('dev.ftb.mods.ftbeconomy.api.FTBEconomyAPI')
let ctcShipment = Java.loadClass('dev.ftb.mods.ftbeconomy.api.resource.Shipment')
let ctcOffer = Java.loadClass('dev.ftb.mods.ftbeconomy.api.shop.TradeOffer$Builder')

// Item, units, coins, FTB quest that already requires this exact item. Keep the full hex ID as a string.
let ctcFactoryGoods = [
    ['immersiveengineering:hammer', 1, 24, '47C1010000012100'],
    ['immersiveengineering:wirecutter', 1, 24, '47C1010000012100'],
    ['immersiveengineering:voltmeter', 1, 48, '47C1010000043000'],
    ['pipez:wrench', 1, 24, '47C1010000042700'],
    ['crust_to_cosmos:geological_radar', 1, 120, '47C1010000020300'],
    ['immersiveengineering:plate_duroplast', 2, 80, '47C1010000031300'],
    ['immersiveengineering:component_electronic_adv', 2, 96, '47C1010000035000'],
    ['crust_to_cosmos:industrial_control_unit', 1, 160, '47C1010000011400'],

    ['ae2:network_tool', 1, 144, '47C10247C268A800'],
    ['adv_rocketry:linker', 1, 48, '47C102714552F000'],
    ['crust_to_cosmos:orbital_frame', 2, 160, '47C1025F78881D00'],
    ['crust_to_cosmos:beam_crystal', 1, 288, '47C1029BD6263200'],
    ['adv_rocketry:advanced_circuit', 2, 192, '47C10299FC91EA00'],
    ['ae2:cell_component_16k', 1, 320, '47C10288B2167900'],

    ['mekanism:geiger_counter', 1, 144, '47C1032517545900'],
    ['mekanism:dosimeter', 1, 144, '47C1032517545900'],
    ['draconicevolution:crystal_binder', 1, 480, '47C1034682A78F00'],
    ['crust_to_cosmos:osmium_contact', 2, 288, '47C103722F339200'],
    ['crust_to_cosmos:parallel_processor', 1, 384, '47C1035C8534D200'],
    ['crust_to_cosmos:isotope_matrix', 1, 600, '47C103080254F900'],
    ['advanced_ae:quantum_processor', 1, 480, '47C103F2C587E200']
]

// Plain, stackable surplus only. A buyback offers coins and asks for exactly one kind of item.
let ctcFactoryOrders = [
    ['immersiveengineering:component_steel', 8, 48, '47C1010000011100'],
    ['crust_to_cosmos:electromechanical_relay', 8, 40, '47C1010000011200'],
    ['immersiveengineering:component_electronic', 8, 56, '47C1010000011300'],
    ['crust_to_cosmos:pressed_contact', 8, 64, '47C1010000013400'],

    ['powah:steel_energized', 16, 80, '47C102442F65D800'],
    ['enderio:energetic_alloy_ingot', 16, 96, '47C10248727E5900'],
    ['pneumaticcraft:solar_wafer', 8, 112, '47C10251D9006F00'],
    ['appflux:energy_processor', 4, 144, '47C1028234F96E00'],

    ['mekanism:alloy_atomic', 8, 192, '47C1031E54159E00'],
    ['mekanism:ultimate_control_circuit', 4, 224, '47C10309FA9C2800'],
    ['extendedae:concurrent_processor', 4, 256, '47C103400FE48F00'],
    ['advanced_ae:quantum_alloy_plate', 2, 400, '47C103CCE5BF5700']
]

let ctcOldShopRows = {
    supplies: [
        ['bread', 8, 8], ['baked_potato', 16, 14], ['cookie', 24, 10], ['pumpkin_pie', 8, 18],
        ['cake', 1, 24], ['torch', 32, 12], ['lantern', 4, 24], ['scaffolding', 32, 24]
    ],
    decor: [
        ['candle', 8, 12], ['flower_pot', 4, 16], ['glow_item_frame', 4, 32],
        ['white_glazed_terracotta', 32, 24], ['blue_glazed_terracotta', 32, 24],
        ['cyan_glazed_terracotta', 32, 24], ['orange_glazed_terracotta', 32, 24],
        ['yellow_glazed_terracotta', 32, 24], ['magenta_glazed_terracotta', 32, 24]
    ]
}

function ctcRetireShopRows(data, shop, section, title, api) {
    let key = 'ctc_factory_migration_1_' + section
    if (data.getBoolean(key) || !shop.getDisplayName().equals(title)) return
    // Withdraw at most one unmodified legacy row per signature. Never eject stock or clear the shop.
    for (let row of ctcOldShopRows[section]) {
        let product = api.makeItemResource(Item.of('minecraft:' + row[0]))
        let goods = ctcShipment.of(product, row[1])
        let coins = ctcShipment.of(api.ftbCoinResource(), row[2])
        let old = null
        for (let offer of shop.getTradesOffering(product)) {
            if (!offer.isInfiniteOffer() || String(offer.getGameStage()) !== '') continue
            let output = offer.offering().shipments()
            let payment = offer.asking().shipments()
            if (output.length !== 1 || payment.length !== 1) continue
            if (!goods.equals(output[0]) || !coins.equals(payment[0])) continue
            if (!output[0].resource().getStack().equalsIgnoringCount(product.getStack())) continue
            if (old !== null) { old = null; break } // indistinguishable duplicates
            old = offer
        }
        if (old !== null && !shop.withdrawOffer(old, false)) {
            console.error('[CTC] Could not retire ' + row[0] + ' in ctc_' + section)
            return
        }
    }
    data.putBoolean(key, true)
}

function ctcSupplyShop(data, section, rows) {
    let api = ctcStoreApi.api()
    let manager = api.getShopManager()
    let component = null
    if (section === 'cells') {
        if (!Item.exists('ae2:cell_component_64k')) throw Error('[CTC] Missing 64k component')
        component = api.makeItemResource(Item.of('ae2:cell_component_64k'))
    }
    let name = 'ctc_' + section
    let title = Text.translate('shop.crust_to_cosmos.' + section)
    let existing = manager.getServerShopByName(name)
    let shop = existing.isPresent() ? existing.get() : manager.createServerShop(name, title)
    if (section !== 'cells') ctcRetireShopRows(data, shop, section, title, api)
    let buyback = section === 'decor'
    for (let row of rows) {
        if (!Item.exists(row[0])) {
            console.error('[CTC] Missing shop item ' + row[0])
            continue
        }
        let product = api.makeItemResource(Item.of(row[0]))
        let matches = buyback ? shop.getTradesAsking(product) : shop.getTradesOffering(product)
        if (!matches.isEmpty()) continue
        let items = api.makeBundle([ctcShipment.of(product, row[1])])
        let payment = [ctcShipment.of(api.ftbCoinResource(), row[2])]
        if (component !== null) payment.push(ctcShipment.of(component, 1))
        let coins = api.makeBundle(payment)
        let builder = buyback ? new ctcOffer(shop, coins, items) : new ctcOffer(shop, items, coins)
        if (row[3]) builder['gameStage(java.lang.String)']('ctc_shop_' + row[3])
        let offer = builder.infinite(true).build()
        if (!shop.addOffer(offer).isPresent()) console.error('[CTC] Could not add ' + row[0] + ' to ' + name)
    }
}

// Both mods handle ServerStartingEvent. Wait until FTB Economy has finished loading this world.
ServerEvents.loaded(event => {
    event.server.scheduleInTicks(1, () => {
        let data = event.server.persistentData
        ctcSupplyShop(data, 'supplies', ctcFactoryGoods)
        ctcSupplyShop(data, 'decor', ctcFactoryOrders)
        let cells = [
            ['meinfinitycell:infinity_cobblestone_cell', 1, 600],
            ['meinfinitycell:infinity_water_cell', 1, 600]
        ]
        for (let row of global.ctcStoreCells) {
            cells.push(['crust_to_cosmos:infinity_' + row[0] + '_cell', 1, row[1]])
        }
        ctcSupplyShop(data, 'cells', cells)
    })
})

// FTB XMod Compat supplies FTBQuests and the KubeJS stage provider. Sync just our own tags once.
function ctcRefreshShopStages(player, clear) {
    if (!player || player.isFake()) return
    let team = clear ? null : FTBQuests.getServerDataFromPlayer(player)
    let stages = player.stages
    let dirty = false
    let revoked = []
    for (let row of ctcFactoryGoods.concat(ctcFactoryOrders)) {
        let quest = row[3]
        if (!quest) continue
        let key = 'ctc_shop_' + quest
        let unlocked = team !== null && team.isCompleted(quest)
        if (unlocked) {
            if (stages.addNoUpdate(key)) dirty = true
        } else if (stages.removeNoUpdate(key)) {
            revoked.push(key)
            dirty = true
        }
    }
    if (dirty) stages.sync()
    // FTB checks game stages when editing the basket. Drop stale reservations after a team change.
    if (revoked.length === 0) return
    let api = ctcStoreApi.api()
    let agent = api.getPurchasingAgent(player)
    for (let name of ['ctc_supplies', 'ctc_decor']) {
        let shop = api.getShopManager().getServerShopByName(name)
        if (!shop.isPresent()) continue
        for (let offer of shop.get().allOffers()) {
            if (revoked.indexOf(String(offer.getGameStage())) < 0) continue
            if (agent.getUnitsInBasket(offer) > 0 && !agent.removeFromBasket(offer))
                console.error('[CTC] Could not release locked reservation in ' + name)
        }
    }
}

PlayerEvents.loggedIn(event => ctcRefreshShopStages(event.player, false))
FTBTeamsEvents.playerJoinedParty(event => ctcRefreshShopStages(event.player, true))
FTBTeamsEvents.playerLeftParty(event => ctcRefreshShopStages(event.player, true))

// Match FTB Economy's own command menu, including its extra client data. No admin command access.
function ctcOpenShop(player, section) {
    let shop = ctcStoreApi.api().getShopManager().getServerShopByName('ctc_' + section)
    if (!shop.isPresent()) {
        console.error('[CTC] Missing server shop ctc_' + section)
        return 0
    }
    let shopBlock = Java.loadClass('dev.ftb.mods.ftbeconomy.registry.block.entity.ShopBlockEntity')
    let shopMenu = Java.loadClass('dev.ftb.mods.ftbeconomy.registry.menu.ShopMenu')
    let economyMenu = Java.loadClass('dev.ftb.mods.ftbeconomy.registry.menu.AbstractEconomyMenu')
    let source = Java.loadClass('dev.ftb.mods.ftbeconomy.registry.menu.AbstractEconomyMenu$Source').command()
    let provider = Java.loadClass('net.minecraft.world.SimpleMenuProvider')
    let store = shop.get()
    if (section !== 'cells') {
        ctcRefreshShopStages(player, false)
        let visible = false
        for (let offer of store.allOffers()) {
            if (offer.isGameStageOK(player)) { visible = true; break }
        }
        if (!visible) {
            player.tell(Text.translate('shop.crust_to_cosmos.' + section + '.locked'))
            return 1
        }
    }
    let menu = new provider((id, inventory, owner) => new shopMenu(id, inventory, source, store), store.getDisplayName())
    shopBlock.syncToClient(player, store)
    player['openMenu(net.minecraft.world.MenuProvider,java.util.function.Consumer)'](
        menu, buffer => economyMenu.writeMenuData(buffer, source, shop))
    return 1
}

// A placed shop belongs to its player. Only use the portable shortcut when aiming at air.
ItemEvents.rightClicked('ftbeconomy:shop', event => {
    if (!event.server || String(event.getHand().name()) !== 'MAIN_HAND') return
    let player = event.player
    if (player.isFake() || event.target.block || event.target.entity) return
    // KubeJS skips items on cooldown. Avoid duplicate menus and repeated locked messages.
    player.getCooldowns().addCooldown(event.item.getItem(), 6)
    ctcOpenShop(player, player.isShiftKeyDown() ? 'decor' : 'supplies')
    event.cancel()
})

ServerEvents.commandRegistry(event => {
    let commands = event.commands
    let open = section => ctx => ctcOpenShop(ctx.getSource().getPlayerOrException(), section)
    event.register(commands.literal('shop')
        .executes(open('supplies'))
        .then(commands.literal('sell').executes(open('decor')))
        .then(commands.literal('decor').executes(open('decor')))
        .then(commands.literal('cells').executes(open('cells'))))
})
