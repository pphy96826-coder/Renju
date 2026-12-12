"""Reconstruct v60 gains and the rank-indexed search queue from independent records."""
from collections import Counter, defaultdict
import hashlib
import json

from batches53 import _read, _blob, _grid, _in_area, _principal
from verify51 import key, key51, demand, digest, ranks, validate8


def next60(root, profile, r8, order, gaps, frontier):
    """Reconstruct canonical missing edges, frozen ranks and the full dependency closure."""
    nxt = _read(root/'next.json')
    demand(nxt['profile'] == profile.hex(), 'v60 queue profile')
    uses, children, direct = defaultdict(set), {}, defaultdict(list)
    for parent, edge in gaps.items():
        a = bytes.fromhex(edge['path']) + bytes([edge['b']])
        children[parent] = set()
        for w in edge['need']:
            q = a + bytes([w])
            child = key(q)
            children[parent].add(child)
            uses[child].add(parent)
            if child not in gaps:
                direct[child].append((len(edge['need']), q))

    # At a transposition, choose the parent with fewer missing replies and
    # break ties by the recorded sequence, not by the first DFS visit.
    chosen = {k: min(candidates)[1] for k, candidates in direct.items()}
    demand(len(frontier) == len(chosen) and set(frontier) == {p.hex() for p in chosen.values()},
           'v60 canonical frontier')
    grouped = defaultdict(list)
    for p in chosen.values():
        grouped[key(p[:-1])].append(p)

    def closure(paths):
        solved = set(map(key, paths))
        stack = list(solved)
        added = set()
        while stack:
            for parent in uses[stack.pop()]:
                if parent not in solved and children[parent] <= solved:
                    solved.add(parent)
                    added.add(parent)
                    stack.append(parent)
        return added

    rows = nxt['groups']
    demand(len(rows) == len(grouped), 'v60 group count')
    selected = set()
    strata = Counter()
    for row in rows:
        demand(row['paths'], 'empty v60 group')
        first = bytes.fromhex(row['paths'][0])
        k = key(first[:-1])
        demand(k in grouped and k not in selected, 'duplicate or unknown v60 group')
        selected.add(k)
        ranks = r8[k]
        paths = sorted(grouped[k], key=lambda p:ranks.index(p[-1]))
        indices = [ranks.index(p[-1]) for p in paths]
        prefix = [order.index(first[1])]
        prefix.extend(r8[key(first[:j])].index(first[j]) for j in range(3, len(first)-1, 2))
        demand(row['paths'] == [p.hex() for p in paths] and row['depth'] == len(first) and
               row['indices'] == indices and row['prefix'] == prefix and
               all(type(v) is int for v in row['indices'] + row['prefix']),
               'v60 wrong representative, order or rank')
        gained = closure(paths)
        demand(row['links'] == sum(len(uses[key(p)]) for p in paths) and
               row['gain'] == len(gained) and
               row['single'] == [len(closure([p])) for p in paths] and
               row['earliest'] == min((len(bytes.fromhex(gaps[x]['path'])) for x in gained),
                                      default=len(first)), 'v60 dependency counts')
        strata.update(indices)
    demand(selected == set(grouped) and sum(strata.values()) == len(frontier), 'v60 queue coverage')
    print('v60 frontier by rank', [strata[i] for i in range(8)], len(rows), 'groups', flush=True)


WAVES = ((11,60),(6,102),(6,104),(7,108),(7,108),(8,100),(9,96),(9,96))
BASE = 'd033ee45265882e4f39d218b2bbd3ebf66ada247708c546522378f5b6f1775db'
FRONT = '500cf73c989dc4ba4e831719ddbb0434b8c6321b2fc4c6e4f1ef3338e60344d4'


def _sources(base, meta, profile):
    """Recover the two parallel records of the final experiment, including all checkpoints."""
    joint, patch = _read(base/'joint.json'), _read(base/'patch.json')
    names = ['patch-work'+str(i) for i in range(len(WAVES))]
    issued = ['patch-issued'+str(i) for i in range(len(names)+1)]
    demand(joint['base'] == meta['previous'] and joint['profile'] == profile.hex(),
           'v60 source lineage')
    demand(joint['labels'] == meta['labels'] == ['joint-issued'] and joint['inputs'] == names,
           'v60 unexpected or missing source')
    demand(patch == dict(joint, labels=[issued[-1]]), 'v60 inconsistent patch and joint records')
    demand({p.name for p in base.glob('patch-*') if p.is_dir()} == set(names+issued),
           'v60 missing or unexpected wave')
    demand(len(joint['summary']) == len(names) and isinstance(joint['todo'],dict),
           'v60 incomplete wave records')
    return names, issued, joint


