"""Reconstruct v61 gains and the rank-indexed search queue from independent records."""
from collections import Counter, defaultdict
import hashlib
import json

from batches53 import _read, _blob, _grid, _in_area, _principal
from verify51_ext import key, key51, demand, digest, ranks, group
from batches60 import _batch, _coverage, _reconstruct, _retained, BASE as PRE_TRIAL


def next61(root, profile, r8, order, gaps, frontier):
    """Reconstruct canonical missing edges, frozen ranks and the full dependency closure."""
    nxt = _read(root/'next.json')
    demand(nxt['profile'] == profile.hex(), 'v61 queue profile')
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
           'v61 canonical frontier')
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
    demand(len(rows) == len(grouped), 'v61 group count')
    selected = set()
    strata = Counter()
    for row in rows:
        demand(row['paths'], 'empty v61 group')
        first = bytes.fromhex(row['paths'][0])
        k = key(first[:-1])
        demand(k in grouped and k not in selected, 'duplicate or unknown v61 group')
        selected.add(k)
        ranks = r8[k]
        paths = sorted(grouped[k], key=lambda p:ranks.index(p[-1]))
        indices = [ranks.index(p[-1]) for p in paths]
        prefix = [order.index(first[1])]
        prefix.extend(r8[key(first[:j])].index(first[j]) for j in range(3, len(first)-1, 2))
        demand(row['paths'] == [p.hex() for p in paths] and row['depth'] == len(first) and
               row['indices'] == indices and row['prefix'] == prefix and
               all(type(v) is int for v in row['indices'] + row['prefix']),
               'v61 wrong representative, order or rank')
        gained = closure(paths)
        demand(row['links'] == sum(len(uses[key(p)]) for p in paths) and
               row['gain'] == len(gained) and
               row['single'] == [len(closure([p])) for p in paths] and
               row['earliest'] == min((len(bytes.fromhex(gaps[x]['path'])) for x in gained),
                                      default=len(first)), 'v61 dependency counts')
        strata.update(indices)
    demand(selected == set(grouped) and sum(strata.values()) == len(frontier), 'v61 queue coverage')
    print('v61 frontier by rank', [strata[i] for i in range(8)], len(rows), 'groups', flush=True)


BASE = 'd80e536dc56fe69978175a5858392a80957e709bc9799662d5a63c605272f6d9'
FRONT = 'a8325c1548ae7a2d6a6523df7d586a64f2aefcb8ecf19f89ea0d9c3e28112d4b'
TARGET = '70607e627d716e5f616f8f5d'
SOURCE = '70dbebdd1a03f9478b86780fccfd6f12cb222f9e1676057c9ea5a82291da1bcb'
RECEIPT = '3d3374e8f73a22500905adc9dc72e3043cc51a7132e22999db32351651ce537d'


def _inclusion(bench,claim,proof):
    from fuzzycheck60 import _stamps
    top=_read(bench/'top-3.json')
    demand(top['base']==PRE_TRIAL and top['closed'][TARGET]==dict(
        origin=TARGET,retained=[SOURCE],proof=claim), 'v61 wrong promoted record')
    rows=_blob(bench/'trial-3'/(TARGET+'.json.gz'))
    demand(rows['path']==TARGET and not rows['closed'] and len(rows['proofs'])==1,
           'v61 wrong transfer record')
    source=rows['proofs'][0]
    q=proof(source)
    p=bytes.fromhex(TARGET)
    demand(source['nodes']==25 and source['digest']==SOURCE and q.startswith(p)
           and len(q)>len(p) and SOURCE in _stamps(claim)['branches'], 'v61 absent transfer')
    nodes=claim['graph']['nodes']
    j=0
    for depth in range(len(p),len(q),2):
        z=nodes[j]
        w=str(q[depth+1])
        demand(z.get('black')==q[depth] and w in z.get('white',{}), 'v61 broken transfer path')
        j=z['white'][w]
    demand(nodes[j].get('order')==source['graph']['nodes'][0].get('order'),
           'v61 source order changed')


