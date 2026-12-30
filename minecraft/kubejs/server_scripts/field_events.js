// 野外电台。主题序号随世界保存，扩充时只在末尾追加。每项货物依次为 ID、名称、数量、可选的整单定价。
let ctcRadio = [
    ['雪线停电', '值班室要生炉子，电工在等新线，控制柜也得换板。', [
        ['minecraft:charcoal', '木炭', 48],
        ['immersiveengineering:wirecoil_copper', '低压线圈', 8],
        ['pneumaticcraft:printed_circuit_board', '组装好的印刷电路板', 2]
    ]],
    ['盐湖涨水', '先把缆绳拴紧。泵站缺管道，堤坝还得铺防渗层。', [
        ['minecraft:string', '线', 32],
        ['immersiveengineering:fluid_pipe', '流体管道', 12],
        ['mekanism:hdpe_sheet', '高密度聚乙烯片', 4]
    ]],
    ['驮队换班', '驮马在山口歇脚。给马添草料，给货场修栈桥，或帮忙装分拣机。', [
        ['minecraft:hay_block', '干草捆', 8],
        ['immersiveengineering:treated_wood_horizontal', '防腐木板（水平花纹）', 32],
        ['ae2:printed_logic_processor', '逻辑电路板', 6]
    ]],
    ['峡谷复测', '老地图少画了一道断层。测绘队要补图纸、架高观测台、重算坐标。', [
        ['minecraft:paper', '纸', 48],
        ['immersiveengineering:steel_scaffolding_standard', '钢脚手架（标准）', 12],
        ['ae2:printed_calculation_processor', '运算电路板', 6]
    ]],
    ['矿车夜班', '夜班车要加挂两节。车工缺皮垫，养路队缺轨，信号房缺电路板。', [
        ['minecraft:leather', '皮革', 12],
        ['minecraft:rail', '铁轨', 24],
        ['ae2:printed_engineering_processor', '工程电路板', 2]
    ]],
    ['海港开秤', '海带干货要装船。补齐最后一批货，或帮码头铺传送带、做防潮包装。', [
        ['minecraft:dried_kelp_block', '干海带块', 8],
        ['immersiveengineering:conveyor_basic', '传送带', 12],
        ['pneumaticcraft:plastic', '塑料片', 16]
    ]],
    ['温室催芽', '月面温室发来第一张苗床照片。补一批肥料，换上隔热窗，或给气闸加一圈密封。', [
        ['minecraft:bone_meal', '骨粉', 48],
        ['immersiveengineering:insulating_glass', '绝缘玻璃', 8],
        ['crust_to_cosmos:pressure_seal', '耐压密封件', 2]
    ]],
    ['吊笼试车', '新吊笼要下到井底。座椅还没铺垫子，卷筒要缠钢索，笼门得装上开合装置。', [
        ['minecraft:white_wool', '白色羊毛', 16],
        ['immersiveengineering:wirecoil_structure_steel', '钢线圈', 8],
        ['crust_to_cosmos:servo_actuator', '伺服执行器', 2]
    ]],
    ['泉眼留样', '钻孔里冒出了带气泡的泉水。化验员要带回小瓶样品、整桶原水，还想接管测压。', [
        ['minecraft:glass_bottle', '玻璃瓶', 32],
        ['immersiveengineering:metal_barrel', '金属桶', 2],
        ['crust_to_cosmos:reinforced_hose', '高压软管', 4]
    ]],
    ['炉前开浇', '第一炉铁水要浇成车轮。烘模缺煤，炉衬差几块砖，感应加热器还少一组线圈。', [
        ['minecraft:coal', '煤炭', 32],
        ['immersiveengineering:blastbrick', '高炉砖', 6],
        ['immersiveengineering:coil_mv', '琥珀金线圈', 2]
    ]],
    ['糖厂赶集', '明早赶集。缺口可以直接拿糖补，也可以送滤布或榨机齿轮，让夜班再榨一锅。', [
        ['minecraft:sugar', '糖', 48],
        ['immersiveengineering:hemp_fabric', '坚韧布料', 16],
        ['pneumaticcraft:compressed_iron_gear', '压缩铁齿轮', 4]
    ]],
    ['浮空邮局', '邮差要试飞新航线。信柜里缺羽毛笔，系留塔得送电，邮艇还要换一块航电板。', [
        ['minecraft:feather', '羽毛', 16],
        ['immersiveengineering:wirecoil_electrum', '中压线圈', 8],
        ['crust_to_cosmos:avionics_board', '航电板', 1]
    ]],
    ['矿区号外', '新矿脉的消息赶上了晚报。印刷房等着添墨、换印版，还想给折页机装个计数器。', [
        ['minecraft:ink_sac', '墨囊', 12],
        ['immersiveengineering:sheetmetal_iron', '铁板金属', 12],
        ['ae2:logic_processor', '逻辑处理器', 4]
    ]],
    ['隧道听诊', '岩壁里传来空响。勘探队要用燧石敲击岩壁，浇筑测点，给拾音器装防潮电路。', [
        ['minecraft:flint', '燧石', 32],
        ['immersiveengineering:concrete', '混凝土', 24],
        ['crust_to_cosmos:sealed_circuit', '封装电路', 2]
    ]],
    ['冷库试藏', '试藏的第一批果蔬选了南瓜。库门要装升降架，制冷机还差一只集流器。', [
        ['minecraft:pumpkin', '南瓜', 24],
        ['immersiveengineering:light_engineering', '轻型工程块', 4],
        ['crust_to_cosmos:cryogenic_manifold', '低温集流器', 1, 300]
    ]],
    ['风洞校准', '试飞队用竹片搭机翼模型。风洞口得架一道防护网，机舱里要记录每一次偏转。', [
        ['minecraft:bamboo', '竹子', 60],
        ['immersiveengineering:steel_fence', '钢栅栏', 16],
        ['crust_to_cosmos:inertial_unit', '惯性制导组件', 1, 240]
    ]],
    ['潜艇出坞', '船员的伙食还差一餐鱼。船厂正封铝制外壳，最后一排舷窗也等着装玻璃。', [
        ['minecraft:cooked_cod', '熟鳕鱼', 12],
        ['immersiveengineering:sheetmetal_aluminum', '铝板金属', 12],
        ['mekanism:structural_glass', '结构玻璃', 6]
    ]],
    ['雷暴追踪', '观测员要给探空气球染红色。地面站要接备用电源，试验台想测雷击时的磁场。', [
        ['minecraft:red_dye', '红色染料', 32],
        ['immersiveengineering:connector_lv', '低压接线器', 12],
        ['crust_to_cosmos:field_coil', '聚能线圈', 1, 360]
    ]]
]
let ctcRadioPay = [32, 80, 160]
let ctcRadioPeriod = 72000

