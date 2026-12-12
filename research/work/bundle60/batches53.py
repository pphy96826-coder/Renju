"""Independent v53 batch, alternate-branch, and local geometric evidence replay."""
from collections import Counter
from pathlib import Path
import gzip
import hashlib
import json
import re

from cases52 import (D, Y, current52, latest, folder, group, demand, digest,
                     key, key51, ranks, validate8)


def _read(path):
    return json.loads(path.read_bytes())


def _blob(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def _siblings(x, p):
    """Trace earlier frozen siblings to the precise edges retained in a solved tree."""
    hits = set()
    demand(len(x['sibling']) == x['counts'].get('retained_move', 0), 'sibling event count')
    for e in x['sibling']:
        q = bytes.fromhex(e['parent'])
        w, v = e['donor'], e['target']
        demand(_point(e['move']) and _point(e['b']) and len(e['order']) == 8 and
               _grid(e['order']) and q.startswith(p) and len(q) % 2 == 0 and _grid(q) and
               e['order'].index(w) < e['order'].index(v), 'invalid sibling order')
        if not x['closed']:
            continue
        ns = x['proofs'][0]['graph']['nodes']
        z = ns[0]
        for j in range(len(p), len(q), 2):
            if z.get('black') != q[j] or str(q[j+1]) not in z.get('white', {}):
                z = {}
                break
            z = ns[z['white'][str(q[j+1])]]
        if z.get('black') != e['b'] or z.get('order') != e['order']:
            continue
        before = z['order'][:z['order'].index(v)]
        previous = [i for i in before if ns[z['white'][str(i)]].get('white')]
        if (previous and previous[-1] == w and ns[z['white'][str(v)]].get('white') and
                all(ns[z['white'][str(i)]].get('black') == e['move'] for i in (w,v))):
            hits.add((q, e['b'], w, v, e['move']))
    return hits


def _point(v):
    return type(v) is int and 0 <= v < 225


def _grid(seq):
    return all(map(_point, seq)) and len(set(seq)) == len(seq)


def _in_area(v, p):
    for z in p:
        dx, dy = abs(v % 15 - z % 15), abs(v // 15 - z // 15)
        if max(dx, dy) <= 3 or (max(dx, dy) == 4 and (not dx or not dy or dx == dy)):
            return True
    return False


def _move(node):
    return node['vcf'][0] if 'vcf' in node else node['black']


def _principal(root):
    """Rebuild Black 3 and 5 on the paths actually offered at the eight roots."""
    rows = _read(root/'pressure.json')['rows']
    result = {}
    for row in rows:
        start = bytes.fromhex(row['h'])
        demand(len(start) == 2 and start[0] == 112 and len(row['white4']) == 8,
               'v53 opening')
        for doc in row['white4']:
            p = ' '.join(('H8', row['white'], row['black'], doc['white']))
            demand(p not in result, 'duplicate White 4')
            result[p] = doc
    demand(len(result) == 64, 'incomplete opening report')
    return result


def _geometry(q, hint):
    """Check both colour sets, with edge clipping and the original orientation convention."""
    tr = hint['transform']
    demand(len(tr) == 3 and all(type(v) is int for v in tr), 'non-integral map')
    i, dx, dy = tr
    demand(0 <= i < 8 and (i or dx or dy), 'invalid transformation')
    category = 'reflect' if i >= 4 else ('rotate' if i else 'translate')
    demand(hint['kind'] == category, 'isometry type')
    def transform(v):
        x, y = v % 15, v // 15
        if i >= 4:
            x = 14 - x
        for _ in range(i % 4):
            x, y = 14 - y, x
        x += dx
        y += dy
        demand(0 <= x < 15 and 0 <= y < 15, 'mapped outside the board')
        return x + 15*y
    src = bytes.fromhex(hint['src'])
    demand(len(src) == len(q) and 2 <= len(q) <= 34 and not len(q) % 2 and
           _grid(q) and _grid(src) and q[0] == src[0] == 112, 'map positions')
    demand(all({transform(z) for z in q[k::2]} == set(src[k::2]) for k in (0, 1)),
           'different stone colours or placements')
    b, m = hint['mapped'], hint['original']
    demand(_point(b) and _point(m) and b not in q and m not in src and
           _in_area(b, q) and transform(b) == m, 'mapped Black action')
    return key(src), m


def _active_sources(want):
    """Compare board/action pairs to the serialized v52 roots and explicit boundary witnesses."""
    previous = current52()
    todo = set(want)
    carry = set(_read(previous/'delta.json')['reused'])
    def scan(g):
        seen = set()
        def walk(p, j):
            if j in seen or not todo:
                return
            seen.add(j)
            node = g['nodes'][j]
            todo.discard((key(p), _move(node)))
            for w, child in node.get('white', {}).items():
                walk(p + bytes([node['black'], int(w)]), child)
        walk(bytes(g['path']), 0)
    edge = _read(previous/'edges.json')['boundary']
    for item in _blob(previous/edge['file']):
        scan(item['graph'])
    stores = [previous, latest(), folder()]
    stores += [D/'width8'/s for s in ('fold4', 'fold3', 'fold2', 'fold1', 'base')]
    for store in stores:
        for part in _read(store/'index.json')['parts']:
            if not todo:
                return todo
            for item in _blob(store/part['file']):
                if store == previous or item['digest'] in carry:
                    scan(item['graph'])
    return todo


def _replay_task(task, exact, check_prefix):
    """Replay every recorded coordinate transformation, including failed attempts."""
    p = bytes.fromhex(task['path'])
    demand(task['root'] == exact[p.hex()] and task['root'], 'different root proposals')
    sources = set()
    for hint in task['root']:
        sources.add(_geometry(p, hint))
    actions = set()
    for h, tips in task['aligned'].items():
        q = bytes.fromhex(h)
        demand(q.startswith(p) and tips, 'off-path transformation')
        check_prefix(q)
        for tip in tips:
            node = (key(q), tip['mapped'])
            demand(node not in actions, 'repeated mapped action')
            actions.add(node)
            sources.add(_geometry(q, tip))
    demand(task['aligned'].get(p.hex(), []) == task['root'][:len(task['aligned'].get(p.hex(), []))],
           'unrecorded root transform')
    demand(len(actions) == task['counts'].get('aligned', 0), 'map counter')
    if task['closed']:
        winner = _move(task['proofs'][0]['graph']['nodes'][0])
        demand((key(p), winner) in actions, 'unbound mapped proof')
    return sources, len(actions)


def _canonical(name):
    """Only known relative solver directories may supply batch records."""
    bits = Path(name).parts
    if len(bits) == 1:
        tag, leaf = 'v53', bits[0]
    else:
        demand(len(bits) == 3 and bits[0] == '..' and bits[1] in ('solver-v52', 'solver-v53'),
               'unexpected batch directory')
        tag, leaf = bits[1][7:], bits[-1]
    demand(re.fullmatch(r'[A-Za-z0-9_-]+', leaf), 'invalid batch identifier')
    return tag, leaf


def _alternates(base, principal, r8, verify, check_prefix, V, ref, pins):
    rows = _read(base/'alternates.json')
    demand(isinstance(rows, list), 'alternates format')
    strategies = set()
    total = nodes = 0
    for row in rows:
        demand(len(row['p']) == 4 and _grid(row['p']), 'alternate prefix')
        p, b, ws, solved = bytes(row['p']), row['b'], row['ws'], row['solved']
        check_prefix(p)
        demand(_point(b) and b not in p and _in_area(b, p), 'alternate Black 5')
        a = p + bytes([b])
        demand((key(p), b) not in strategies and group([b]) != principal[group(p)]['black'],
               'duplicate or current Black 5 in alternatives')
        strategies.add((key(p), b))
        demand(len(ws) == 8 and _grid(ws) and all(w not in a and _in_area(w, a) for w in ws)
               and ws == r8[key(a)], 'alternate White 6 order')
        demand(solved and _grid(solved) and set(solved) <= set(ws), 'alternate solved list')
        if V:
            pin = pins.get(V.board(p))
            legal = V.check_action(ref, p, b)
            demand((not pin or pin[0] == b) and V.in_area(b, p) and legal and
                   all(w in legal and V.in_area(w, a) for w in ws), 'illegal alternate strategy')
        rel = row['file']
        demand(re.fullmatch(r'alternate-proofs/[0-9a-f]{64}\.json\.gz', rel),
               'alternate filename')
        path = base/rel
        demand(path.name == digest(path) + '.json.gz', 'alternate file digest')
        claims = _blob(path)
        demand(isinstance(claims, list) and len(claims) == len(solved), 'alternate proof count')
        witnessed = set()
        for claim in claims:
            q = verify(claim)
            demand(q[:-1] == a and q[-1] in solved and q[-1] not in witnessed,
                   'misbound alternate child')
            witnessed.add(q[-1])
            nodes += claim['nodes']
        demand(witnessed == set(solved), 'missing alternate child')
        total += len(witnessed)
    return len(strategies), total, nodes


def evidence53(root, meta, profile, r8, rootproof, V, ref, pins):
    """Recompute positive coverage from each batch. Auxiliary records never count as extra gains."""
    base = root.parent
    previous = current52()
    demand(meta['previous'] == digest(previous/'delta.json') and meta['profile'] == profile.hex(),
           'wrong v53 predecessor')
    initial = {key51(h) for h in _read(previous/'frontier.json')['paths']}
    labels = meta['labels']
    wanted = {_canonical(n) for n in labels}
    demand(len(wanted) == len(labels) and all(t == 'v53' for t, _ in wanted), 'batch aliases')
    prior = _principal(previous)
    primary = _principal(root)
    demand(set(prior) == set(primary), 'changed White 4 scope')
    starts = {bytes.fromhex(r['h']) for r in _read(previous/'pressure.json')['rows']}
    edges = {}
    for e in _read(root/'edges.json')['open']:
        p = bytes.fromhex(e['path'])
        if len(p) == 4:
            edges[group(p)] = e
    coords = {group([w]): w for w in range(225)}
    for s, row in primary.items():
        p = bytes(coords[m] for m in s.split())
        a = p + bytes([coords[row['black']]])
        demand(row['order'] == group(r8[key(a)]) and row['solved'] == (s not in edges),
               'incorrect main White 6 order')
        if s in edges:
            e = edges[s]
            demand(e['b'] == a[-1] and e['order'] == r8[key(a)] and
                   group(e['need']) == row['missing'], 'incorrect current Black 5')
        else:
            demand(not row['missing'] and row['pending'] == 0, 'incomplete current White 4')
    checked = set()
    def prefix(p):
        demand(p[:2] in starts and len(p) <= 34 and len(p) % 2 == 0 and _grid(p),
               'invalid v53 reply prefix')
        for i in range(2, len(p), 2):
            a = p[:i+1]
            w = p[i+1]
            demand(w in r8[key(a)], 'unfrozen White prefix')
            if a in checked:
                continue
            b, old = a[-1], a[:-1]
            demand(_in_area(b, old) and all(_in_area(v, a) for v in r8[key(a)]),
                   'out-of-zone prefix')
            if V:
                pin = pins.get(V.board(old))
                legal = V.check_action(ref, old, b)
                demand((not pin or b == pin[0]) and V.in_area(b, old) and legal and
                       all(v in legal and V.in_area(v, a) for v in r8[key(a)]),
                       'illegal v53 prefix')
            checked.add(a)

    def verify(x):
        g = x['graph']
        p = bytes(g['path'])
        prefix(p)
        order = ranks(g)
        demand(all(r8[(p[:2].hex(), k)] == ws for k, ws in order.items()),
               'unfrozen v53 graph')
        demand(type(x['nodes']) is int and x['nodes'] == len(g['nodes']) and
               validate8(g, order, profile, 35).hex() == x['digest'], 'v53 graph digest')
        if V:
            demand(V.verify_phase(ref, g, p, 8, order, pins, max_ply=35) == x['nodes'],
                   'v53 task referee')
        return p

    def coverage(g, p, found):
        seen = set()
        def walk(q, j):
            if j in seen:
                return
            seen.add(j)
            n = g['nodes'][j]
            k = key(q)
            if k in initial:
                found.add(k)
            for w, child in n.get('white', {}).items():
                walk(q + bytes([n['black'], int(w)]), child)
        walk(p, 0)

    proven = {}
    switches = {}
    batches = set(wanted)
    for name in meta.get('stage') or []:
        tag, leaf = _canonical(name)
        demand(tag == 'v53', 'unexpected release stage')
        where = base/leaf
        ix = _read(where/'index.json')
        blob = (where/'proved.json.gz').read_bytes()
        demand(ix['profile'] == profile.hex() and hashlib.sha256(blob).hexdigest() == ix['hash'],
               'v53 stage digest')
        claims = json.loads(gzip.decompress(blob))
        seen = set()
        for x in claims:
            p = verify(x)
            k = group(p[:4])
            demand(len(p) in (4, 6) and k in primary and group(p) not in seen and
                   ix['proofs'][group(p)] == x['digest'], 'v53 stage binding')
            seen.add(group(p))
            if len(p) == 4:
                n = x['graph']['nodes'][0]
                demand(not prior[k]['solved'] and primary[k]['solved'] and
                       group([n['black']]) == primary[k]['black'] and
                       group(n['order']) == primary[k]['order'], 'stage strategy')
                demand(p.hex() not in proven, 'duplicate White 4 promotion')
                proven[p.hex()] = x['digest']
                if prior[k]['black'] != primary[k]['black']:
                    switches[p.hex()] = dict(old=coords[prior[k]['black']], new=n['black'])
        demand(set(ix['proofs']) == seen and len(claims) == len(seen), 'stage inventory')
        batches.update(map(_canonical, ix['labels']))
    demand(len(proven) == len(meta['attached']) and set(proven) == set(meta['attached']) and
           all(rootproof.get(h) == d for h, d in proven.items()), 'White 4 root digest')
    demand(switches == meta['switches'] and all(
        row['black'] == prior[k]['black'] or bytes(coords[v] for v in k.split()).hex() in switches
        for k, row in primary.items()), 'unexplained Black 5 change')

    exact = _read(base/'exact.json')
    demand(exact['profile'] == profile.hex() and exact['base'] == meta['previous'],
           'unbound v53 map plan')
    batches.add(('v53', 'replay'))
    sources = set()
    resolved = set()
    details = {}
    sibling_pairs, sibling_roots = set(), set()
    maps = total = 0
    for tag, name in sorted(batches):
        where = (base if tag == 'v53' else Y)/name
        plan = _read(where/'plan.json')
        summary = _read(where/'summary.json')
        is_replay = (tag, name) == ('v53', 'replay')
        if is_replay:
            demand(set(plan['tasks']) == set(exact['targets']), 'missing v53 targets')
        demand(plan['profile'] == profile.hex() and summary['complete'] and
               len(plan['tasks']) == len(set(map(key51, plan['tasks']))), 'invalid v53 plan')
        found = set()
        counts = Counter()
        for h in plan['tasks']:
            p = bytes.fromhex(h)
            prefix(p)
            x = _blob(where/(h+'.json.gz'))
            demand(h == p.hex() == x['path'] and x['profile'] == profile.hex() and
                   type(x['closed']) is bool, 'v53 task identity')
            if x['closed']:
                demand(len(x['proofs']) == 1 and x['proofs'][0]['graph']['path'] == list(p),
                       'v53 task root')
            if name == 'quick':
                hits = _siblings(x, p)
                if hits:
                    sibling_roots.add(p)
                    sibling_pairs.update(hits)
            if x['counts'].get('before_engine'):
                demand(x['closed'] and not x['counts'].get('black'), 'premature reuse credit')
            if x['counts'].get('won_strong'):
                ws = r8[key(p[:-1])]
                demand(ws.index(x['counts']['donor']) < ws.index(p[-1]), 'sibling order')
            counts.update(tasks=1, solved=int(x['closed']), certificates=len(x['proofs']),
                          queries=x['counts'].get('black', 0))
            for claim in x['proofs']:
                q = verify(claim)
                demand(q.startswith(p), 'unrelated batch fragment')
                coverage(claim['graph'], q, found)
                counts['nodes'] += claim['nodes']
            if is_replay:
                matched, n = _replay_task(x, exact['targets'], prefix)
                sources.update(matched)
                maps += n
        demand(+counts == Counter(summary['stats']), 'v53 batch totals '+where.name)
        total += counts['tasks']
        if (tag, name) in wanted:
            resolved.update(found)
            details[name] = found
    demand(len(resolved) == len(meta['closed']) and resolved == set(map(key51, meta['closed'])),
           'unbacked v53 gains')
    support = _read(root/'support.json')
    demand(support['base'] == meta['previous'] and support['profile'] == profile.hex() and
           set(details) == set(support['labels']) and all(
           len(row) == len(details[k]) and details[k] == set(map(key51, row))
           for k, row in support['labels'].items()), 'v53 per-label gains')
    strategies, branches, nodes = _alternates(base, primary, r8, verify, prefix, V, ref, pins)
    missing = _active_sources(sources)
    demand(not missing, 'v53 donor moves missing from original sources')
    print('v53 replay', maps, 'transforms', len(sources)-len(missing), '/', len(sources),
          'serialized donors', flush=True)
    print('v53 earlier siblings', len(sibling_pairs), 'retained pairs in', len(sibling_roots), 'full proofs', flush=True)
    print('v53 evidence', len(batches), 'batches', total, 'tasks', len(resolved),
          'new boards', len(proven), 'White 4 strategies', flush=True)
    print('v53 independent alternatives', strategies, 'Black 5 choices', branches,
          'White 6 witnesses', nodes, 'nodes including overlaps', flush=True)


