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
    console.log('KubeJS method mappings OK:', jars[0])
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
        arguments: { INTEGER: { create: () => ({}), getResult: ctx => ctx.issue } },
        commands: { argument: branch, literal: branch },
        register: root => { hooks[root.name] = root }
    })
    return scope.themes
}
function user(key) {
    let player = {
        getServer: () => server, getStringUuid: () => key, messages: [],
        tell(msg) { this.messages.push(msg) },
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
        use(command, issue) {
            return command.run({ getSource: () => ({ getPlayerOrException: () => player }), issue })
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
            p.use(hooks.ctcfield)
            let shown = p.messages[3 + j]
            assert.equal(shown.includes('[加急]'), j === rush)
            assert.ok(shown.includes('§e' + amount + ' 币') && shown.includes(row[0]))
            p.hold(row)
            assert.equal(p.send(1), 1)
            assert.ok(p.messages.at(-1).includes('到账 ' + amount + ' 币'))
            assert.equal(p.hand.count, 1)
            assert.equal(p.account.requested, amount)
            p.hold(theme[2][(j + 1) % 3])
            assert.equal(p.send(1), 0)
            assert.equal(p.account.balance, amount)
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
q.use(hooks.ctcfield.mute)
hooks.login({ player: p })
hooks.login({ player: p })
hooks.tick({ server })
assert.equal(p.messages.length, 1)
let last = records.ctc_radio_theme
now = 72000
hooks.tick({ server })
hooks.tick({ server })
assert.equal(q.messages.length, 1)
assert.equal(p.messages.length, 2)
assert.notEqual(records.ctc_radio_theme, last)
assert.match(p.messages.at(-1), /加急.*48 币/)
assert.equal(records.ctc_radio_used, 3)
q.use(hooks.ctcfield.unmute)
q.use(hooks.ctcfield)
assert.match(q.messages.at(-1), /send 2/)
let row = themes[records.ctc_radio_theme - 1][2][0]
p.hold(['minecraft:air', '', 0])
assert.equal(p.send(2), 0)
p.hold(row)
assert.equal(p.send(1), 0)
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
assert.equal(rejoined.send(3), 1)
console.log('Field events OK: 18 themes, 54 trades × 3 rush positions, rotation, legacy records, alerts, UUID limits, rejected deliveries, account failures')
