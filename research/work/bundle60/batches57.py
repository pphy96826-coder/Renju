"""Reconstruct v57 gains and the rank-indexed search queue from independent records."""
from collections import Counter, defaultdict
import hashlib
import json

from batches53 import _read, _blob, _grid, _in_area, _principal
from verify51 import key, key51, demand, digest, group


def next57(root, profile, r8, order, gaps, frontier):
    """Reconstruct canonical missing edges, frozen ranks and the full dependency closure."""
    nxt = _read(root/'next.json')
    demand(nxt['profile'] == profile.hex(), 'v57 queue profile')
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
           'v57 canonical frontier')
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
    demand(len(rows) == len(grouped), 'v57 group count')
    selected = set()
    strata = Counter()
    for row in rows:
        demand(row['paths'], 'empty v57 group')
        first = bytes.fromhex(row['paths'][0])
        k = key(first[:-1])
        demand(k in grouped and k not in selected, 'duplicate or unknown v57 group')
        selected.add(k)
        ranks = r8[k]
        paths = sorted(grouped[k], key=lambda p:ranks.index(p[-1]))
        indices = [ranks.index(p[-1]) for p in paths]
        prefix = [order.index(first[1])]
        prefix.extend(r8[key(first[:j])].index(first[j]) for j in range(3, len(first)-1, 2))
        demand(row['paths'] == [p.hex() for p in paths] and row['depth'] == len(first) and
               row['indices'] == indices and row['prefix'] == prefix and
               all(type(v) is int for v in row['indices'] + row['prefix']),
               'v57 wrong representative, order or rank')
        gained = closure(paths)
        demand(row['links'] == sum(len(uses[key(p)]) for p in paths) and
               row['gain'] == len(gained) and
               row['single'] == [len(closure([p])) for p in paths] and
               row['earliest'] == min((len(bytes.fromhex(gaps[x]['path'])) for x in gained),
                                      default=len(first)), 'v57 dependency counts')
        strata.update(indices)
    demand(selected == set(grouped) and sum(strata.values()) == len(frontier), 'v57 queue coverage')
    print('v57 frontier by rank', [strata[i] for i in range(8)], len(rows), 'groups', flush=True)


# Each work wave has a time budget in seconds and a task cap. The scheduler
# can reserve up to eight extra tasks for fresh attacks on original boards.
WAVES = ((5,103), (6,101), (6,94), (7,92), (7,90), (8,88), (8,88), (9,82))


def _sources(base, meta, profile):
    """Recover the two parallel records of the final experiment, including all checkpoints."""
    joint, share = _read(base/'joint.json'), _read(base/'share.json')
    names = ['share-work'+str(i) for i in range(len(WAVES))]
    issued = ['share-issued'+str(i) for i in range(len(names)+1)]
    demand(joint['base'] == meta['previous'] and joint['profile'] == profile.hex(),
           'v57 source lineage')
    demand(joint['labels'] == meta['labels'] == ['joint-issued'] and joint['inputs'] == names,
           'v57 unexpected or missing source')
    demand(share == dict(joint, labels=[issued[-1]]), 'v57 inconsistent share and joint records')
    demand({p.name for p in base.glob('share-*') if p.is_dir()} == set(names+issued),
           'v57 missing or unexpected wave')
    demand(len(joint['summary']) == len(names) and isinstance(joint['todo'],dict),
           'v57 incomplete wave records')
    return names, issued, joint


def _tally(row, p, r8):
    """Validate ordering signals. They never constitute evidence that a child was solved."""
    counts = row['counts']
    picks, sibling = counts.get('strong_pick', 0), counts.get('root_sibling', 0)
    demand(type(picks) is int and type(sibling) is int and 0 <= sibling <= picks <= 1 and
           (not sibling or row['closed']) and
           (not picks or r8[key(p[:-1])].index(p[-1]) > 0), 'v57 impossible sibling signal')
    return Counter(tasks=1, solved=int(row['closed']), picks=picks, sibling=sibling)