def _orders(prior, previous, extra, claim, r8):
    """Every new order must be used by the new witness. Preserve all prior rows verbatim."""
    required={(TARGET[:4],k):ws for k,ws in ranks(claim['graph']).items()}
    old={h:(ws,method) for h,ws,method in _read(prior/'extra.json')}
    added={}
    for h,ws,method in extra:
        if h in old:
            demand(old.pop(h)==(ws,method),'v61 changed earlier ranking')
        else:
            k=key51(h)
            demand(k not in added and k not in previous and r8[k]==ws, 'v61 redundant order')
            added[k]=ws
    demand(not old and added=={k:ws for k,ws in required.items() if k not in previous}
           and set(r8)==previous|set(added), 'v61 missing or unrelated added orders')
    return len(added)


def evidence61(root,meta,profile,r8,proof,prefix,previous_rank_keys,extra):
    base=root.parent
    prior=base.parent/'v60/result'
    demand(digest(prior/'delta.json')==meta['previous']==BASE and
           digest(prior/'frontier.json')==FRONT, 'v61 wrong predecessor')
    previous={key51(h):h for h in _read(prior/'frontier.json')['paths']}
    p=bytes.fromhex(TARGET)
    demand(previous.get(key(p))==TARGET and r8[key(p[:-1])][7]==p[-1], 'v61 wrong target rank')
    baseline=_read(prior/'delta.json')
    demand(meta['labels']==['joint-issued'] and meta['closed']==[TARGET] and meta['new']==0
           and meta['missing']==baseline['missing']-1 and
           all(meta[k]==baseline[k] for k in ['parents','open','roots','all4']),
           'v61 unexpected release changes')
    todo=_read(prior.parent/'joint.json')['todo']
    demand(set(todo)==set(previous.values()), 'v61 starting continuations')
    todo.pop(TARGET)
    demand(_read(base/'joint.json')==dict(base=BASE,profile=profile.hex(),labels=meta['labels'],
           source=SOURCE,target=TARGET,digest=RECEIPT,todo=todo), 'v61 altered provenance or continuation')
    demand(_read(root/'support.json')==dict(profile=profile.hex(),base=BASE,
           labels={'joint-issued':[TARGET]}), 'v61 unbound support')
    issued,_=_batch(base/'joint-issued',profile,r8,prefix,proof,previous)
    demand(set(issued)=={TARGET} and _coverage(issued,previous)==[TARGET], 'v61 wrong proof support')
    claim=issued[TARGET]
    demand(claim['digest']==RECEIPT and claim['nodes']==2620, 'v61 wrong witness')
    _inclusion(base.parent/'bench60',claim,proof)
    added=_orders(prior,previous_rank_keys,extra,claim,r8)
    demand(_reconstruct(prior,root,[TARGET])==0, 'v61 false parent closure')
    _retained(prior,root)
    old=_read(prior/'edges.json')['boundary']
    new=_read(root/'edges.json')['boundary']
    kept=_read(root/'retained.json')
    demand(len(kept['reused'])==old['count'] and kept['replayed']==1
           and old['count']+1==new['count'] and old['nodes']+claim['nodes']==new['nodes']
           and [c for c in _blob(root/new['file']) if c['graph']['path']==list(p)]==[claim],
           'v61 boundary not exactly the old boundary plus the issued witness')
    now=_read(root/'frontier.json')['paths']
    demand(set(map(key51,now))==set(previous)-{key(p)}, 'v61 displaced frontier')
    left=next(row['need'] for row in _read(root/'edges.json')['open'] if row['path']==TARGET[:-4])
    print('v61 adopted',group(p),'rank 8, Black',group([claim['graph']['nodes'][0]['black']]),
          claim['nodes'],'nodes,',added,'new frozen orders,',old['count'],'prior links retained,',
          len(previous),'->',len(now),'pending, siblings left',group(left),flush=True)
