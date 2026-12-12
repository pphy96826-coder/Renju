"""Reconstruct v62 gains and the rank-indexed search queue from independent records."""
from collections import Counter, defaultdict
from math import isfinite

from batches53 import _read, _blob, _grid, _principal
from verify62 import key, key51, demand, digest, ranks
from batches60 import _batch, _coverage, _reconstruct, _retained
from width49 import A


def next62(root, profile, r8, order, gaps, frontier):
    """Reconstruct canonical missing edges, frozen ranks and the full dependency closure."""
    nxt = _read(root/'next.json')
    demand(nxt['profile'] == profile.hex(), 'v62 queue profile')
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
           'v62 canonical frontier')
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
    demand(len(rows) == len(grouped), 'v62 group count')
    selected = set()
    strata = Counter()
    for row in rows:
        demand(row['paths'], 'empty v62 group')
        first = bytes.fromhex(row['paths'][0])
        k = key(first[:-1])
        demand(k in grouped and k not in selected, 'duplicate or unknown v62 group')
        selected.add(k)
        ranks = r8[k]
        paths = sorted(grouped[k], key=lambda p:ranks.index(p[-1]))
        indices = [ranks.index(p[-1]) for p in paths]
        prefix = [order.index(first[1])]
        prefix.extend(r8[key(first[:j])].index(first[j]) for j in range(3, len(first)-1, 2))
        demand(row['paths'] == [p.hex() for p in paths] and row['depth'] == len(first) and
               row['indices'] == indices and row['prefix'] == prefix and
               all(type(v) is int for v in row['indices'] + row['prefix']),
               'v62 wrong representative, order or rank')
        gained = closure(paths)
        demand(row['links'] == sum(len(uses[key(p)]) for p in paths) and
               row['gain'] == len(gained) and
               row['single'] == [len(closure([p])) for p in paths] and
               row['earliest'] == min((len(bytes.fromhex(gaps[x]['path'])) for x in gained),
                                      default=len(first)), 'v62 dependency counts')
        strata.update(indices)
    demand(selected == set(grouped) and sum(strata.values()) == len(frontier), 'v62 queue coverage')
    print('v62 frontier by rank', [strata[i] for i in range(8)], len(rows), 'groups', flush=True)


BASE = '0ad74beb6a3ad21f6632289266568986dc981997130ae8a7deaee09367ea1c09'
FRONT = '787e233daafe3870809f360100c651d93540e1ef050fca739fa7ba34af460a59'


def baseline(version):
    if version==62:
        return BASE,FRONT
    if version==61:
        from bridge61 import BASE as b, FRONT as f
    elif version==60:
        from batches60 import BASE as b, FRONT as f
    else:
        raise ValueError('unsupported replay baseline')
    return b,f


def _orders(prior,previous,extra,issued,r8,strict):
    required={}
    for h,claim in issued.items():
        for pos,ws in ranks(claim['graph']).items():
            k=(h[:4],pos)
            demand(required.setdefault(k,ws)==ws==r8[k], 'conflicting order in issued proofs')
    old={h:(ws,origin) for h,ws,origin in _read(prior/'extra.json')}
    added={}
    for h,ws,origin in extra:
        if h in old:
            demand(old.pop(h)==(ws,origin), 'changed prior order, path or origin')
        else:
            k=key51(h)
            demand(k not in added and k not in previous and r8[k]==ws, 'duplicate appended order')
            added[k]=ws
    needed={k:ws for k,ws in required.items() if k not in previous}
    demand(not old and set(r8)==previous|added.keys() and
           all(added.get(k)==ws for k,ws in needed.items()), 'missing or changed earlier orders')
    if strict:
        demand(added==needed, 'order extension not justified by any issued witness')
    return len(required),len(needed),len(added)


def _collect(x,profile,openings,tracked):
    """Bind each selected board to the full subtree's digest, including forced and terminal leaves."""
    g=x['graph']
    memo={}
    def walk(p,i):
        if i in memo:
            return memo[i]
        k=key(p)
        z=g['nodes'][i]
        data=z
        if k in openings:
            prior=openings[k]
            demand(z.get('black')==prior['b'] and z.get('order')==prior['order'],
                   'changed Black action or order on an existing parent')
        if 'white' in z:
            b=z['black']
            data=dict(black=b,order=z['order'],children={
                str(w):walk(p+bytes([b,w]),z['white'][str(w)]) for w in z['order']})
        stamp=A.digest(profile+A.pos(p)+A.js(data)).hex()
        if k in tracked:
            tracked[k].add(stamp)
        memo[i]=stamp
        return stamp
    demand(walk(bytes(g['path']),0)==x['digest'] and len(memo)==x['nodes'],
           'receipt identity differs after exact attachment traversal')