def _tally(row, p, r8):
    """Validate ordering signals. They never constitute evidence that a child was solved."""
    counts = row['counts']
    picks, sibling = counts.get('strong_pick', 0), counts.get('root_sibling', 0)
    demand(type(picks) is int and type(sibling) is int and 0 <= sibling <= picks <= 1 and
           (not sibling or row['closed']) and
           (not picks or r8[key(p[:-1])].index(p[-1]) > 0), 'v60 impossible sibling signal')
    tape=counts.get('tape_offer',0)
    demand(type(tape) is int and tape>=0,'v60 invalid hint count')
    forces = counts.get('forced_defense',0)
    cuts = counts.get('discarded_line',0)
    demand(all(type(v) is int and v>=0 for v in (forces,cuts)), 'v60 bad tactical counters')
    return Counter(tasks=1, solved=int(row['closed']), picks=picks, sibling=sibling, tape=tape,
                   forces=forces, cuts=cuts)


def _batch(folder, profile, r8, prefix, proof, previous, wave=None):
    """Replay a single work batch or complete bundle of issued certificates."""
    plan, summary = _read(folder/'plan.json'), _read(folder/'summary.json')
    paths = plan['tasks']
    demand(plan['profile'] == profile.hex() and summary['complete'] is True and
           len(paths) == len(set(map(key51, paths))) and
           {x.name for x in folder.glob('*.json.gz')} == {h+'.json.gz' for h in paths},
           'v60 incomplete or duplicate tasks '+folder.name)
    if wave is None:
        demand(plan['method'] == 'exact sibling recombination' and
               all(previous.get(key51(h)) == h for h in paths), 'v60 wrong issued frontier')
    else:
        seconds, cap = WAVES[wave]
        demand((plan['secs'], plan['ms'], plan['workers']) == (seconds,450,12)
               and 0 < len(paths) <= cap, 'v60 budget mismatch')
    totals, signals, issued = Counter(), Counter(), {}
    for h in paths:
        p = bytes.fromhex(h)
        prefix(p)
        for i in range(2, len(p), 2):
            a = p[:i+1]
            demand(_in_area(p[i], p[:i]) and _grid(r8[key(a)]) and
                   all(_in_area(w, a) for w in r8[key(a)]), 'v60 task rank area')
        x = _blob(folder/(p.hex()+'.json.gz'))
        demand(h == p.hex() == x['path'] and x['profile'] == profile.hex() and
               type(x['closed']) is bool, 'v60 task identity')
        if x['closed']:
            demand(len(x['proofs']) == 1 and x['proofs'][0]['graph']['path'] == list(p),
                   'v60 wrong closed task root')
        if wave is None:
            demand(x['closed'] and not x['counts'] and not x['gaps'], 'v60 incomplete issued task')
            issued[h] = x['proofs'][0]
        else:
            signals.update(_tally(x,p,r8))
        for gap in x['gaps']:
            a = bytes.fromhex(gap['a'])
            ws = gap['ws']
            demand(a.startswith(p) and len(a)%2 == 1 and len(a) <= 33 and _grid(a)
                   and len(ws) == 8 and _grid(ws) and ws == r8[key(a)]
                   and _in_area(a[-1], a[:-1]) and all(_in_area(w,a) for w in ws)
                   and [w for w in ws if w in gap['miss']] == gap['miss'],
                   'v60 unbound residual list')
        totals.update(tasks=1, solved=int(x['closed']), certificates=len(x['proofs']),
                      queries=x['counts'].get('black',0))
        for claim in x['proofs']:
            q = proof(claim)
            demand(q.startswith(p) and (x['closed'] or len(q) > len(p)), 'v60 unrelated claim')
            totals['nodes'] += claim['nodes']
    demand(+totals == Counter(summary['stats']), 'v60 task totals '+folder.name)
    return issued, dict(signals)


