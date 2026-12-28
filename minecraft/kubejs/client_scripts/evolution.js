// 只隐藏旋律、恒星两档机器和仅能用于高阶机器的升级插件。配方由 tools/industry/evolution.py 关闭。
RecipeViewerEvents.removeEntriesCompletely('item', event => {
    for (let id of [
        'enderio_evolution:melodic_alloy_smelter',
        'enderio_evolution:melodic_alloy_sag_mill',
        'enderio_evolution:melodic_alloy_vat',
        'enderio_evolution:melodic_capacitor_bank',
        'enderio_evolution:stellar_alloy_smelter',
        'enderio_evolution:stellar_alloy_sag_mill',
        'enderio_evolution:stellar_alloy_vat',
        'enderio_evolution:stellar_capacitor_bank',
        'enderio_evolution:stellar_infinity_generator',
        'enderio_evolution:melodic_batch_upgrade',
        'enderio_evolution:melodic_stack_upgrade',
        'enderio_evolution:stellar_batch_upgrade',
        'enderio_evolution:stellar_stack_upgrade'
    ]) {
        event.remove(id)
    }
})