def _links(prior,root,profile,resolved,issued):
    pending={key51(r['path']):r for r in _read(prior/'edges.json')['open']}
    selected={key51(h):set() for h in resolved}
    for x in issued.values():
        _collect(x,profile,pending,selected)
    demand(all(selected.values()), 'no witness for an alleged closure')
    old=_read(prior/'edges.json')['boundary']
    new=_read(root/'edges.json')['boundary']
    kept=set(_read(root/'retained.json')['reused'])
    dropped={key(bytes(x['graph']['path'])):x['digest'] for x in _blob(prior/old['file'])
             if bytes(x['graph']['path']).hex() not in kept}
    published={k:set() for k in selected.keys()|dropped.keys()}
    index=_read(root/'index.json')
    for part in index['parts']:
        for x in _blob(root/part['file']):
            _collect(x,profile,pending,published)
    inside={k for k,v in selected.items() if v&published[k]}
    for x in _blob(root/new['file']):
        h=bytes(x['graph']['path']).hex()
        if h not in kept:
            _collect(x,profile,pending,published)
    demand(all(published[k]&s for k,s in selected.items()), 'missing or substituted new witness')
    demand(all(x['digest'] in published[key51(h)] for h,x in issued.items()),
           'issued proof not attached verbatim')
    demand(all(published[k] for k in dropped), 'lost old boundary position')
    promoted=sum(v in published[k] for k,v in dropped.items())
    return dict(under_parents=len(inside),boundary_only=len(selected)-len(inside),
                retained=len(kept),promoted=promoted,changed_prior=len(dropped)-promoted)


def _source(base,meta,profile,previous,issued,resolved,prefix,version):
    joint=_read(base/'joint.json')
    b,_=baseline(version)
    demand(joint['base']==meta['previous']==b and joint['profile']==profile.hex()
           and joint['labels']==meta['labels']==['joint-issued'], 'wrong source or label')
    demand(_read(base/'result/support.json')==dict(profile=profile.hex(),base=b,
           labels={'joint-issued':resolved}), 'wrong release support')
    if version==62:
        demand(all(k in joint for k in ('inputs','summary','todo')), 'missing v62 search metadata')
        names=joint['inputs']
        stats=joint['summary']
        demand(isinstance(names,list) and names==['pair-0']+[
                   f'wave-{i}' for i in range(len(names)-1)] and
               isinstance(stats,list) and len(stats)==len(names), 'mismatched work summaries')
        for name,summary in zip(names,stats):
            demand(isinstance(summary,dict) and isfinite(summary['seconds']) and summary['seconds']>=0
                   and all(type(v) is int and v>=0 for k,v in summary.items() if k!='seconds')
                   and summary.get('solved',0)<=summary['tasks'], 'invalid work counters')
            path=base/name/'summary.json'
            if path.exists():
                raw=_read(path)
                demand(raw['complete'] is True and summary==dict(raw['stats'],seconds=raw['seconds']),
                       'search summary mismatch')

    if 'todo' in joint:
        demand(len(joint['todo'])==len(previous)-len(resolved) and
               set(map(key51,joint['todo']))==set(previous)-set(map(key51,resolved)),
               'missing or extra continuations')
        for h,qs in joint['todo'].items():
            p=bytes.fromhex(h)
            demand(previous.get(key(p))==h and qs and len(qs)==len(set(map(key51,qs))),
                   'duplicate or noncanonical continuation')
            for tail in qs:
                q=bytes.fromhex(tail)
                # Work estimates may still use experimental orders; no
                # continuation ticket is admitted as a subtree or root.
                if version<62:
                    prefix(q)
                demand(_grid(q) and len(q)%2==0 and len(q)<=34 and q[:2]==p[:2] and
                       set(p[::2])<=set(q[::2]) and set(p[1::2])<=set(q[1::2]),
                       'unrelated continuation')
    if 'digests' in joint:
        demand(joint['digests']=={h:x['digest'] for h,x in issued.items()},'changed joint digest')


def evidence62(root,meta,profile,r8,proof,prefix,previous_rank_keys,extra,version=62):
    base=root.parent
    prior=base.parent/f'v{version-1}/result'
    b,f=baseline(version)
    demand(root==base.parent/f'v{version}/result' and digest(prior/'delta.json')==meta['previous']==b
           and digest(prior/'frontier.json')==f, 'wrong predecessor or frontier')
    previous={key51(h):h for h in _read(prior/'frontier.json')['paths']}
    before=_read(prior/'delta.json')
    issued,_=_batch(base/'joint-issued',profile,r8,prefix,proof,previous)
    resolved=_coverage(issued,previous)
    demand(issued and meta['closed']==resolved and
           len(previous)==before['missing']==meta['missing']+len(resolved), 'unjustified frontier delta')
    _source(base,meta,profile,previous,issued,resolved,prefix,version)
    t,n,a=_orders(prior,previous_rank_keys,extra,issued,r8,strict=version>=61)
    gained=_reconstruct(prior,root,resolved)
    demand(gained==before['open']-meta['open']==meta['parents']-before['parents'] and
           set(before['all4'])<=set(meta['all4']), 'wrong parent or White 4 delta')
    old=_principal(prior)
    new=_principal(root)
    demand(set(old)==set(new) and all(new[h]['black']==z['black'] and new[h]['order']==z['order']
           and (not z['solved'] or new[h]['solved']) for h,z in old.items()),'opening strategy changed')
    _retained(prior,root)
    links=_links(prior,root,profile,resolved,issued)
    counts=Counter(r8[key51(h[:-2])].index(int(h[-2:],16)) for h in resolved)
    print(f'v{version} direct proofs',len(issued),'nodes',sum(x['nodes'] for x in issued.values()),
          'distinct closed', len(resolved),'by rank',[counts[i] for i in range(8)],
          'orders used/new/appended',t,n,a,'attachments',links,'parents closed',gained,
          'pending',before['missing'],'->',meta['missing'],flush=True)
