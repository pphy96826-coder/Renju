"""D4 lift of previously verified representative strategies, including fixed physical moves.

Run after both source and target certificates have passed their own verifiers.
python3 -B validate_orbits78.py -d results/improved78 --csv /path/to/physical.csv

The verification receipts are inputs, not substitutes for replay. Each actual
White-2 gets ONE transform selected before White-4. Equal-colour transpositions
inside an original volume are resolved by actual board sets. No merging across
volumes, and no rotation of the absolute Black-move locks, is permitted.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import argparse
import csv
import hashlib
import json

from snapshot78 import DATA, readfile, require, snapshot
from sym.symmetry import BOARD, CENTRE, D4, NAMES, REPS, future, name, pt, readpins, representative
from verify77 import ROOTS, blocks, key, near, guard, must
from reference import FIVE_AT, OPEN_AT, SIX_AT, completions, bits, judge, OK, FIVE

PINS = readpins()
FROZEN = {p[1]: p[2] for p in ROOTS}
FROZEN[pt('E11')] = pt('I7')


def geometry():
    # Equality of these neighbourhoods gives equivariance of area membership,
    # exact 5, white 5+, long lines, the distinct fours and candidate threes.
    # Recursive real-three trials add a black stone, hence induct on empties.
    require(len(set(D4)) == 8, 'D4')
    for g in D4:
        require(g[CENTRE] == CENTRE and set(g) == BOARD, 'not a bijection')
        def image(mask):
            return sum(1 << g[i] for i in bits(mask))
        for i in BOARD:
            require(all(near(i, j) == near(g[i], g[j]) for j in BOARD), 'generation area')
            for table in (FIVE_AT, OPEN_AT):
                require(Counter(tuple(map(image, row)) for row in table[i]) ==
                        Counter(table[g[i]]), 'rule window')
            require(Counter(map(image, SIX_AT[i])) == Counter(SIX_AT[g[i]]), 'overline')
    groups = Counter(map(representative, BOARD-{CENTRE}))
    require(set(groups) == set(REPS) and len(groups) == 35 and
            Counter(groups.values()) == {4:14, 8:21}, 'orbit partition')
    for w in REPS:
        require({g[w] for g in D4} == {a for a in BOARD-{CENTRE} if representative(a) == w},
                'representative mismatch')


def choose(w, b, actual):
    # Preserve identity for each representative. Otherwise avoid reachable
    # frozen boards if possible. Transform depends only on White-2.
    options = []
    for i,g in enumerate(D4):
        if g[w] != actual or not guard(bytes([CENTRE, actual]), g[b]):
            continue
        risk = len(future(PINS, {CENTRE,g[b]}, {actual}))
        options.append((i != 0, risk, i))
    require(options, ('no compatible transform', name(actual)))
    _,risk,i = min(options)
    return i, risk


def projected_locks(g):
    inv = {a:i for i,a in enumerate(g)}
    return {(frozenset(map(inv.get,B)),frozenset(map(inv.get,W))):inv[b] for (B,W),b in PINS.items()}


def walk_volume(volume, receipt, tasks, stats):
    """Explore only physical prefixes contained in some fixed lock.

    After a prefix leaves this union of subsets, no continuation can return to
    a lock because neither colour can lose stones. Implicit immediate wins
    use a legal physical endpoint if the next board is itself locked.
    """
    rotations = {i:projected_locks(D4[i]) for i,q in tasks}
    allowed = set().union(*(pins.keys() for pins in rotations.values()))
    # Stream once, even when the same proof is used by multiple orientations.
    covered = {}
    digest = hashlib.sha256()
    meta = {}
    needed_black = set().union(*(B for B,W in allowed))
    needed_white = set().union(*(W for B,W in allowed))
    for batch in blocks(volume, meta, digest, 256):
        for h,t,_ in batch:
            a = bytes.fromhex(h)
            p = a if t else a[:-1]
            if not needed_white.issuperset(p[1::2]) or not needed_black.issuperset(p[::2]):
                continue
            k = key(p)
            require(k not in covered, 'duplicate colour key')
            covered[k] = t if t else a[-1]
    require(receipt['sha256'] == digest.hexdigest(), 'volume changed')
    require(set(meta['claims']) == set(receipt['depths']), 'coverage receipt')
    @lru_cache(None)
    def visit(i, q):
        g = D4[i]
        dst = bytes(g[x] for x in q)
        v = covered[key(q)]
        require(guard(dst, v, g), ('physical lock violation', ' '.join(map(name,dst))))
        stats['checked_positions'] += 1
        if not isinstance(v,int):
            stats['checked_tactics'] += 1
            return
        a = q + bytes([v])
        B, W = set(a[::2]), set(a[1::2])
        locks = rotations[i]
        viable = [(U,V) for (U,V) in locks if B <= U and W <= V]
        if not viable:
            return
        if len(q) == 4:
            stats['live_after_black5'] += 1
        b = sum(1 << x for x in B)
        w = sum(1 << x for x in W)
        verdict = judge(b ^ (1<<v),w,v)[0]
        if verdict == FIVE:
            return
        require(verdict == OK and len(a) <= 33, 'invalid upper decision')
        ends = completions(b,w)
        for y in set().union(*(V for U,V in viable))-W:
            child = a + bytes([y])
            avail = ends & ~(1 << y)
            # A source lock may have forced explicit play despite an available
            # exact-five. Follow the certified branch in that case.
            original = must(child)
            if original >= 0:
                avail &= 1 << original
            if avail:
                forced = locks.get((frozenset(B),frozenset(W | {y})))
                if forced is not None:
                    require(ends >> forced & 1 and forced != y and judge(b,w | (1<<y),forced)[0] == FIVE,
                            'implicit win contradicts physical lock')
            else:
                visit(i, child)
    for i,q in tasks:
        require(q.hex() in receipt['depths'], 'unclaimed source')
        visit(i,q)
    visit.cache_clear()


def audit(directory):
    geometry()
    tag, pairs, missing = snapshot()
    require(not missing, 'eight source representatives required')
    roots = dict(FROZEN)
    proved = Counter({w:222 for w in roots})
    sources = {}
    for a,b in pairs:
        for h in readfile(DATA/(b+'.json'))['depths']:
            sources[bytes.fromhex(h)] = a,b
    summary = readfile(directory/'summary.json')
    require(summary['reviewed'] == 27 and summary['source'] == tag and
            set(summary['roots']) == {name(w) for w in set(REPS)-FROZEN.keys()}, 'target summary')
    for w in sorted(set(REPS)-FROZEN.keys()):
        matches = list(directory.glob('H8-'+name(w)+'-*.verified.json'))
        require(len(matches) == 1, ('one verified root required', name(w)))
        stem = matches[0].name.split('.')[0]
        b = pt(stem.split('-')[-1])
        p = bytes([CENTRE,w,b])
        report = readfile(matches[0])
        require(report['format']=='white2-transfer-v78' and set(report['roots'])=={name(w)} and
                report['roots'][name(w)]['prefix']==p.hex() and len(set(p)) == 3 and
                near(CENTRE,b) and not report['unused'] and
                report['sha256'] == hashlib.sha256((directory/(stem+'.proof.json.gz')).read_bytes()).hexdigest(),
                'target proof receipt')
        for h,d in report['depths'].items():
            q = bytes.fromhex(h)
            require(q.hex() == h and len(q)==4 and q[:3]==p and q[-1] in BOARD-set(p) and
                    type(d) is int and 5<=d<=35 and d%2, 'target claim')
        roots[w] = b
        proved[w] = len(report['depths'])
        require(proved[w] == report['claims'] == summary['roots'][name(w)]['verified'], 'target count')
    require(summary['verified']==sum(proved.values())-8*222 and summary['target']==27*222 and
            summary['untested']==0 and summary['closed_roots']==sum(v==222 for v in proved.values())-8,
            'target coverage does not match receipts')
    rows = []
    tasks = defaultdict(list)
    stats = Counter()
    for actual in sorted(BOARD-{CENTRE}):
        rep = representative(actual)
        b = roots[rep]
        i,risk = choose(rep,b,actual)
        g = D4[i]
        label = '沿用原证书' if i == 0 else '黑三后不可能命中固定局面'
        if i != 0 and risk:
            # Only the G10 volume needs this extra check for the current policy.
            require(rep in FROZEN and rep != pt('E11'), 'new root requires additional lock validation')
            label = '逐层核对可达固定局面'
            stats['physical_lock_checks'] += 1
            p = bytes([CENTRE,rep,b])
            for w in BOARD-set(p):
                if future(PINS, {CENTRE,g[b]}, {actual,g[w]}):
                    q = p + bytes([w])
                    tasks[sources[q]].append((i,q))
                    stats['live_after_white4'] += 1
        rows.append((name(actual),name(rep),NAMES[i],name(g[b]),proved[rep],222-proved[rep],label))
    for (a,b),work in tasks.items():
        walk_volume(DATA/(a+'.json.gz'), readfile(DATA/(b+'.json')), work, stats)
    stats.update(representatives=len(roots), verified_representatives=sum(v == 222 for v in proved.values()),
                 representative_routes=sum(proved.values()), physical=len(rows),
                 physical_complete=sum(row[4] == 222 for row in rows),
                 physical_routes=sum(row[4] for row in rows),
                 physical_pending=sum(row[5] for row in rows))
    require(stats['physical_routes']+stats['physical_pending']==224*222, 'physical route scope')
    return rows,dict(stats)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-d','--directory',type=Path,default=DATA/'transfer78')
    parser.add_argument('--csv',type=Path)
    args = parser.parse_args()
    rows,summary = audit(args.directory)
    if args.csv:
        with args.csv.open('w',encoding='utf-8-sig',newline='') as stream:
            out = csv.writer(stream)
            out.writerow(['实际白二','白二代表','代表到实际变换','实际黑三','已证白四','待补白四','固定黑着检查'])
            out.writerows(rows)
    print(json.dumps(summary,sort_keys=True))
