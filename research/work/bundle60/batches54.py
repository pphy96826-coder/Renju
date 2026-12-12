"""Audit v54 application receipts and rebuild the two-arm import from raw v53 tasks."""
from collections import Counter
from batches53 import _read, _blob, _grid, _in_area, _principal
from verify51 import key, key51, demand


def evidence54(root, meta, profile, r8, proof, prefix):
    base = root.parent
    prior = base.parent/'v53'/'result'
    previous = {key51(h): h for h in _read(prior/'frontier.json')['paths']}
    before, now = _principal(prior), _principal(root)
    demand(set(before) == set(now) and all(
        now[h]['black'] == z['black'] and now[h]['order'] == z['order']
        and (not z['solved'] or now[h]['solved']) for h, z in before.items()),
        'v54 opening strategy drift')

    def bound(path):
        doc = _read(path)
        demand(doc['profile'] == profile.hex() and doc['base'] == meta['previous'],
               'unbound v54 record')
        return doc

    joint = bound(base/'joint.json')
    labels = meta['labels']
    demand(joint['labels'] == ['joint-issued'] and labels[:1] == joint['labels'],
           'missing joint batch')
    if len(labels) > 1:
        n = len(labels)-2
        expected = ['focus-work'+str(i) for i in range(n)] + ['focus-issued'+str(n)]
        demand(labels[1:] == expected, 'unexpected focus sequence')
        if (base/'focus.json').exists():
            demand(bound(base/'focus.json')['labels'] == expected, 'focus snapshot changed')

    def tasks(folder):
        plan, summary = _read(folder/'plan.json'), _read(folder/'summary.json')
        demand(plan['profile'] == profile.hex() and summary['complete'] is True and
               len(plan['tasks']) == len(set(map(key51, plan['tasks']))), 'v54 plan')
        counts = Counter()
        for h in plan['tasks']:
            p = bytes.fromhex(h)
            x = _blob(folder/(p.hex()+'.json.gz'))
            demand(p.hex() == h == x['path'] and x['profile'] == profile.hex() and
                   type(x['closed']) is bool, 'v54 identity')
            if x['closed']:
                demand(len(x['proofs']) == 1 and x['proofs'][0]['graph']['path'] == list(p),
                       'v54 solved task root')
            counts.update(tasks=1, solved=int(x['closed']), certificates=len(x['proofs']),
                          queries=x['counts'].get('black', 0),
                          nodes=sum(c['nodes'] for c in x['proofs']))
            yield p, x
        demand(+counts == Counter(summary['stats']), 'v54 totals '+folder.name)

    # The two benchmark arms used independent rank files. Only closed frontier
    # tasks are imported; recheck even losing duplicates under destination ranks.
    sources, chosen = [], {}
    for i, arm in enumerate(('plain', 'guided', 'guided', 'plain')):
        name = 'bench-%d-%s' % (i, arm)
        for p, x in tasks(prior.parent/name):
            k = key(p)
            if k not in previous or not x['closed']:
                continue
            claim = x['proofs'][0]
            demand(p.hex() == previous[k] and proof(claim) == p, 'invalid benchmark source')
            sources.append([name, p.hex(), claim['digest']])
            if k not in chosen or claim['nodes'] < chosen[k][0]:
                chosen[k] = (claim['nodes'], claim['digest'])
    demand(len(sources) == 29 and len(chosen) == 21 and not joint['rejected'] and
           sorted(joint['sources']) == sorted(sources), 'v54 source inventory')

    def coverage(g, p, found):
        seen = set()
        def walk(q, j):
            if j in seen:
                return
            seen.add(j)
            node = g['nodes'][j]
            k = key(q)
            if k in previous:
                found.add(k)
            for w, child in node.get('white', {}).items():
                walk(q + bytes([node['black'], int(w)]), child)
        walk(p, 0)

    issued, resolved, details = {}, set(), {}
    n = 0
    for name in labels:
        found = set()
        for p, x in tasks(base/name):
            n += 1
            prefix(p)
            for i in range(2, len(p), 2):
                a = p[:i+1]
                demand(_in_area(p[i], p[:i]) and _grid(r8[key(a)]) and
                       all(_in_area(w, a) for w in r8[key(a)]), 'v54 task rank area')
            if 'issued' in name:
                demand(x['closed'] and previous.get(key(p)) == p.hex(), 'v54 issued prefix')
            for claim in x['proofs']:
                q = proof(claim)
                demand(q.startswith(p), 'v54 unrelated claim')
                coverage(claim['graph'], q, found)
                if name == 'joint-issued':
                    issued[key(q)] = (claim['nodes'], claim['digest'])
        details[name] = found
        resolved.update(found)
    demand(issued == chosen, 'v54 import differs from minimum-size winning receipts')
    demand(len(resolved) == len(meta['closed']) and
           sorted(previous[k] for k in resolved) == sorted(meta['closed']), 'v54 gain mismatch')
    if (root/'support.json').exists():
        support = bound(root/'support.json')['labels']
        demand(set(support) == set(details) and all(
            sorted(support[k]) == sorted(previous[x] for x in v) for k, v in details.items()),
            'v54 per-label support')
    print('v54 evidence', len(sources), 'benchmark sources', len(issued), 'unique',
          len(labels), 'batches', n, 'tasks', len(resolved), 'new boards', flush=True)