def _advance(old, current, final=False):
    demand(all(current.get(h)==x for h,x in old.items()), 'v60 lost or changed certificate')
    if final:
        demand(set(old)==set(current), 'v60 extra final certificate')


def _coverage(issued, previous):
    """Count prior-frontier positions once, whether roots or internal positives."""
    found = set()
    for h, claim in issued.items():
        graph = claim['graph']
        stack, seen = [(bytes.fromhex(h),0)], set()
        while stack:
            p, i = stack.pop()
            if i in seen:
                continue
            seen.add(i)
            k = key(p)
            if k in previous:
                found.add(previous[k])
            node = graph['nodes'][i]
            for w, child in node.get('white', {}).items():
                stack.append((p+bytes([node['black'],int(w)]),child))
    return sorted(found)


def _retained(prior, root):
    def boundary(folder):
        f = _read(folder/'edges.json')['boundary']['file']
        demand(digest(folder/f)+'.json.gz' == f, 'v60 boundary digest')
        rows = _blob(folder/f)
        entries = {bytes(x['graph']['path']).hex():x for x in rows}
        demand(len(entries)==len(rows), 'v60 duplicate boundary')
        return f, entries
    source, old = boundary(prior)
    _, current = boundary(root)
    keep = _read(root/'retained.json')
    reused = sorted(h for h,v in current.items() if old.get(h)==v)
    demand(source == keep['source'] and sorted(keep['reused']) == reused and
           keep['replayed'] == len(current)-len(reused), 'v60 boundary reuse accounting')


def _reconstruct(prior, root, resolved):
    """Propagate only the newly proved leaves through the prior graph, longest paths first."""
    old = _read(prior/'edges.json')['open']
    solved = set(map(key51, resolved))
    still_open = {}
    for r in sorted(old, key=lambda x: -len(x['path'])):
        p = bytes.fromhex(r['path'])
        a = p+bytes([r['b']])
        remaining = [w for w in r['need'] if key(a+bytes([w])) not in solved]
        if remaining:
            still_open[key(p)] = dict(r, need=remaining)
        else:
            solved.add(key(p))
    current = _read(root/'edges.json')['open']
    demand(len(still_open)==len(current) and
           all(still_open.get(key51(r['path']))==r for r in current), 'v60 parent propagation')
    return len(old)-len(still_open)


def evidence60(root, meta, profile, r8, proof, prefix):
    base, prior = root.parent, root.parent.parent/'v59'/'result'
    demand(meta['previous']==digest(prior/'delta.json')==BASE and digest(prior/'frontier.json')==FRONT,
           'v60 wrong predecessor or frontier')
    previous = {key51(h): h for h in _read(prior/'frontier.json')['paths']}
    before, now = _principal(prior), _principal(root)
    demand(set(before) == set(now) and all(
        now[h]['black'] == z['black'] and now[h]['order'] == z['order']
        and (not z['solved'] or now[h]['solved']) for h,z in before.items()),
        'v60 opening strategy drift')
    names, checkpoints, record = _sources(base, meta, profile)
    support = _read(root/'support.json')
    demand(support['base']==meta['previous'] and support['profile']==profile.hex()
           and set(support['labels'])=={'joint-issued'}, 'v60 unbound support')

    # Check a repeated positive once. The cache key covers the complete
    # serialized certificate rather than its claimed digest or root alone.
    cache = {}
    def checked(claim):
        stamp = hashlib.sha256(json.dumps(claim,sort_keys=True,separators=(',',':')).encode()).digest()
        if stamp not in cache:
            cache[stamp] = proof(claim)
        return cache[stamp]

    sources, accepted, remaining = _rebound(base, profile, r8, checked, prefix)
    completed = []
    args = profile, r8, prefix, checked, previous
    old, sizes, signals = {}, [], Counter()
    for j, name in enumerate(checkpoints):
        current, _ = _batch(base/name,*args)
        _advance(old,current)
        if j == 0:
            demand(accepted=={h:c['digest'] for h,c in current.items()}, 'v60 pilot receipts changed')
        remaining, completed = _repair(_read(base/f'repair-{j}.json'),old,current,remaining,completed)
        sizes.append(len(current))
        old = current
        if j < len(names):
            _, stats = _batch(base/names[j],*args,wave=j)
            demand(stats == record['summary'][j], 'v60 wave statistics '+names[j])
            signals.update(stats)
    final, _ = _batch(base/'joint-issued',*args)
    _advance(old,final,final=True)
    demand(record['via']==completed, 'v60 transfer attribution changed')
    resolved = _coverage(final,previous)
    demand(sorted(meta['closed'])==resolved==sorted(support['labels']['joint-issued']),
           'v60 publication support mismatch')
    demand(set(record['todo']) == set(previous.values())-set(final), 'v60 unresolved task accounting')
    for h, tails in record['todo'].items():
        demand(tails and len(tails)==len(set(map(key51,tails))), 'v60 repeated or empty task tails')
        p = bytes.fromhex(h)
        for ticket in tails:
            q = bytes.fromhex(ticket)
            prefix(q)
            demand(q[:2]==p[:2] and set(p[::2])<=set(q[::2]) and set(p[1::2])<=set(q[1::2]),
                   'v60 unrelated continuation')
    gained = _reconstruct(prior,root,resolved)
    _retained(prior,root)
    _adoption(root, final, completed, sources)
    print('v60 evidence',len(names),'work batches',dict(signals),'checkpoints',sizes,
          len(resolved),'unique adopted positions',gained,'new parents',flush=True)


