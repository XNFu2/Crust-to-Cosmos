"""Ender IO Evolution 3.1.6 机器与升级插件上限。预检 python -B tools/industry_build.py arc evolution"""
from copy import deepcopy
import re

from ground_check import FALSE, ROOT, require
from route_scan import ends

MOD = 'enderio_evolution:'
MACHINES = {
    tier + '_' + machine
    for tier in ('melodic', 'stellar')
    for machine in ('alloy_smelter', 'alloy_sag_mill', 'alloy_vat', 'capacitor_bank')
} | {'stellar_infinity_generator'}
UPGRADES = {
    tier + '_' + kind + '_upgrade'
    for tier in ('melodic', 'stellar')
    for kind in ('batch', 'stack')
}


def build(jar, existing):
    targets = {MOD + name for name in MACHINES | UPGRADES}
    client = (ROOT / 'kubejs/client_scripts/evolution.js').read_text('utf8')
    hidden = re.findall(r"'(enderio_evolution:[a-z0-9_]+)'", client)
    require(sorted(hidden) == sorted(targets), 'Evolution JEI list differs from disabled items')
    rows = {}
    for name in sorted(MACHINES | UPGRADES):
        key = MOD + ('machine/' if name in MACHINES else 'upgrade/') + name
        row = jar.get(key, {})
        require(row.get('type') == MOD + 'machine_upgrade' and ends(row)[1] == {MOD + name},
                'Review Evolution upgrade ' + key)
        rows[key] = deepcopy(row)
        rows[key]['neoforge:conditions'] = deepcopy(FALSE)

    # 版本更新后若出现其他来源或禁用范围外的下游，先核查再决定如何处理。
    for key, row in (jar | existing).items():
        if key in rows or row.get('neoforge:conditions') == FALSE:
            continue
        incoming, outgoing = ends(row)
        require(not (incoming | outgoing) & targets, 'Review Evolution item dependency ' + key)
    return rows