function ctcRadioPrice(radio, slot) {
    let price = radio.theme[2][slot][3] || ctcRadioPay[slot]
    return price * (radio.rush === slot ? 1.5 : 1)
}

function ctcRadioIssue(server) {
    // KubeJS 2101.7.2 的 LevelMixin 和 EntityMixin 用 @RemapForJS 改名。
    let time = server.getOverworld().getTime()
    let issue = 1 + Math.floor(time / ctcRadioPeriod)
    let data = server.persistentData
    let index = data.getInt('ctc_radio_theme') - 1
    let rush = data.getInt('ctc_radio_rush') - 1
    let valid = index >= 0 && index < ctcRadio.length
    let renew = data.getInt('ctc_radio_issue') !== issue || !valid
    if (renew) {
        // 每轮抽完才重置，跨轮避开上一期。一个整数记录至多 30 个主题。
        let previous = valid ? 1 << index : 0
        let used = data.getInt('ctc_radio_used') | previous
        let all = (1 << ctcRadio.length) - 1
        if ((used & all) === all) used = 0
        let pool = []
        for (let i = 0; i < ctcRadio.length; i++) {
            if (i !== index && !(used & (1 << i))) pool.push(i)
        }
        index = pool[Math.floor(Math.random() * pool.length)]
        data.putInt('ctc_radio_used', used | (1 << index))
        data.putInt('ctc_radio_theme', index + 1)
        data.putInt('ctc_radio_issue', issue)
    }
    if (renew || rush < 0 || rush >= ctcRadioPay.length) {
        rush = Math.floor(Math.random() * ctcRadioPay.length)
        data.putInt('ctc_radio_rush', rush + 1)
    }
    return { index, issue, theme: ctcRadio[index], rush, minutes: Math.ceil((ctcRadioPeriod - time % ctcRadioPeriod) / 1200) }
}

