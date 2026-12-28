"""Read-only chapter geometry and navigation audit. No game, writes or Pillow.

python -B tools/quests/layout_check.py [--pages welcome works] [--details]
Check the generator input. Run campaign.py without --write to check disk drift.
"""
import argparse
from collections import Counter
from itertools import combinations
from math import hypot

if __package__:
    from . import atlas, campaign
else:
    import atlas, campaign


def intersects(a,b,rect):
    """Clip the segment to an expanded widget rectangle in quest grid units."""
    low,high = 0,1
    for p,q,m,r in zip(a,b,rect[:2],rect[2:]):
        r += .14
        if p == q:
            if abs(p-m)>r:
                return False
            continue
        t = sorted(((m-r-p)/(q-p),(m+r-p)/(q-p)))
        low,high = max(low,t[0]),min(high,t[1])
        if low>high:
            return False
    return True


def crosses(a,b,c,d):
    def side(p,q,r):
        return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    return side(a,b,c)*side(a,b,d)<0 and side(c,d,a)*side(c,d,b)<0


def inspect(key,book):
    page = book[key]
    nodes = {q["id"]:q for q in page["quests"]}
    dep = {(a,b) for b in nodes for a in nodes[b]["needs"]}
    links,hidden = atlas.layout(page)
    images = list(atlas.decorations(key,page,book))
    pos = {n:(q["x"],q["y"]) for n,q in nodes.items()} | links
    visible = sorted(dep-set(hidden))
    stats = Counter(quests=len(nodes), links=len(links), visible=len(visible), hover=len(hidden))
    errors = []
    if set(links) != {a for a,b in dep}-nodes.keys():
        errors.append("external dependency/link mismatch")
    if not set(hidden)<=dep or len(hidden)!=len(set(hidden)):
        errors.append("bad hover edge")
    if page["stage"] and page.get("focus") not in nodes:
        errors.append("invalid autofocus")
    buttons = [target for *_,target in images if target]
    if any(target not in book or target==key or book[target]["title"]!=text
           for *_,text,target in images if target) or len(set(buttons))!=len(buttons):
        errors.append("invalid navigation")
    if page["stage"]:
        if "welcome" not in buttons or atlas.NEXT[key] not in buttons:
            errors.append("missing home or next button")
    elif set(buttons)!=book.keys()-{key}:
        errors.append("incomplete index")
    rects = {}
    for name,(x,y) in pos.items():
        r = (1.35 if name.endswith("_exit") or name=="g_0600" else 1)*3/7
        rects[name] = x,y,r,r
    for i,(name,x,y,w,h,label,_) in enumerate(images):
        rects[f"img{i}:{label or name}"] = x,y,w*3/7,h*3/7
    for a,b in combinations(rects,2):
        x,y,w,h = rects[a]
        u,v,s,t = rects[b]
        if abs(x-u)<w+s+.17 and abs(y-v)<h+t+.17:
            errors.append(f"overlap or <.17 gap {a}/{b}")
    for a,b in combinations(pos,2):
        if hypot(pos[b][0]-pos[a][0],pos[b][1]-pos[a][1])<2.0:
            errors.append(f"centers <2 apart {a}/{b}")
    for a,b in visible:
        x,y = pos[a]
        u,v = pos[b]
        if y==v and u<x:
            errors.append(f"right-to-left line {a}->{b}")
        if y==v:
            stats["horizontal"]+=1
        elif x==u:
            stats["vertical"]+=1
        else:
            stats["diagonal"]+=1
        for name,rect in rects.items():
            if name not in (a,b) and intersects(pos[a],pos[b],rect):
                errors.append(f"{a}->{b} touches {name}")
    for (a,b),(c,d) in combinations(visible,2):
        if crosses(pos[a],pos[b],pos[c],pos[d]):
            errors.append(f"crossing {a}->{b}/{c}->{d}")
    used = {n for edge in visible for n in edge}
    for n in links.keys()-used:
        errors.append(f"link visible only on hover {n}")
    stats["hover_only"] = len({b for a,b in dep}-{b for a,b in visible})
    # campaign.render also puts the linked quests' own dependencies on hover.
    external = {q["id"]:q for p in book.values() for q in p["quests"] if q["id"] in links}
    stats["extra_hover"] = sum(d in pos for q in external.values() for d in q["needs"])
    return stats,errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages",nargs="+",choices=[k for _,k,*_ in atlas.PAGES])
    parser.add_argument("--details",action="store_true")
    args = parser.parse_args()
    book = {k:p for k,_,p in campaign.read_pages()}
    total = Counter()
    problems = 0
    keys = args.pages or list(book)
    for k in keys:
        stats,errors = inspect(k,book)
        total.update(stats)
        if args.details:
            print(k,dict(stats))
        for message in errors:
            problems += 1
            print(k,message)
    print(f"pages={len(keys)}",*(f"{k}={n}" for k,n in total.items()),f"issues={problems}")
    return int(bool(problems))


if __name__ == "__main__":
    raise SystemExit(main())
