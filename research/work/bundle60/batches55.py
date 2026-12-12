"""Reconstruct v55 gains and the rank-indexed search queue from independent records."""
from collections import Counter, defaultdict
import re

from batches53 import _read, _blob, _grid, _in_area, _principal
from verify51 import key, key51, demand


def next55(root, profile, r8, order, gaps, frontier):
    """Reconstruct canonical missing edges, frozen ranks and the full dependency closure."""
    nxt = _read(root/'next.json')
    demand(nxt['profile'] == profile.hex(), 'v55 queue profile')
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
           'v55 canonical frontier')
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
    demand(len(rows) == len(grouped), 'v55 group count')
    selected = set()
    strata = Counter()
    for row in rows:
        demand(row['paths'], 'empty v55 group')
        first = bytes.fromhex(row['paths'][0])
        k = key(first[:-1])
        demand(k in grouped and k not in selected, 'duplicate or unknown v55 group')
        selected.add(k)
        ranks = r8[k]
        paths = sorted(grouped[k], key=lambda p:ranks.index(p[-1]))
        indices = [ranks.index(p[-1]) for p in paths]
        prefix = [order.index(first[1])]
        prefix.extend(r8[key(first[:j])].index(first[j]) for j in range(3, len(first)-1, 2))
        demand(row['paths'] == [p.hex() for p in paths] and row['depth'] == len(first) and
               row['indices'] == indices and row['prefix'] == prefix and
               all(type(v) is int for v in row['indices'] + row['prefix']),
               'v55 wrong representative, order or rank')
        gained = closure(paths)
        demand(row['links'] == sum(len(uses[key(p)]) for p in paths) and
               row['gain'] == len(gained) and
               row['single'] == [len(closure([p])) for p in paths] and
               row['earliest'] == min((len(bytes.fromhex(gaps[x]['path'])) for x in gained),
                                      default=len(first)), 'v55 dependency counts')
        strata.update(indices)
    demand(selected == set(grouped) and sum(strata.values()) == len(frontier), 'v55 queue coverage')
    print('v55 frontier by rank', [strata[i] for i in range(8)], len(rows), 'groups', flush=True)


def evidence55(root, meta, profile, r8, proof, prefix):
    """Count exact prior-frontier positions appearing in positive, validated subgraphs."""
    base = root.parent
    prior = base.parent/'v54'/'integrated'
    previous = {key51(h): h for h in _read(prior/'frontier.json')['paths']}
    before, now = _principal(prior), _principal(root)
    demand(set(before) == set(now) and all(
        now[h]['black'] == z['black'] and now[h]['order'] == z['order']
        and (not z['solved'] or now[h]['solved']) for h, z in before.items()),
        'v55 opening strategy drift')
    labels = meta['labels']
    demand(isinstance(labels, list) and len(labels) == len(set(labels)) and
           all(isinstance(v, str) and re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*', v)
               for v in labels), 'v55 batch labels')
    support = _read(root/'support.json')
    demand(support['base'] == meta['previous'] and support['profile'] == profile.hex() and
           isinstance(support['labels'], dict) and set(labels) == set(support['labels']),
           'v55 missing or unbound support records')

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
    attempts = total = 0
    for name in labels:
        folder = base/name
        plan, summary = _read(folder/'plan.json'), _read(folder/'summary.json')
        demand(plan['profile'] == profile.hex() and summary['complete'] is True and
               len(plan['tasks']) == len(set(map(key51, plan['tasks']))),
               'v55 incomplete or redundant task list')
        counts, found = Counter(), set()
        for h in plan['tasks']:
            p = bytes.fromhex(h)
            prefix(p)
            for i in range(2, len(p), 2):
                a = p[:i+1]
                demand(_in_area(p[i], p[:i]) and _grid(r8[key(a)]) and
                       all(_in_area(w, a) for w in r8[key(a)]), 'v55 task rank area')
            x = _blob(folder/(p.hex()+'.json.gz'))
            demand(p.hex() == h == x['path'] and x['profile'] == profile.hex() and
                   type(x['closed']) is bool, 'v55 task identity')
            if x['closed']:
                demand(len(x['proofs']) == 1 and x['proofs'][0]['graph']['path'] == list(p),
                       'v55 closed task root')
            if 'issued' in name:
                demand(x['closed'], 'v55 incomplete issued certificate')
            counts.update(tasks=1, solved=int(x['closed']), certificates=len(x['proofs']),
                          queries=x['counts'].get('black', 0))
            for claim in x['proofs']:
                q = proof(claim)
                demand(q.startswith(p) and (x['closed'] or len(q)>len(p)), 'v55 unrelated claim')
                coverage(claim['graph'], q, found)
                counts['nodes'] += claim['nodes']
        demand(+counts == Counter(summary['stats']), 'v55 totals '+name)
        demand(sorted(support['labels'][name]) == sorted(previous[k] for k in found),
               'v55 per-batch support '+name)
        resolved.update(found)
        attempts += counts['tasks']
        total += len(found)
    demand(sorted(previous[k] for k in resolved) == sorted(meta['closed']), 'v55 gain mismatch')
    print('v55 evidence', len(labels), 'batches', attempts, 'tasks', total, 'label hits',
          len(resolved), 'unique new boards', flush=True)
