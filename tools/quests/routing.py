"""Quest layout in screen coordinates. The JSON dependency graph is read only.

Every section has its own left-to-right route. A second route can run alongside
it, and the rest of the grid is for ingredients and branches. Section order is
independent of JSON/file ordering, quest IDs and chapter order.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import ceil, exp, hypot
from random import Random

DX, DY = 2.2, 2.1
GUTTER, BREAK = 4.2, 4.05
CENTER = 5.5
# Main routes first, shared components next to their first consumer. Within
# each row the reading direction stays the same. A final singleton is centered.
ORDER = {
    "works": "燧石与木工 下矿与砌炉 铁矿与工具 焦炉与炼钢 铜矿与供电 装配台与蓝图 贵金属与导线 金属冲压 再构与封装",
    "ritual": "采集与祭坛 首批精魂 两炉金属 扩产与补料 精魂工坊",
    "steel": "换模压齿轮 连续炼钢 水与蒸汽 发电与储能 油井与分馏 有机合成",
    "workshop": "三钛合金作坊 作坊与货运",
    "tools": "背包与升级 随身行装 工地工具 装配工具与图纸 防护与收纳 电钻与扩孔 发射_·_机修班 发射_·_检修 深空_·_多用工具",
    "roots": "再构与菜籽油 线圈与电池 红石机关与仪表 收割与控制 磨坊与油坊 结晶与自动打包",
    "stock": "终端与仓储 管道与分流 监测与控制 施工与照明",
    "avionics": "航天材料 合金与机器 绕线与传动 末影光学 导体与储能 首枚束流晶片 超导磁体与机壳 油塔与离心机",
    "network": "压印与晶体 第一台终端 第一条总线 电力、无线与反应仓 驱动器与存储 样板与合成请求",
    "launch": "发射场备料 四座机器的接口 地面设施 发动机与制导 供氧与推进剂 发射与返航 晶棒与切片 货运与密封舱",
    "return": "锇与原子锻造 灌注与电路 电解与灌注 扩建与加速 晶体装配与并行扩建 超导体与推进器 定量分选与母液回收 月壤与铂族金属 远航余料与钛铱合金 高阶太阳能板",
    "power": "第一座龙能储电站 晴昼发射与夜班用电 水晶与限流 远行储能与龙球链接 光伏和引雷 聚变供料与感应矩阵 混沌聚合与反应堆",
    "quantum": "奇点与量子合金 两块探头用板 基地与地外工厂的量子桥 MEGA_合成与大宗存储 量子计算机扩容 气体库存与裂变副产物 Oritech_远程加工 扩展工作台装配站 远端工位的补货与核对",
    "astro": "从卫星收电 锚定地球与轨道货运 轨道激光采矿 轨道取样与返航 冰壳与甲烷海",
    "cosmos": "采晶设备与光伏 虚空采矿与聚合 扩展合成 晶体与大型合成",
    "reef": "轨道测绘 核热矿船 龙矿礁带 三路数据 铱回收与批量精炼 遥测与回收",
    "deep": "三次远征 星海铸造转子 反物质与复制 双相嵌片 创造级生产",
    "energy_map": "地面_·_就地发电 发射_·_连续供电 深空_·_基地电源 地面_·_低压配线 发射_·_厂区输配 深空_·_大容量储能 地面_·_带电防护 发射_·_支路诊断 深空_·_停堆与检修",
}

# Keep parallel recipes beside each other at the two most important
# hand-offs. Edit a row here only when all names belong to that section.
GUIDED = {
    "工厂补给与物资收购": ("guide_shop g_1006 shop_block",),
    "燧石与木工": (
        ". g_0602 g_0607 g_0609 g_0610 g_0611",
        "g_0600 g_0603",
        ". g_0601 g_0604 g_0605 g_0606"),
    "铁矿与工具": (
        ". . . g_0620 . ground_hopper",
        "g_0101 g_0116 g_0103 g_0105 g_0121 g_1006 g_1004",
        ". . . g_1007 . g_0139"),
    "铜矿与供电": (
        ". . . . . g_1028 . ritual_gold",
        "g_0102 g_0135 g_0104 g_1026 ground_wire g_0109 g_0145 g_0146 g_0147",
        ". . . . ground_relay g_1016"),
    "金属冲压": (
        "g_0148 g_0149 . g_0140 g_1017",
        "g_0111 g_0138 g_0132 g_0133 g_0304 g_0134",
        ". g_0127"),
    "再构与封装": (
        "g_1011 g_1012 g_1013 g_1014 ground_crystal g_1029 ground_exit",
        ". . ritual_plate . . ritual_nugget"),
    "三次远征": (
        "d_processor d_drill . cargo_lensblock . . orbital_exit astro_exit",
        "cosmos_exit d_probe d_iron d_plate d_probe2 d_spectrum d_prism d_binary d_paired deep_exit",
        ". quantum_exit . . . . . beam_crystal finale_rotor"),
}


def _groups(page, nodes):
    preferred = [s.replace("_", " ") for s in ORDER.get(page["key"], "").split()]
    sections = page["sections"]
    seen = set(nodes)
    for label in dict.fromkeys(preferred + list(sections)):
        if label not in sections:
            continue
        items = []
        for name in sections[label]:
            for parent in nodes[name]["needs"]:
                if parent not in seen:
                    seen.add(parent)
                    items.append(parent)
            items.append(name)
        if items:
            yield label, items


def _route(items, nodes, wide, seed):
    """Place one process. Keep its most important chain straight."""
    here = set(items)
    parents = {n: [a for a in nodes[n]["needs"] if a in here] if n in nodes else [] for n in items}
    required = {n for n in items if n in nodes and not nodes[n]["optional"]}

    @lru_cache(None)
    def route(name):
        score, chain = max((route(a) for a in parents[name]), key=lambda v: v[0], default=(0, []))
        return score + (4 if name in required else 1), chain + [name]

    chain = max(map(route, items), key=lambda v: v[0])[1]
    # Give the longest chains enough horizontal space even on dense pages.
    count = len(items)
    if len(chain) == count or all(not p for p in parents.values()) and count <= 8:
        return {n: (i, 0) for i, n in enumerate(chain if len(chain) == count else items)}
    degree = Counter(n for v in parents.values() for n in v)
    height = max(2, ceil((count+2) / (12 if wide else 8)), 3 if max(degree.values(), default=0) >= 4 or
                 max(map(len,parents.values())) >= 3 else 2)
    width = max(len(chain), ceil((count+3) / height))
    # Use a central lane and leave empty cells for entries and side branches.
    row = (height-1)//2
    start = (width-len(chain))//2
    pos = {n:row*width + start+i for i,n in enumerate(chain)}
    slots = [i for i in range(width*height) if i not in pos.values()]
    free = [n for n in items if n not in pos] + list(range(len(slots) + len(pos) - count))
    pos.update(zip(free,slots))
    anchor = pos.copy()
    # Let short chains move together with their nearest suppliers. The
    # adjacency bonus rewards a straight line on any lane, not only row 0.
    main = set(zip(chain,chain[1:]))
    free = chain + free
    affected = defaultdict(set)
    for b in parents:
        for a in parents[b]:
            affected[a].add(b)
            affected[b].add(b)

    def merit(a,b):
        dx,dy = b%width - a%width, b//width - a//width
        if (dx,dy) == (1,0):
            return 180
        if dx == 0 and abs(dy) == 1:
            return 134 if dy > 0 else 112
        if abs(dx) == 1 and abs(dy) == 1:
            return 92 if dx > 0 else 27
        if dx in (1,2) and abs(dy) in (1,2) and dx + abs(dy) == 3:
            return 36
        return -22*(abs(dx)+abs(dy)) - (160 if dx < 0 else 0)
    cost = [[merit(a,b) for b in range(width*height)] for a in range(width*height)]

    def score(n):
        total = best = 0
        for a in parents[n]:
            value = cost[pos[a]][pos[n]]
            if (a,n) in main and value == 180:
                total += 295
            if degree[a] == 1 and not parents[a]:
                total += 250 if value > 0 else -150
            total += value
            best = max(best,value)
        return total + (135 if best > 38 else 38 if best else 0)

    # Deterministic local search. No swaps across sections. Source order
    # breaks ties.
    swaps = [(a, b, sorted(affected[a] | affected[b])) for i,a in enumerate(free)
             for b in free[i+1:] if isinstance(a, str)]
    rand = Random(seed+count).random
    current = high = 0
    best = pos.copy()
    scores = {b: score(b) for b in parents}
    for temperature in (192, 144, 104, 80, 55, 32, 21, 11, 3, 1):
        for _ in range(len(free)*32 if swaps else 0):
            a,b,touched = swaps[int(rand()*len(swaps))]
            pos[a],pos[b] = pos[b],pos[a]
            delta = abs(pos[b] - anchor[a]) - abs(pos[a] - anchor[a])
            if isinstance(b,str):
                delta += abs(pos[a] - anchor[b]) - abs(pos[b] - anchor[b])
            for name in touched:
                delta += score(name) - scores[name]
            if delta >= 0 or rand() < exp(delta/temperature):
                current += delta
                for name in touched:
                    scores[name] = score(name)
                if current > high:
                    high,best = current,pos.copy()
            else:
                pos[a],pos[b] = pos[b],pos[a]
    return {n:(best[n]%width, best[n]//width) for n in items}


def _plan(label, items, nodes, wide):
    """Compare alternate moves using the lines that would actually be visible."""
    here = set(items)
    manual = {name:(x,y) for y,row in enumerate(GUIDED.get(label,()))
              for x,name in enumerate(row.split()) if name!="."}
    if manual.keys() == here:
        return manual
    edges = [(a,b) for b in items if b in nodes for a in nodes[b]["needs"] if a in here]
    incident = {n for edge in edges for n in edge}
    incoming = {b for a,b in edges}
    local = dict.fromkeys(items,0)
    best = None
    for seed in (52, 123, 31, 0, 24):
        grid = _route(items,nodes,wide,seed)
        xy = {n:(x*DX,y*DY) for n,(x,y) in grid.items()}
        hidden = set(_hidden(xy,nodes,edges,[],local))
        visible = [e for e in edges if e not in hidden]
        missing = incoming - {b for a,b in visible}
        isolated = incident - {n for e in visible for n in e}
        diagonal = sum(grid[a][0]!=grid[b][0] and grid[a][1]!=grid[b][1] for a,b in visible)
        score = (sum(n not in nodes for n in isolated),len(isolated),
                 sum(not nodes[n]["optional"] for n in missing),len(missing),
                 len(hidden)*3+diagonal)
        if best is None or score < best:
            best, result = score, grid
        if not missing and not isolated:
            break
    return result


def _place(page, nodes):
    groups = list(_groups(page,nodes))
    dashboard = page["key"] == "energy_map"
    cols = 3 if dashboard else 1 if len(groups) <= 3 or page["key"] == "cosmos" else 2
    runs = [_plan(label,items,nodes,cols==1) for label,items in groups]
    widths = [max(max(x for x,y in run.values()) for run in runs[i::cols]) * DX for i in range(cols)]
    tab = 8.7
    indent = tab*6/7 + 1.75
    pos, labels, clusters = {},[],{}
    top = 0
    for i in range(0,len(runs),cols):
        strip = runs[i:i+cols]
        height = max(max(y for x,y in run.values()) for run in strip) * DY
        middle = top + height/2
        left = CENTER - (sum(widths[:len(strip)])+indent*len(strip)+GUTTER*(len(strip)-1))/2
        if page["key"] == "market":
            # Extend the first row to the right of the original reading buttons.
            left = CENTER - indent/2
        for j,run in enumerate(strip):
            label, items = groups[i+j]
            mandatory = any(n in nodes and not nodes[n]["optional"] for n in items)
            title = label if dashboard else f"{i+j+1:02d}  {label}"
            labels.append((title,round(left + tab*3/7,2),round(middle,2),tab,
                           j+1 if dashboard else page["stage"] if mandatory else 0))
            x0 = left + indent
            y0 = middle - max(y for x,y in run.values())*DY/2
            for n,(x,y) in run.items():
                pos[n] = round(x0+x*DX,2),round(y0+y*DY,2)
                clusters[n] = i+j
            left += widths[j]+indent+GUTTER
        top += height + BREAK
    page["labels"] = labels
    page["clusters"] = clusters
    return pos


def _hidden(pos, nodes, edges, labels, clusters):
    def side(p, q, r):
        return (q[0]-p[0])*(r[1]-p[1]) - (q[1]-p[1])*(r[0]-p[0])

    def blocked(p, q):
        dx, dy = q[0]-p[0], q[1]-p[1]
        d = dx*dx + dy*dy
        for r,s in visible:
            if r not in (p,q) and s not in (p,q):
                if side(p,q,r)*side(p,q,s) < 0 and side(r,s,p)*side(r,s,q) < 0:
                    return True
        for name,r in pos.items():
            if 0 < (r[0]-p[0])*dx+(r[1]-p[1])*dy < d:
                clearance = 1.10 if name.endswith("_exit") or name == "g_0600" else .92
                if side(p,q,r)**2 < d*clearance**2:
                    return True
        for _,u,v,w,_ in labels:
            if min(p[0],q[0]) <= u+w*3/7+.25 and max(p[0],q[0]) >= u-w*3/7-.25 and \
               min(p[1],q[1]) <= v+w/14+.25 and max(p[1],q[1]) >= v-w/14-.25:
                return True
        return False

    def extent(edge):
        (x,y),(u,v) = map(pos.get,edge)
        return hypot(x-u,y-v)
    visible,hidden = [],[]
    degree = Counter(n for a,b in edges if clusters[a]==clusters[b] for n in (a,b))
    pending = sorted(edges,key=lambda e:(clusters[e[0]] != clusters[e[1]], min(degree[e[0]],degree[e[1]]) != 1, extent(e), len(nodes[e[1]]["needs"])))
    for a,b in pending:
        p,q = pos[a],pos[b]
        if extent((a,b)) > 8.5 or p[0] > q[0] and p[1] == q[1] or blocked(p,q):
            hidden.append((a,b))
        else:
            visible.append((p,q))
    return hidden


def layout(page):
    if page["stage"] == 0:
        return {}, []
    nodes = {q["id"]:q for q in page["quests"]}
    edges = [(a,b) for b,q in nodes.items() for a in q["needs"]]
    pos = _place(page,nodes)
    links = {}
    for name,(x,y) in pos.items():
        if name in nodes:
            nodes[name].update(x=x,y=y)
        else:
            links[name] = x,y
    # At zoom 12 the 1600x900 reference client has 13.5 grid units left
    # of center with the hover sidebar expanded. Keep the first section's
    # label and suppliers in that area. FTBQ may restore a previous scroll.
    start = page["labels"][0][1] - page["labels"][0][3]*3/7
    target = start + 11.9
    page["focus"] = min(nodes,key=lambda n:(page["clusters"][n], pos[n][0]>start+13.2,
                                           abs(pos[n][0]-target) + abs(pos[n][1]-1)))
    return links, _hidden(pos,nodes,edges,page["labels"],page["clusters"])