function ctcRadioThemeKey(radio, field) {
    return 'radio.crust_to_cosmos.theme.' + (radio.index + 1) + '.' + field
}

function ctcRadioItem(radio, slot) {
    return Text.translate('radio.crust_to_cosmos.item.' + (radio.index + 1) + '.' + (slot + 1))
}

// 只让独立的按钮组件响应点击，避免标题、物品名和相邻按钮继承交货事件。
function ctcRadioButton(kind, command, hint) {
    let button = Text.translate('radio.crust_to_cosmos.btn.' + kind).underlined().clickRunCommand(command).hover(hint)
    return kind === 'submit' ? button.green() : button.aqua()
}

function ctcRadioView() {
    return ctcRadioButton('view', '/ctcfield', Text.translate('radio.crust_to_cosmos.btn.view.hint'))
}

function ctcRadioSound(muted) {
    return muted
        ? ctcRadioButton('unmute', '/ctcfield unmute', Text.translate('radio.crust_to_cosmos.btn.unmute.hint'))
        : ctcRadioButton('mute', '/ctcfield mute', Text.translate('radio.crust_to_cosmos.btn.mute.hint'))
}

function ctcRadioMessage(body) {
    return Text.empty().append(Text.translate('radio.crust_to_cosmos.prefix').gold()).append(body)
}

function ctcRadioAlert(player) {
    if (player.isFake()) return
    let server = player.getServer()
    let data = server.persistentData
    let key = 'ctc_radio_' + player.getStringUuid()
    if (data.getBoolean(key + '_mute')) return
    let radio = ctcRadioIssue(server)
    if (data.getInt(key + '_seen') >= radio.issue || data.getInt(key) >= radio.issue) return
    let row = radio.theme[2][radio.rush]
    player.tell(ctcRadioMessage(Text.translate('radio.crust_to_cosmos.alert',
        Text.translate(ctcRadioThemeKey(radio, 'title')),
        ctcRadioItem(radio, radio.rush),
        String(row[2]),
        String(ctcRadioPrice(radio, radio.rush))))
        .append(ctcRadioView()).append(Text.literal(' ')).append(ctcRadioSound(false)))
    data.putInt(key + '_seen', radio.issue)
}

PlayerEvents.loggedIn(event => ctcRadioAlert(event.player))
ServerEvents.tick(event => {
    let server = event.server
    if (server.getOverworld().getTime() % ctcRadioPeriod !== 0) return
    for (let player of server.players) ctcRadioAlert(player)
})

function ctcRadioShow(player, radio, delivered, muted) {
    player.tell(Text.empty()
        .append(Text.translate('radio.crust_to_cosmos.header', String(radio.issue)).gold())
        .append(Text.translate(ctcRadioThemeKey(radio, 'title')))
        .append(Text.translate('radio.crust_to_cosmos.remaining', String(radio.minutes)).gray()))
    player.tell(Text.translate(ctcRadioThemeKey(radio, 'desc')))
    radio.theme[2].forEach((row, i) => {
        let price = Text.translate('radio.crust_to_cosmos.price', String(ctcRadioPrice(radio, i)))
        let itemName = ctcRadioItem(radio, i)
        let countText = String(row[2])
        let cargo = Text.translate('radio.crust_to_cosmos.cargo', itemName, countText)
        let line = Text.empty()
        if (!delivered) {
            let hint = Text.translate('radio.crust_to_cosmos.btn.submit.hint', itemName, countText, price, row[0])
            line.append(ctcRadioButton('submit', '/ctcfield send ' + radio.issue + ' ' + (i + 1), hint))
                .append(Text.literal(' '))
        }
        line.append(cargo.hover(Text.literal(row[0])))
            .append(Text.literal('  '))
            .append(price.yellow())
        if (i === radio.rush) line.append(Text.translate('radio.crust_to_cosmos.rush_tag').gold())
        player.tell(line)
    })
    let note = Text.translate(delivered ? 'radio.crust_to_cosmos.note.delivered' : 'radio.crust_to_cosmos.note.open')
    player.tell(Text.empty().append(note.gray()).append(ctcRadioSound(muted)))
}