def _batch(folder, profile, r8, prefix, proof, previous, wave=None):
    """Replay a single work batch or complete bundle of issued certificates."""
    plan, summary = _read(folder/'plan.json'), _read(folder/'summary.json')
    paths = plan['tasks']
    demand(plan['profile'] == profile.hex() and summary['complete'] is True and
           len(paths) == len(set(map(key51, paths))) and
           {x.name for x in folder.glob('*.json.gz')} == {h+'.json.gz' for h in paths},
           'v57 incomplete or duplicate tasks '+folder.name)
    if wave is None:
        demand(plan['method'] == 'exact sibling recombination' and
               all(previous.get(key51(h)) == h for h in paths), 'v57 wrong issued frontier')
    else:
        seconds, cap = WAVES[wave]
        demand((plan['secs'], plan['ms'], plan['workers']) == (seconds,450,12)
               and 0 < len(paths) <= cap+8, 'v57 budget mismatch')
    totals, signals, issued = Counter(), Counter(), {}
    for h in paths:
        p = bytes.fromhex(h)
        prefix(p)
        for i in range(2, len(p), 2):
            a = p[:i+1]
            demand(_in_area(p[i], p[:i]) and _grid(r8[key(a)]) and
                   all(_in_area(w, a) for w in r8[key(a)]), 'v57 task rank area')
        x = _blob(folder/(p.hex()+'.json.gz'))
        demand(h == p.hex() == x['path'] and x['profile'] == profile.hex() and
               type(x['closed']) is bool, 'v57 task identity')
        if x['closed']:
            demand(len(x['proofs']) == 1 and x['proofs'][0]['graph']['path'] == list(p),
                   'v57 wrong closed task root')
        if wave is None:
            demand(x['closed'] and not x['counts'] and not x['gaps'], 'v57 incomplete issued task')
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
                   'v57 unbound residual list')
        totals.update(tasks=1, solved=int(x['closed']), certificates=len(x['proofs']),
                      queries=x['counts'].get('black',0))
        for claim in x['proofs']:
            q = proof(claim)
            demand(q.startswith(p) and (x['closed'] or len(q) > len(p)), 'v57 unrelated claim')
            totals['nodes'] += claim['nodes']
    demand(+totals == Counter(summary['stats']), 'v57 task totals '+folder.name)
    return issued, dict(signals)


def _advance(old, current, final=False):
    demand(all(current.get(h)==x for h,x in old.items()), 'v57 lost or changed certificate')
    if final:
        demand(set(old)==set(current), 'v57 extra final certificate')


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
        demand(digest(folder/f)+'.json.gz' == f, 'v57 boundary digest')
        rows = _blob(folder/f)
        entries = {bytes(x['graph']['path']).hex():x for x in rows}
        demand(len(entries)==len(rows), 'v57 duplicate boundary')
        return f, entries
    source, old = boundary(prior)
    _, current = boundary(root)
    keep = _read(root/'retained.json')
    reused = sorted(h for h,v in current.items() if old.get(h)==v)
    demand(source == keep['source'] and sorted(keep['reused']) == reused and
           keep['replayed'] == len(current)-len(reused), 'v57 boundary reuse accounting')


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
           all(still_open.get(key51(r['path']))==r for r in current), 'v57 parent propagation')
    return len(old)-len(still_open)


def evidence57(root, meta, profile, r8, proof, prefix):
    base, prior = root.parent, root.parent.parent/'v56'/'result'
    previous = {key51(h): h for h in _read(prior/'frontier.json')['paths']}
    before, now = _principal(prior), _principal(root)
    demand(set(before) == set(now) and all(
        now[h]['black'] == z['black'] and now[h]['order'] == z['order']
        and (not z['solved'] or now[h]['solved']) for h,z in before.items()),
        'v57 opening strategy drift')
    names, checkpoints, record = _sources(base, meta, profile)
    support = _read(root/'support.json')
    demand(support['base']==meta['previous'] and support['profile']==profile.hex()
           and set(support['labels'])=={'joint-issued'}, 'v57 unbound support')

    # Check a repeated positive once. The cache key covers the complete
    # serialized certificate rather than its claimed digest or root alone.
    cache = {}
    def checked(claim):
        stamp = hashlib.sha256(json.dumps(claim,sort_keys=True,separators=(',',':')).encode()).digest()
        if stamp not in cache:
            cache[stamp] = proof(claim)
        return cache[stamp]

    args = profile, r8, prefix, checked, previous
    old, sizes, signals = {}, [], Counter()
    for j, name in enumerate(checkpoints):
        current, _ = _batch(base/name,*args)
        _advance(old,current)
        sizes.append(len(current))
        old = current
        if j < len(names):
            _, stats = _batch(base/names[j],*args,wave=j)
            demand(stats == record['summary'][j], 'v57 wave statistics '+names[j])
            signals.update(stats)
    final, _ = _batch(base/'joint-issued',*args)
    _advance(old,final,final=True)
    resolved = _coverage(final,previous)
    demand(sorted(meta['closed'])==resolved==sorted(support['labels']['joint-issued']),
           'v57 publication support mismatch')
    demand(set(record['todo']) == set(previous.values())-set(final), 'v57 unresolved task accounting')
    for h, tails in record['todo'].items():
        demand(tails and len(tails)==len(set(map(key51,tails))), 'v57 repeated or empty task tails')
        p = bytes.fromhex(h)
        for ticket in tails:
            q = bytes.fromhex(ticket)
            prefix(q)
            demand(q[:2]==p[:2] and set(p[::2])<=set(q[::2]) and set(p[1::2])<=set(q[1::2]),
                   'v57 unrelated continuation')
    gained = _reconstruct(prior,root,resolved)
    _retained(prior,root)
    print('v57 evidence',len(names),'work batches',dict(signals),'checkpoints',sizes,
          len(resolved),'unique adopted positions',gained,'new parents',flush=True)
