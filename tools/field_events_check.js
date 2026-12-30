// node tools/field_events_check.js [--jar] — local script logic, optional KubeJS mappings via javap.
let assert = require('node:assert/strict')
let vm = require('node:vm')
let fs = require('node:fs')
let path = require('node:path')
let root = path.resolve(__dirname, '../minecraft')
let file = path.join(root, 'kubejs/server_scripts/field_events.js')
let script = fs.readFileSync(file, 'utf8')
assert.doesNotMatch(script, /\b(?:getGameTime|getStringUUID)\s*\(/)
if (process.argv.includes('--jar')) {
    let dir = path.join(root, 'mods')
    let jars = fs.readdirSync(dir).filter(name => /^kubejs-neoforge-.*\.jar$/.test(name))
    assert.equal(jars.length, 1, 'Expected a single enabled KubeJS JAR')
    let { execFileSync } = require('node:child_process')
    for (let [mixin, name, alias] of [['LevelMixin', 'getGameTime', 'getTime'], ['EntityMixin', 'getStringUUID', 'getStringUuid']]) {
        let dump = execFileSync('javap', ['-v', '-p', '-classpath', path.join(dir, jars[0]),
            'dev.latvian.mods.kubejs.core.mixin.' + mixin], { encoding: 'utf8', windowsHide: true })
        let method = dump.split(' ' + name + '();')[1]?.split(/\r?\n\r?\n/)[0]
        assert.ok(method?.includes('RemapForJS(') && method.includes('value="' + alias + '"'), mixin + ' remap ' + name)
    }
    let dump = execFileSync('javap', ['-p', '-c', '-classpath', path.join(dir, jars[0]),
        'dev.latvian.mods.kubejs.plugin.builtin.wrapper.TextWrapper', 'dev.latvian.mods.kubejs.core.ComponentKJS',
        'dev.latvian.mods.kubejs.core.EntityKJS'], { encoding: 'utf8', windowsHide: true })
    for (let method of [' literal(java.lang.String)', ' empty()', ' translate(java.lang.String)',
        ' translate(java.lang.String, java.lang.Object',
        'kjs$hover(net.minecraft.network.chat.Component)',
        'kjs$clickRunCommand(java.lang.String)', 'kjs$tell(net.minecraft.network.chat.Component)',
        'kjs$underlined()', 'kjs$green()', 'kjs$aqua()', 'kjs$gold()', 'kjs$gray()', 'kjs$yellow()',
        'ClickEvent$Action.RUN_COMMAND', 'HoverEvent$Action.SHOW_TEXT']) assert.ok(dump.includes(method), method)
    console.log('KubeJS method mappings and chat components OK:', jars[0])
}
let zhLang = JSON.parse(fs.readFileSync(path.join(root, 'kubejs/assets/crust_to_cosmos/lang/zh_cn.json'), 'utf8'))
let enLang = JSON.parse(fs.readFileSync(path.join(root, 'kubejs/assets/crust_to_cosmos/lang/en_us.json'), 'utf8'))
let radioKeys = Object.keys(zhLang).filter(k => k.startsWith('radio.crust_to_cosmos.'))
let enRadioKeys = Object.keys(enLang).filter(k => k.startsWith('radio.crust_to_cosmos.'))
assert.deepEqual(radioKeys.sort(), enRadioKeys.sort(), 'radio lang key mismatch')
for (let k of radioKeys) {
    assert.ok(typeof zhLang[k] === 'string' && zhLang[k].length > 0, k)
    assert.ok(typeof enLang[k] === 'string' && enLang[k].length > 0, k)
    assert.doesNotMatch(enLang[k], /[\u4e00-\u9fff，。！？「」【】（）～]/, 'CJK in en_us key ' + k)
}
function formatLang(table, key, args) {
    assert.ok(Object.hasOwn(table, key), 'Missing lang key: ' + key)
    let autoIdx = 0
    return table[key].replace(/%(?:(\d+)\$)?s/g, (_, pos) => {
        let idx = pos ? Number(pos) - 1 : autoIdx++
        assert.ok(idx >= 0 && idx < args.length, 'Missing format arg ' + idx + ' for ' + key)
        let arg = args[idx]
        if (typeof arg === 'string') return arg
        assert.ok(arg && typeof arg === 'object' && 'text' in arg, 'Invalid format arg for ' + key)
        return table === zhLang ? arg.text : arg.enText
    })
}
function makeComponent(text, enText) {
    let c = {
        text, enText, children: [],
        append(part) { assert.ok(part.children); this.children.push(part); return this },
        underlined() { this.underline = true; return this },
        clickRunCommand(command) { this.command = command; return this },
        hover(hint) { this.hint = hint.text; this.enHint = hint.enText; return this }
    }
    for (let style of ['green', 'aqua', 'gold', 'gray', 'yellow']) c[style] = () => { c.color = style; return c }
    return c
}
// Preserve each component so tests can follow only the command the player actually clicked.
function literal(text) {
    assert.equal(typeof text, 'string')
    return makeComponent(text, text)
}
function translate(key, ...args) {
    assert.equal(typeof key, 'string')
    for (let arg of args) {
        assert.ok(typeof arg === 'string' || (arg && typeof arg === 'object' && 'text' in arg),
            'Text.translate arg must be string or component (avoid Rhino Double formatting) for ' + key)
    }
    return makeComponent(formatLang(zhLang, key, args), formatLang(enLang, key, args))
}
function parts(c) { return [c, ...c.children.flatMap(parts)] }
function button(message, label) {
    let matches = message.filter(p => p.text === '[' + label + ']')
    assert.equal(matches.length, 1, label)
    let b = matches[0]
    assert.ok(b.underline && b.hint && b.command, label)
    return b
}
let hooks = {}
let now = 0
let records = {}
let server = {
    getOverworld: () => ({ getTime: () => now }),
    players: [],
    persistentData: {
        getInt: k => records[k] || 0, putInt: (k, v) => { records[k] = v },
        getBoolean: k => !!records[k], putBoolean: (k, v) => { records[k] = v }
    }
}
function load(random = Math.random) {
    let scope = {
        Math: Object.assign(Object.create(Math), { random }),
        PlayerEvents: { loggedIn: callback => { hooks.login = callback } },
        ServerEvents: {
            commandRegistry: callback => { hooks.registry = callback },
            tick: callback => { hooks.tick = callback }
        },
        Java: { loadClass: () => ({ api: () => ({ getAccountManager: () => ({
            getOrCreatePlayerAccount: player => player.account
        }) }) }) },
        Text: { literal, translate, empty: () => literal('') },
        Item: { of: id => id },
        console: { error: () => { hooks.errors++ } }
    }
    hooks.errors = 0
    vm.runInNewContext(script + '\nthis.themes = ctcRadio', scope, { filename: file })
    function branch(name) {
        return {
            name,
            then(child) { this[child.name] = child; return this },
            executes(fn) { this.run = fn; return this }
        }
    }
    hooks.registry({
        arguments: { INTEGER: { create: () => ({}), getResult: (ctx, name) => { assert.ok(name in ctx); return ctx[name] } } },
        commands: { argument: branch, literal: branch },
        register: root => { hooks[root.name] = root }
    })
    return scope.themes
}
function user(key) {
    let player = {
        getServer: () => server, getStringUuid: () => key, messages: [],
        lines: [],
        tell(msg) {
            let line = parts(msg)
            let visible = line.map(p => p.text).join('')
            let visibleEn = line.map(p => p.enText).join('')
            assert.doesNotMatch(visible, /\/ctcfield|§|[\w]+:[\w]+/)
            assert.doesNotMatch(visibleEn, /\/ctcfield|§|[\w]+:[\w]+|[\u4e00-\u9fff，。！？「」【】（）～]/)
            for (let part of line) {
                if (part.enHint) assert.doesNotMatch(part.enHint, /[\u4e00-\u9fff，。！？「」【】（）～]/)
            }
            for (let part of line.filter(p => p.command)) {
                assert.match(part.text, /^\[(提交|查看委托|静音|恢复提醒)\]$/)
                assert.match(part.enText, /^\[(Submit|View Contracts|Mute|Unmute)\]$/)
                assert.equal(part.children.length, 0, 'a command must not leak to child components')
                assert.match(part.command, /^\/ctcfield(?: (?:mute|unmute|send [1-9]\d* [1-3]))?$/)
            }
            this.lines.push(line)
            this.messages.push(visible)
        },
        mode: 'survival', isFake: () => !!player.fake, isAlive: () => !player.dead,
        gameMode: { getGameModeForPlayer: () => ({ getName: () => player.mode }) },
        getMainHandItem: () => player.hand,
        hold(row) {
            this.hand = {
                id: row[0], count: row[2] + 1, getCount() { return this.count },
                shrink(n) { this.count -= n }, equalsIgnoringCount(id) { return !this.named && id === this.id }
            }
        },
        account: {
            balance: 0,
            getBalance() {
                if (this.state === 'unknown' && this.balance) throw Error('balance unavailable')
                return this.balance
            },
            hasSpaceFor(n) { this.requested = n; return this.state !== 'full' },
            depositFunds(n) {
                if (this.state === 'fail') return false
                if (this.state === 'offline') throw Error('offline')
                this.balance += n
                if (this.state === 'sync' || this.state === 'unknown') throw Error('sync')
                return true
            }
        },
        use(command, issue, choice) {
            return command.run({ getSource: () => ({ getPlayerOrException: () => player }), issue, choice })
        },
        click(b) {
            let [name, action, issue, choice] = b.command.slice(1).split(' ')
            let node = hooks[name]
            if (action) node = node[action]
            if (issue) node = node.issue
            if (choice) node = node.choice
            return this.use(node, Number(issue), Number(choice))
        },
        send(issue) { return this.use(hooks.ctcfield.send.issue, issue) }
    }
    return player
}
let themes = load()
let base = [32, 80, 160]
let prices = [48, 120, 240]
let premium = new Map([
    ['crust_to_cosmos:inertial_unit', [240, 360]],
    ['crust_to_cosmos:cryogenic_manifold', [300, 450]],
    ['crust_to_cosmos:field_coil', [360, 540]]
])
let guide = fs.readFileSync(path.join(__dirname, '../docs/FIELD_EVENTS.md'), 'utf8')
assert.ok(guide.includes('| 电台来信 | ' + base.map((n, i) => n + ' 币，加急 ' + prices[i] + ' 币').join(' | ') + ' |'))
assert.equal(themes.length, 18)
assert.ok(themes.length <= 30, 'The rotation uses one signed int bit mask')
assert.equal(new Set(themes.map(theme => theme[0])).size, themes.length)
assert.equal(new Set(themes.flatMap(theme => theme[2].map(row => row[0]))).size, 3 * themes.length)
for (let [i, theme] of themes.entries()) {
    assert.equal(theme[2].length, 3)
    assert.match(theme[2][0][0], /^minecraft:/)
    let labels = theme[2].map(row => {
        let special = premium.get(row[0])
        assert.equal(row[3], special?.[0])
        return row[1] + ' ×' + row[2] + (special ? '（' + special[0] + ' 币，加急 ' + special[1] + ' 币）' : '')
    })
    assert.ok(guide.includes('| ' + theme[0] + ' | ' + labels.join(' | ') + ' |'), theme[0] + ' guide mismatch')
    for (let rush = 0; rush < 3; rush++) {
        records = { ctc_radio_issue: 1, ctc_radio_theme: i + 1, ctc_radio_rush: rush + 1 }
        for (let [j, row] of theme[2].entries()) {
            assert.ok(Number.isInteger(row[2]) && row[2] > 0 && row[2] < 64)
            let pair = premium.get(row[0]) || [base[j], prices[j]]
            let amount = pair[rush === j ? 1 : 0]
            let p = user('worker' + j)
            hooks.login({ player: p })
            if (rush === j) assert.ok(p.messages[0].includes('付 ' + amount + ' 币'))
            assert.equal(p.click(button(p.lines[0], '查看委托')), 1)
            let shown = p.messages[3 + j]
            let line = p.lines[3 + j]
            let submit = button(line, '提交')
            assert.equal(submit.command, '/ctcfield send 1 ' + (j + 1))
            assert.equal(shown.includes('[加急]'), j === rush)
            assert.ok(shown.includes(amount + ' 币') && shown.includes(row[1] + ' × ' + row[2]))
            assert.ok(line.some(part => !part.command && part.hint === row[0]))
            assert.ok(submit.hint.includes('\n' + row[0]) && submit.hint.includes(amount + ' 币'))
            p.hold(theme[2][(j + 1) % 3])
            let before = p.hand.count
            assert.equal(p.click(submit), 0, 'clicking the wrong row must not submit the held alternative')
            assert.equal(p.hand.count, before)
            assert.equal(p.account.balance, 0)
            p.hold(row)
            assert.equal(p.click(submit), 1)
            assert.ok(p.messages.at(-1).includes('到账 ' + amount + ' 币'))
            assert.equal(p.hand.count, 1)
            assert.equal(p.account.requested, amount)
            p.hold(theme[2][(j + 1) % 3])
            assert.equal(p.click(button(p.lines[3 + (j + 1) % 3], '提交')), 0)
            assert.equal(p.send(1), 0)
            assert.equal(p.account.balance, amount)
            assert.equal(p.click(button(p.lines.at(-1), '查看委托')), 1)
            assert.ok(p.messages.at(-1).includes('本期已交货'))
            assert.equal(p.lines.slice(-6).flat().filter(c => c.text === '[提交]').length, 0)
        }
    }
    premium.delete(theme[2][2][0])
}
assert.equal(premium.size, 0)
// Even at both RNG extremes, all themes appear once per rotation, never twice in succession.
for (let roll of [0, 0.5, 0.999999]) {
    records = {}
    load(() => roll)
    let listener = user('listener')
    for (let cycle = 0; cycle < 3; cycle++) {
        let seen = new Set()
        for (let n = 0; n < themes.length; n++) {
            now = (cycle * themes.length + n) * 72000
            let previous = records.ctc_radio_theme
            listener.use(hooks.ctcfield)
            assert.notEqual(previous, records.ctc_radio_theme)
            assert.equal(records.ctc_radio_rush, 1 + Math.floor(3 * roll))
            seen.add(records.ctc_radio_theme)
        }
        assert.equal(seen.size, themes.length)
    }
}
// Upgrade an in-progress world from the six-theme format. No reset or reroll on reload.
now = 71999
records = { ctc_radio_issue: 1, ctc_radio_theme: 2, ctc_radio_paid: 1, ctc_radio_quiet_mute: true, ctc_radio_read_seen: 1 }
let paid = user('paid')
hooks.login({ player: user('quiet') })
assert.equal(records.ctc_radio_rush, undefined)
for (let listener of [paid, user('read')]) {
    hooks.login({ player: listener })
    assert.equal(listener.messages.length, 0)
}
paid.hold(themes[1][2][0])
assert.equal(paid.send(1), 0)
assert.equal(records.ctc_radio_theme, 2)
assert.equal(records.ctc_radio_rush, 3)
load(() => 0)
paid.use(hooks.ctcfield)
assert.match(paid.messages[1], /盐湖涨水.*1 分钟/)
assert.equal(records.ctc_radio_rush, 3)
let p = user('one')
let q = user('two')
server.players = [p, q]
hooks.login({ player: q })
q.click(button(q.lines[0], '静音'))
assert.ok(records.ctc_radio_two_mute)
hooks.login({ player: p })
hooks.login({ player: p })
hooks.tick({ server })
assert.equal(p.messages.length, 1)
let last = records.ctc_radio_theme
now = 72000
hooks.tick({ server })
hooks.tick({ server })
assert.equal(q.messages.length, 2)
assert.equal(p.messages.length, 2)
assert.notEqual(records.ctc_radio_theme, last)
assert.match(p.messages.at(-1), /加急.*48 币/)
assert.equal(records.ctc_radio_used, 3)
assert.equal(q.click(button(q.lines.at(-1), '恢复提醒')), 1)
assert.equal(records.ctc_radio_two_mute, false)
q.click(button(q.lines.at(-1), '查看委托'))
let issued = button(q.lines.at(-4), '提交')
assert.equal(issued.command, '/ctcfield send 2 1')
let row = themes[records.ctc_radio_theme - 1][2][0]
p.hold(['minecraft:air', '', 0])
assert.equal(p.send(2), 0)
p.hold(row)
assert.equal(p.send(1), 0)
for (let choice of [-1, 0, 4, 2147483647]) assert.equal(p.use(hooks.ctcfield.send.issue.choice, 2, choice), 0)
assert.equal(p.hand.count, row[2] + 1)
assert.equal(p.account.balance, 0)
p.hand.named = true
assert.equal(p.send(2), 0)
p.hand.named = false
p.hand.count = row[2] - 1
assert.equal(p.send(2), 0)
p.hold(row)
for (let flag of ['dead', 'fake']) {
    p[flag] = true
    assert.equal(p.send(2), 0)
    p[flag] = false
}
for (let mode of ['creative', 'spectator', 'adventure']) {
    p.mode = mode
    assert.equal(p.send(2), 0)
}
p.mode = 'survival'
for (let state of ['full', 'fail', 'offline']) {
    p.account.state = state
    assert.equal(p.send(2), 0)
    assert.equal(p.hand.count, row[2] + 1)
    assert.equal(p.account.balance, 0)
}
p.account.state = 'sync'
assert.equal(p.send(2), 1)
assert.equal(p.account.balance, 48)
assert.equal(p.hand.count, 1)
assert.equal(hooks.errors, 2)
let unknown = user('unknown')
unknown.hold(row)
unknown.account.state = 'unknown'
assert.equal(unknown.send(2), 0)
assert.equal(unknown.hand.count, row[2] + 1)
assert.equal(unknown.send(2), 0)
assert.equal(unknown.account.balance, 48)
records = JSON.parse(JSON.stringify(records))
load(() => 0.999999)
let rejoined = user('one')
rejoined.hold(row)
assert.equal(rejoined.send(2), 0)
q.hold(row)
assert.equal(q.send(2), 1)
assert.equal(q.account.balance, 48)
now += 72000
hooks.tick({ server })
rejoined.hold(themes[records.ctc_radio_theme - 1][2][0])
let nextCount = rejoined.hand.count
assert.equal(rejoined.click(issued), 0)
assert.equal(rejoined.hand.count, nextCount)
assert.equal(rejoined.account.balance, 0)
assert.match(rejoined.messages.at(-1), /过期/)
assert.equal(rejoined.send(3), 1)
console.log('Field events OK: 18 themes, 54 trades × 3 rush positions, clickable rows, hover IDs, stale/repeated/wrong clicks, rotation, legacy records, alerts, UUID limits, rejected deliveries, account failures')
