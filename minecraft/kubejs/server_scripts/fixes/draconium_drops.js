// DE 3.1.4.633 在 HIGH 优先级直接生成龙粉实体，不经过战利品表或掉落列表。
// 只在两种龙结算前关闭这项内存配置，保留龙心、龙蛋和其他掉落，不改写混合配置文件。
let ctcDragonDrops = Java.loadClass('net.neoforged.neoforge.event.entity.living.LivingDropsEvent')
let ctcDragonPriority = Java.loadClass('net.neoforged.bus.api.EventPriority')
let ctcEnderDragon = Java.loadClass('net.minecraft.world.entity.boss.enderdragon.EnderDragon')
let ctcGuardian = Java.loadClass('com.brandon3055.draconicevolution.entity.guardian.DraconicGuardianEntity')
let ctcDEConfig = Java.loadClass('com.brandon3055.draconicevolution.DEConfig')

NativeEvents.onEvent(ctcDragonPriority.HIGHEST, ctcDragonDrops, event => {
    let entity = event.getEntity()
    if (entity instanceof ctcEnderDragon || entity instanceof ctcGuardian) {
        ctcDEConfig.dragonDustLootModifier = 0
    }
})