function ctcRadioCommand(player, action, number, choice) {
    let server = player.getServer()
    let data = server.persistentData
    let key = 'ctc_radio_' + player.getStringUuid()
    let reject = message => {
        player.tell(ctcRadioMessage(message).append(ctcRadioView()))
        return 0
    }
    if (action === 'mute' || action === 'unmute') {
        let muted = action === 'mute'
        data.putBoolean(key + '_mute', muted)
        player.tell(ctcRadioMessage(Text.translate(muted ? 'radio.crust_to_cosmos.muted' : 'radio.crust_to_cosmos.unmuted'))
            .append(ctcRadioView()).append(Text.literal(' ')).append(ctcRadioSound(muted)))
        return 1
    }
    let radio = ctcRadioIssue(server)
    let rows = radio.theme[2]
    let last = data.getInt(key)
    if (action === 'show') {
        ctcRadioShow(player, radio, last >= radio.issue, data.getBoolean(key + '_mute'))
        data.putInt(key + '_seen', radio.issue)
        return 1
    }
    if (number !== radio.issue) return reject(Text.translate('radio.crust_to_cosmos.err.expired'))
    if (last >= radio.issue) return reject(Text.translate('radio.crust_to_cosmos.err.already_delivered'))
    if (player.isFake() || !player.isAlive() || String(player.gameMode.getGameModeForPlayer().getName()) !== 'survival')
        return reject(Text.translate('radio.crust_to_cosmos.err.survival_only'))
    let stack = player.getMainHandItem()
    // 旧命令省略行号时按主手匹配。聊天按钮必须严格对应所点的那一行。
    let slot = choice === undefined ? rows.findIndex(row => String(stack.id) === row[0]) : choice - 1
    if (slot < 0 || slot >= rows.length) return reject(Text.translate('radio.crust_to_cosmos.err.check_hand'))
    let row = rows[slot]
    if (String(stack.id) !== row[0]) {
        return reject(Text.translate('radio.crust_to_cosmos.err.wrong_item', ctcRadioItem(radio, slot), String(row[2])))
    }
    if (stack.getCount() < row[2] || !stack.equalsIgnoringCount(Item.of(row[0]))) {
        return reject(Text.translate('radio.crust_to_cosmos.err.invalid_stack', String(row[2]), ctcRadioItem(radio, slot)))
    }

    // FTB Economy 21.1.1 余额变动后才同步客户端。同步异常时核对余额，避免重复支付。
    let amount = ctcRadioPrice(radio, slot)
    let paid = false
    try {
        let api = Java.loadClass('dev.ftb.mods.ftbeconomy.api.FTBEconomyAPI').api()
        let account = api.getAccountManager().getOrCreatePlayerAccount(player)
        let before = account.getBalance()
        if (!account.hasSpaceFor(amount)) return reject(Text.translate('radio.crust_to_cosmos.err.account_full'))
        data.putInt(key, radio.issue)
        try {
            paid = account.depositFunds(amount)
        } catch (error) {
            console.error('[ctcfield] ' + key + ' #' + radio.issue + ' ' + error)
            paid = account.getBalance() > before
        }
        if (!paid) data.putInt(key, last)
    } catch (error) {
        console.error('[ctcfield] ' + key + ' #' + radio.issue + ' ' + error)
        return reject(Text.translate('radio.crust_to_cosmos.err.payment_error'))
    }
    if (!paid) return reject(Text.translate('radio.crust_to_cosmos.err.deposit_failed'))
    stack.shrink(row[2])
    player.tell(ctcRadioMessage(Text.translate('radio.crust_to_cosmos.delivered', ctcRadioItem(radio, slot), String(row[2]), String(amount))))
    return 1
}

ServerEvents.commandRegistry(event => {
    let commands = event.commands
    let integer = event.arguments.INTEGER
    let run = (ctx, action, choice) => {
        let issue = action === 'send' ? Number(integer.getResult(ctx, 'issue')) : 0
        return ctcRadioCommand(ctx.getSource().getPlayerOrException(), action, issue, choice)
    }
    event.register(commands.literal('ctcfield')
        .executes(ctx => run(ctx, 'show'))
        .then(commands.literal('mute').executes(ctx => run(ctx, 'mute')))
        .then(commands.literal('unmute').executes(ctx => run(ctx, 'unmute')))
        .then(commands.literal('send').then(commands.argument('issue', integer.create(event))
            .executes(ctx => run(ctx, 'send'))
            .then(commands.argument('choice', integer.create(event))
                .executes(ctx => run(ctx, 'send', Number(integer.getResult(ctx, 'choice'))))))))
})
