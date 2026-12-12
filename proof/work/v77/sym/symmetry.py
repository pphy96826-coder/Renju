"""Geometry and fixed-move checks for a centred Renju opening. Standard library only."""
from collections import Counter
import csv, hashlib, json
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOCKFILE = ROOT.parents[1] / 'v75' / 'pins.json'
PIN_SHA = '9aafb5be820acfbb62cf08782a9a2feb6c528bbdfc37e983c8893fa92a08f64e'
CENTRE = 112
BOARD = frozenset(range(225))
NAMES = ('恒等','顺时针90°','旋转180°','顺时针270°','左右镜像','上下镜像','A15–O1镜像','A1–O15镜像')

def pt(s):
    x, y = ord(s[0]) - 65, 15 - int(s[1:])
    if not (0 <= x < 15 and 0 <= y < 15): raise ValueError(s)
    return 15*y + x

def name(i):
    if i not in BOARD: raise ValueError(i)
    return chr(65 + i%15) + str(15 - i//15)

def images(i):
    x, y = i%15 - 7, i//15 - 7
    return tuple(112 + a + 15*b for a,b in
                 ((x,y),(-y,x),(-x,-y),(y,-x),(-x,y),(x,-y),(y,x),(-y,-x)))

D4 = tuple(zip(*(images(i) for i in range(225))))
REPS = tuple(112 - 15*r - d for r in range(1,8) for d in range(r+1))
ROOT_PINS = {pt('H9'):pt('I9'), pt('G9'):pt('G7')}
TRI = frozenset(REPS) - ROOT_PINS.keys()
OPTS = (pt('H7'),pt('I8'))

def representative(i):
    if i == CENTRE or i not in BOARD: raise ValueError('not an opening reply')
    d,r = sorted((abs(i%15 - 7),abs(i//15 - 7)))
    return 112 - 15*r - d

def readpins(path=LOCKFILE):
    raw = json.loads(Path(path).read_bytes())
    encoded = json.dumps(raw,sort_keys=True,separators=(',',':')).encode()
    if hashlib.sha256(encoded).hexdigest() != PIN_SHA: raise ValueError('different pin table')
    data = {}
    for k,b in raw.items():
        B,W = map(frozenset,bytes.fromhex(k).split(b'\xff'))
        if B&W or len(B)!=len(W) or b in B|W: raise ValueError('invalid pin')
        data[B,W] = b
    if len(data)!=18: raise ValueError('duplicate pin')
    return data

def future(locks,B,W):
    """Necessary set containment filter, no presumption that the pin is reachable."""
    return [len(U)*2+1 for U,V in locks if B<=U and W<=V]

def action(locks,B,W,b):
    if b in B|W or len(B)!=len(W): return False
    return locks.get((frozenset(B),frozenset(W)),b)==b

def root_options(locks,actual):
    rep = representative(actual)
    b = ROOT_PINS.get(rep,pt('I7'))
    valid = []
    for i,g in enumerate(D4):
        if g[rep]!=actual or not action(locks,{CENTRE},{actual},g[b]):continue
        risk = future(locks,{CENTRE,g[b]},{actual})
        valid.append((len(risk),i,g[b]))
    return sorted(valid)

def single_matrix(locks,white,b3,opts):
    """Geometric moves near H8. No fourth stone exists yet, so no foul test needed."""
    total,blocked,potential,uncovered = 0,[],set(),[]
    for w in sorted(BOARD-{CENTRE,white,b3}):
        ok=False
        B,W={CENTRE,b3},{white,w}
        for b in opts:
            if b in B|W: continue
            if not action(locks,B,W,b):
                blocked.append((name(w),name(b),name(locks[frozenset(B),frozenset(W)])))
                continue
            ok = True
            total += 1
            if future(locks,B|{b},W): potential.add((name(w),name(b)))
        if not ok: uncovered.append(name(w))
    return dict(allowed_pairs=total,excluded_by_lock=blocked,
                risky_pairs=sorted(potential),missing_white4=uncovered)

def audit():
    pins=readpins()
    rows=[]
    for q in sorted(BOARD-{CENTRE}):
        rep=representative(q)
        rest,i,b=root_options(pins,q)[0]
        rows.append([name(q),name(rep),NAMES[i],name(b),rest])
    facts=[]
    for q in REPS:
        b=ROOT_PINS.get(q,pt('I7'))
        facts.append(dict(white2=name(q),black3=name(b),orbit=len(set(images(q))),
            white_stabilizer=sum(g[q]==q for g in D4),
            prefix_stabilizer=sum(g[q]==q and g[b]==b for g in D4),
            compatible_future_locks=len(future(pins,{CENTRE,b},{q})),
            **single_matrix(pins,q,b,OPTS)))
    risky={}
    for q in sorted(BOARD-{CENTRE}):
        opts=root_options(pins,q)
        if not opts[0][0]:continue
        count,i,b=opts[0]
        risky[name(q)] = dict(count=count,black3=name(b),
             **single_matrix(pins,q,b,[D4[i][k]for k in OPTS]))
    # Only the I7 plan is counted here. G9 and H9 use their own pinned plans.
    first=set(TRI); both=first|{D4[6][v] for v in first}
    matrix=dict(rep_count=len(TRI),first_white_union=len(both),
        ordered_one=len(TRI)*221*220,sorted_pair_one=len(TRI)*comb(221,2),
        triple_one=comb(222,3)-comb(222-len(first),3),
        ordered_both=2*len(TRI)*221*220,sorted_pair_both=2*len(TRI)*comb(221,2),
        triple_both=comb(222,3)-comb(222-len(both),3))
    return rows,dict(projection='representative_to_actual',locks=PIN_SHA,
        orbit_counts=dict(Counter(f['orbit']for f in facts)),representatives=facts,
        physical_future_locks=risky,matrix=matrix)

if __name__=='__main__':
    rows,info=audit()
    with (ROOT/'white2.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f)
        w.writerow(['实际白二','白二代表','代表到实际变换','示例黑三','黑三后潜在锁数'])
        w.writerows(rows)
    (ROOT/'summary.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
    print(len(rows),info['orbit_counts'],info['matrix'])
    for i,r in info['physical_future_locks'].items():print(i,r['count'],r['missing_white4'],len(r['risky_pairs']))
