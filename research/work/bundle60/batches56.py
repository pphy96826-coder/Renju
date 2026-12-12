"""Reconstruct v56 gains and the rank-indexed search queue from independent records."""
from collections import Counter, defaultdict

from batches53 import _read, _blob, _grid, _in_area, _principal
from verify51 import key, key51, demand, digest, group


def next56(root, profile, r8, order, gaps, frontier):
    """Reconstruct canonical missing edges, frozen ranks and the full dependency closure."""
    nxt = _read(root/'next.json')
    demand(nxt['profile'] == profile.hex(), 'v56 queue profile')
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
           'v56 canonical frontier')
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
    demand(len(rows) == len(grouped), 'v56 group count')
    selected = set()
    strata = Counter()
    for row in rows:
        demand(row['paths'], 'empty v56 group')
        first = bytes.fromhex(row['paths'][0])
        k = key(first[:-1])
        demand(k in grouped and k not in selected, 'duplicate or unknown v56 group')
        selected.add(k)
        ranks = r8[k]
        paths = sorted(grouped[k], key=lambda p:ranks.index(p[-1]))
        indices = [ranks.index(p[-1]) for p in paths]
        prefix = [order.index(first[1])]
        prefix.extend(r8[key(first[:j])].index(first[j]) for j in range(3, len(first)-1, 2))
        demand(row['paths'] == [p.hex() for p in paths] and row['depth'] == len(first) and
               row['indices'] == indices and row['prefix'] == prefix and
               all(type(v) is int for v in row['indices'] + row['prefix']),
               'v56 wrong representative, order or rank')
        gained = closure(paths)
        demand(row['links'] == sum(len(uses[key(p)]) for p in paths) and
               row['gain'] == len(gained) and
               row['single'] == [len(closure([p])) for p in paths] and
               row['earliest'] == min((len(bytes.fromhex(gaps[x]['path'])) for x in gained),
                                      default=len(first)), 'v56 dependency counts')
        strata.update(indices)
    demand(selected == set(grouped) and sum(strata.values()) == len(frontier), 'v56 queue coverage')
    print('v56 frontier by rank', [strata[i] for i in range(8)], len(rows), 'groups', flush=True)


