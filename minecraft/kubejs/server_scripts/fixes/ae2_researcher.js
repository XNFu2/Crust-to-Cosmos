// AE2 19.2.20 的 InitVillager 在四级先收购物质球，再出售运算、工程、逻辑和硅模板。
// 注册时还没有村民，不能用空实体试算报价。升级或交易池变化时保留原表，等待复核。
let ctcResearcherTrades = Java.loadClass('net.neoforged.neoforge.event.village.VillagerTradesEvent')
let ctcResearcherPriority = Java.loadClass('net.neoforged.bus.api.EventPriority')
let ctcResearcherBuy = Java.loadClass('net.minecraft.world.entity.npc.VillagerTrades$EmeraldForItems')
let ctcResearcherSell = Java.loadClass('net.minecraft.world.entity.npc.VillagerTrades$ItemsForEmeralds')

NativeEvents.onEvent(ctcResearcherPriority.LOWEST, ctcResearcherTrades, event => {
    if (String(event.getType()) !== 'ae2:fluix_researcher') return
    let offers = event.getTrades().get(4)
    if (String(Platform.getInfo('ae2').getVersion()) !== '19.2.20' ||
        !offers || offers.size() !== 5 || !(offers.get(0) instanceof ctcResearcherBuy)) {
        console.warn('[CTC] 未识别的 AE2 版本或研究员四级交易表，保留全部交易')
        return
    }
    for (let i = 1; i < 5; i++) {
        if (!(offers.get(i) instanceof ctcResearcherSell)) {
            console.warn('[CTC] 研究员四级交易类型已变化，保留全部交易')
            return
        }
    }
    offers.subList(1, 5).clear()
    console.info('[CTC] ae2:fluix_researcher 四级已移除四种压印模板交易')
})