def _repair(row, old, current, previous, completed):
    selected, remaining = row['completed'], row['remaining']
    demand(selected[:len(completed)]==completed and len(set(selected))==len(selected)
           and set(selected)<=set(current), 'v60 bad repair progression')
    for h in selected[len(completed):]:
        z=current[h]['graph']['nodes'][0]
        demand(h not in old and 'white' in z and h+format(z['black'],'02x') in previous,
               'v60 no previous borrowed attack for this receipt')
    for a,qs in remaining.items():
        demand(a in previous and qs and qs==[q for q in previous[a] if q in qs]
               and a[:-2] not in old, 'v60 missing list expanded or detached')
    return remaining,selected


def _rebound(base, profile, r8, proof, prefix):
    from fuzzycheck60 import _stamps, _combine
    bench=base.parent/'bench60'
    sample=_read(bench/'sample.json')
    demand(sample['base']==BASE and sample['profile']==profile.hex(), 'v60 sample lineage')
    _benchmark(bench, sample, r8)
    lookup={x['p']:x for half in sample['parts'] for x in half}
    arms, accepted, remaining, overlay, merged = {},{},{},{},{}
    sources={'borrow':{}, 'tape':{}}
    for j in (0,3,1,2):
        method='borrow' if j in (0,3) else 'tape'
        stem=f'trial-{j}'
        d=bench/stem
        plan, summary=_read(d/'plan.json'), _read(d/'summary.json')
        tasks=[x['p'] for x in sample['parts'][j//2]]
        demand(plan==dict(tasks=tasks,secs=8,ms=450,workers=12,profile=profile.hex())
               and summary['complete'] is True and
               {x.name for x in d.glob('*.json.gz')}=={h+'.json.gz' for h in tasks},
               'v60 paired trial missing or reassigned')
        extra=_read(d/'ranks.json')
        ext={key51(h):ws for h,ws in extra}
        demand(len(ext)==len(extra), 'v60 duplicate arm rank')
        overlay[stem+'.sqlite']=[sum(k not in merged for k in ext),
                                 sum(k in merged and merged[k]!=ws for k,ws in ext.items())]
        for k,ws in ext.items():
            demand(merged.setdefault(k,ws)==r8.get(k), 'v60 overlay rank drift')
        full,stats={},Counter()
        for h in tasks:
            p=bytes.fromhex(h)
            prefix(p)
            row=_blob(d/(h+'.json.gz'))
            demand(row['path']==h and row['profile']==profile.hex() and type(row['closed']) is bool,
                   'v60 wrong trial row')
            if row['closed']:
                demand(len(row['proofs'])==1 and row['proofs'][0]['graph']['path']==list(p)
                       and not row['gaps'], 'v60 invalid complete transfer')
            for z in row['gaps']:
                a=bytes.fromhex(z['a'])
                ws=z['ws']
                demand(a.startswith(p) and len(a)%2==1 and _grid(a) and len(a)<=33 and
                       ws==ext.get(key(a),r8.get(key(a))) and
                       z['miss']==[w for w in ws if w in z['miss']], 'v60 changed arm gap')
                if method=='borrow' and a[:-1]==p:
                    demand(a[-1] in {r['black'] for r in lookup[h]['sources']},
                           'v60 transfer not suggested by a source')
                    if len(z['miss'])<=4 and r8.get(key(a))==ws:
                        remaining[a.hex()]=[(a+bytes([w])).hex() for w in z['miss']]
            for claim in row['proofs']:
                q=proof(claim)
                demand(q.startswith(p) and (row['closed'] or len(q)>len(p)),
                       'v60 orphan transfer')
                _combine(sources[method],_stamps(claim))
                if row['closed']:
                    full[h]=claim['digest']
                stats['nodes']+=claim['nodes']
            stats.update(tasks=1,solved=int(row['closed']),certificates=len(row['proofs']),
                         queries=row['counts'].get('black',0))
        demand(+stats==Counter(summary['stats']), 'v60 wrong arm totals')
        accepted.update(full)
        arms[stem]=dict(accepted=full,changed={},counters=dict(used=stats['certificates']))
    for folder in (base,bench):
        demand(_read(folder/'overlay.json')==overlay and not _read(folder/'rebuilt.json')
               and _read(folder/'rebound.json')==dict(profile=profile.hex(),base=BASE,arms=arms),
               'v60 inconsistent trial bindings')
    return sources,accepted,remaining


def _adoption(root, final, completed, sources):
    from fuzzycheck60 import _stamps, _combine, _hits
    issued, attached, repaired, reused = {},{},{},{}
    for h,claim in final.items():
        stamps=_stamps(claim)
        _combine(issued,stamps)
        if h in completed:
            _combine(repaired,stamps)
    files=[r['file'] for r in _read(root/'index.json')['parts']]
    files.append(_read(root/'edges.json')['boundary']['file'])
    retained=set(_read(root/'retained.json')['reused'])
    for file in files:
        for claim in _blob(root/file):
            prior=file==files[-1] and bytes(claim['graph']['path']).hex() in retained
            _combine(reused if prior else attached,_stamps(claim))
    demand(len(issued['roots'])==len(final) and issued['roots']<=attached['branches'],
           'v60 issued root not in changed publication')
    print('v60 issued roots in new records', _hits(issued,attached),flush=True)
    for name,index in sources.items():
        print('v60', name, 'in issued', _hits(index,issued), 'in repaired', _hits(index,repaired),
              'in new records', _hits(index,attached), 'in old boundary', _hits(index,reused),flush=True)


# Pin the exact donor archives replayed independently by fuzzycheck60.py.
# Their large raw trees are not proof substitutes. Every accepted positive
# still passes the current release's proof callback and frozen rank checks.
DONORS = {
    'sample.json':'075178299fc1d7a15040f0d6f2ed87ad5de728d2883b6b0684e36efda8fe649f',
    'donors.json.gz':'e4f3c587022a39319a8c12f97395e8f84a98215c1b5d1fe963f360112477d711',
    'raw-one.json.gz':'a2237f12fa2f8df41e400637d96dc428b094f75986265c31db946a9870f99be0',
}


def _benchmark(bench, sample, r8):
    demand(all(digest(bench/name)==code for name,code in DONORS.items()), 'v60 donor archive changed')
    queue=_read(bench.parent/'v59/result/next.json')['groups']
    weak={h:i for row in queue for h,i in zip(row['paths'],row['indices']) if i>=4}
    order=sorted(weak,key=lambda h:hashlib.sha256(b'borrow-60'+bytes.fromhex(h)).digest())
    demand(len(order)==80 and [[z['p'] for z in half] for half in sample['parts']]
           ==[order[::2],order[1::2]], 'v60 destination assignment')
    count=0
    for z in sum(sample['parts'],[]):
        p=bytes.fromhex(z['p'])
        ws=r8[key(p[:-1])]
        demand(z['rank']-1==ws.index(p[-1])==weak[z['p']], 'v60 destination rank')
        unique=set()
        for src in z['sources']:
            i=src['rank']-1
            demand(type(i) is int and 0<=i<4 and i not in unique and ws[i]==src['white']
                   and _in_area(src['black'],p[:-1]+bytes([ws[i]])), 'v60 donor rank or move')
            unique.add(i)
            count+=1
    demand(count==228, 'v60 donor count')