def evidence56(root, meta, profile, r8, proof, prefix):
    """Count exact prior-frontier positions appearing in positive, validated subgraphs."""
    base = root.parent
    prior = base.parent/'v55'/'result'
    previous = {key51(h): h for h in _read(prior/'frontier.json')['paths']}
    before, now = _principal(prior), _principal(root)
    demand(set(before) == set(now) and all(
        now[h]['black'] == z['black'] and now[h]['order'] == z['order']
        and (not z['solved'] or now[h]['solved']) for h, z in before.items()),
        'v56 opening strategy drift')
    def bound(name):
        x = _read(base/name)
        demand(x['base'] == meta['previous'] and x['profile'] == profile.hex(),
               'v56 source lineage '+name)
        return x

    joint = bound('joint.json')
    labels = meta['labels']
    demand(labels == joint['labels'] == ['joint-issued'], 'v56 unapproved publication batch')
    inputs = joint['inputs']
    demand(isinstance(inputs, list) and inputs and all(isinstance(x, str) for x in inputs),
           'v56 experiment names')
    q = [i for i, name in enumerate(inputs) if name.startswith('close-issued')]
    demand(len(q) == 1, 'v56 missing or duplicate pilot')
    n = q[0]
    close = ['close-work'+str(i) for i in range(n)] + ['close-issued'+str(n)]
    rush = ['rush-work'+str(i) for i in range(len(inputs)-n-1)]
    demand(inputs == close + rush, 'v56 incomplete or unordered input sequence')
    if (base/'near.json').exists():
        near = bound('near.json')
        demand(near['labels'] == close, 'v56 wrong pilot sequence')
        origins = _origins(prior, previous)
        demand(near['origins'] == origins, 'v56 target selection drift')
    else:
        near = None
    if (base/'rush.json').exists():
        experiment = bound('rush.json')
        demand(experiment['inputs'] == inputs and experiment['labels'] == ['rush-issued'+str(len(rush))]
               and experiment.get('todo') == joint.get('todo'), 'v56 changed joint experiment')
    support = _read(root/'support.json')
    demand(support['base'] == meta['previous'] and support['profile'] == profile.hex() and
           isinstance(support['labels'], dict) and set(labels) == set(support['labels']),
           'v56 missing or unbound support records')

    def coverage(graph, start, found):
        seen = set()
        def visit(q, j):
            if j in seen:
                return
            seen.add(j)
            k = key(q)
            if k in previous:
                found.add(k)
            node = graph['nodes'][j]
            for w, child in node.get('white', {}).items():
                visit(q + bytes([node['black'], int(w)]), child)
        visit(start, 0)

    resolved = set()
    attempts = 0
    issued = {}
    for name in inputs + labels:
        folder = base/name
        plan, summary = _read(folder/'plan.json'), _read(folder/'summary.json')
        demand(plan['profile'] == profile.hex() and summary['complete'] is True and
               len(plan['tasks']) == len(set(map(key51, plan['tasks']))),
               'v56 incomplete or redundant task list')
        counts, found = Counter(), set()
        if 'issued' in name:
            demand(all(previous.get(key51(h)) == h for h in plan['tasks']),
                   'v56 issued root outside the original frontier')
            issued[name] = set(plan['tasks'])
        for h in plan['tasks']:
            p = bytes.fromhex(h)
            prefix(p)
            for i in range(2, len(p), 2):
                a = p[:i+1]
                demand(_in_area(p[i], p[:i]) and _grid(r8[key(a)]) and
                       all(_in_area(w, a) for w in r8[key(a)]), 'v56 task rank area')
            x = _blob(folder/(p.hex()+'.json.gz'))
            demand(p.hex() == h == x['path'] and x['profile'] == profile.hex() and
                   type(x['closed']) is bool, 'v56 task identity')
            if x['closed']:
                demand(len(x['proofs']) == 1 and x['proofs'][0]['graph']['path'] == list(p),
                       'v56 closed task root')
            if 'issued' in name:
                demand(x['closed'], 'v56 incomplete issued certificate')
            # Work batches feed the next round's move ordering. They may
            # record an empty miss list, but cannot change a frozen order.
            for gap in x.get('gaps', []):
                a = bytes.fromhex(gap['a'])
                ws = gap['ws']
                demand(a.startswith(p) and len(a) % 2 == 1 and len(a) <= 33 and _grid(a) and
                       len(ws) == 8 and _grid(ws) and ws == r8[key(a)] and
                       _in_area(a[-1], a[:-1]) and all(_in_area(w, a) for w in ws) and
                       [w for w in ws if w in gap['miss']] == gap['miss'],
                       'v56 invalid trial rank or residual list')
            counts.update(tasks=1, solved=int(x['closed']), certificates=len(x['proofs']),
                          queries=x['counts'].get('black', 0))
            for claim in x['proofs']:
                q = proof(claim)
                demand(q.startswith(p) and (x['closed'] or len(q)>len(p)), 'v56 unrelated claim')
                coverage(claim['graph'], q, found)
                counts['nodes'] += claim['nodes']
        demand(+counts == Counter(summary['stats']), 'v56 totals '+name)
        if name in labels:
            demand(sorted(support['labels'][name]) == sorted(previous[k] for k in found),
                   'v56 per-batch support '+name)
            resolved.update(found)
        else:
            attempts += counts['tasks']
    pilot, final = issued[close[-1]], issued['joint-issued']
    # A newly published proof may also contain a different old frontier
    # position as an interior node. Count it once, with the previous path.
    demand(pilot <= final <= set(meta['closed']) and sorted(meta['closed']) ==
           sorted(previous[k] for k in resolved), 'v56 gain mismatch')
    if near is not None:
        demand(pilot <= set(origins) and set(near['todo']) == set(origins) - pilot,
               'v56 pilot accounting')
    if 'todo' in joint:
        demand(set(joint['todo']) == set(previous.values()) - final, 'v56 residual accounting')
    if (root/'retained.json').exists():
        retained = _read(root/'retained.json')
        def boundary(dirpath):
            f = _read(dirpath/'edges.json')['boundary']['file']
            demand(digest(dirpath/f)+'.json.gz' == f, 'v56 boundary digest')
            return f, {bytes(v['graph']['path']).hex():v for v in _blob(dirpath/f)}
        source, old = boundary(prior)
        _, current = boundary(root)
        same = {h for h,v in current.items() if old.get(h)==v}
        demand(source == retained['source'] and sorted(same) == sorted(retained['reused']) and
               len(current)-len(same) == retained['replayed'], 'v56 boundary reuse')
    print('v56 evidence', len(inputs), 'source batches', attempts, 'input tasks',
          len(pilot), 'pilot roots', len(final), 'unique adopted positions', flush=True)


def _origins(prior, previous):
    """Recompute the one/two-gap White-4 targets and all paths sharing a transposition."""
    coords = {group([v]):v for v in range(225)}
    starts = [bytes(coords[k] for k in p.split()) for p,row in _principal(prior).items()
              if 0 < row['pending'] <= 2]
    edges = {key51(x['path']):x for x in _read(prior/'edges.json')['open']}
    origins = defaultdict(set)
    for p in starts:
        stack, seen = [p], set()
        while stack:
            q = stack.pop()
            k = key(q)
            if k in seen:
                continue
            seen.add(k)
            if k in previous:
                origins[previous[k]].add(p.hex())
            else:
                x = edges[k]
                stack.extend(q+bytes([x['b'],w]) for w in x['need'])
    return {h:sorted(s) for h,s in origins.items()}
