"""Offline receipt replay and propagation. No external Renju referee is invoked."""
import gzip, hashlib, json, sys
from collections import Counter, defaultdict
from pathlib import Path
from functools import lru_cache
import allh11 as H
from allh11 import ROOT, board, group, require, record, sha

BASE = ROOT/'all-h11'
sys.path[:0] = [str(BASE/'src'), str(ROOT/'base/graph-v43/src')]
import trial57 as T
import closure43 as C
require(sha(Path(T.__file__).read_bytes())=='42497a890df9aa04ab0b4821516ce1f43670ea64d8d0506e3522b1f12382c928'
        and sha(Path(C.__file__).read_bytes())=='6466bd6f3d913e6abd33403b9f7a43869d43d0500868de51e7f66a421fefeaa6',
        'decoder or verifier changed')

# Representatives from h11targets.py. Each must independently arise from the
# judged source as a singleton dependency, including its precise move order.
SINGLE = set(map(bytes.fromhex, [
    '70438e5f7f617e60ac9d628c807d6e5e5dae', '70438e5f7f617e355160ac9d628c807d6e5e5dae',
    '70438e5f7f617e516d273581715e606f', '70438e427e4140356245448c8053',
    '70438e427e41405f8c45449a808f', '70438e237f618d335313039b8f908062',
    '70438e427e44416f6e45469e7d62', '70438e5f7f617e5e628c807d9dac6e605dae']))
IDS = [40212,16188]


def numeric_tree(t):
    # discover emits unresolved White points in ascending board order. The
    # compact JSON serializer recursively sorts object keys lexicographically,
    # changing expanded node numbering. Restore numeric traversal for the
    # archived digest. Never reorder VCF groups or modify a move.
    require(set(t)=={'black','subs','groups'} and H.cell(t['black']), 'branch type')
    require(all(str(int(w))==w and H.cell(int(w)) for w in t['subs']), 'white point')
    return dict(black=t['black'],groups=t['groups'],
                subs={w:numeric_tree(t['subs'][w]) for w in sorted(t['subs'],key=int)})


def audit():
    prior = H.audit()
    nodes, starts, _ = H.source()
    index = H.load_index(BASE,'h11-judge')
    rows = {}
    for i,d in enumerate(index['parts']):
        for row in record(BASE/'h11-judge'/(str(i)+'.gz'),d,True)['rows']:
            rows[row[0]]=row
    old = set(index['solved'])
    sources = defaultdict(list)
    for i in old:
        sources[bytes(sorted(starts[i][::2]))].append(i)

    @lru_cache(None)
    def weight(i):
        return 1+sum(weight(k) for _,k in rows[i][2])

    def compatible(p):
        seen = defaultdict(list)
        for i in sources[bytes(sorted(p[::2]))]:
            d = len(set(starts[i][1::2])-set(p[1::2]))
            b = nodes[i]['black']
            if d<=2 and b not in p:
                seen[b].append((d,weight(i),i))
        return sorted(seen,key=lambda b:(*min(seen[b])[:2],-len(seen[b]),b))[:4]

    def gap_paths(i):
        a = starts[i]+bytes([nodes[i]['black']])
        return [a+bytes([w]) for w in rows[i][3]]

    owners = defaultdict(list)
    needs = {}
    for i in sorted(starts,key=lambda j:-len(starts[j])):
        require(rows[i][4] is None,'unexpected counter')
        keys = set()
        for p in gap_paths(i):
            k = board(p)
            owners[k].append((i,p))
            keys.add(k)
        needs[i] = keys.union(*(needs[c] for _,c in rows[i][2]))
    require({i for i,v in needs.items() if not v}==old and set(owners)==needs[0], 'source closure')
    singleton = {min(owners[next(iter(s))])[1] for s in needs.values() if len(s)==1}
    require(singleton==SINGLE,'wrong rescue singleton targets')
    expected = set()
    for i in IDS:
        require(len(starts[i])==6 and len(rows[i][3])==210 and len(rows[i][2])==8 and
                all(c in old for _,c in rows[i][2]) and not rows[i][1], 'unbound parent')
        expected.update(gap_paths(i))
    require(len(expected)==420,'duplicate spread path')

    def run(name,want):
        folder = BASE/name
        spread = name=='spread'
        plan = record(folder/'plan.json','187738656b47ade5d47c9355ebd0a32abe3d0a8925602245876ed6c56c9924c2' if spread else None)
        summary = record(folder/'summary.json') if (folder/'summary.json').exists() else None
        require(plan['source']==H.SOURCE and plan['ids']==IDS, 'source')
        planned={bytes.fromhex(h) for h in plan['paths']}
        actual={bytes.fromhex(f.stem) for f in folder.glob('*.gz')}
        require(len(planned)==len(plan['paths']) and actual<=planned<=want,'task inventory')
        if name!='extra':
            require(summary is not None and actual==planned==want,'missing task')
        elif summary is not None:
            require(actual==planned,'extra completed summary missing tasks')
        ok,failed = set(),set()
        stats = Counter()
        batch = hashlib.sha256()
        for p in sorted(actual):
            data = (folder/(p.hex()+'.gz')).read_bytes()
            batch.update(data)
            x = json.loads(gzip.decompress(data))
            T.prefix(p,None)
            require(x['path']==list(p) and type(x['done']) is bool and
                    all(type(v) is int and v>=0 for v in x['stats'].values()), 'task identity')
            stats.update(tasks=1,done=int(x['done']),nodes=x.get('count',0))
            stats.update(x['stats'])
            if not x['done']:
                require(not {'tree','digest','count'} & x.keys() and not x['stats'].get('from_tree'), 'false success')
                failed.add(p)
                continue
            doc = T.expand(p,numeric_tree(x['tree']))
            require(C.verify(doc,False)==x['count']==len(doc['nodes']) and
                    sha(C.js(doc))==x['digest'], 'wrong proof count or digest '+p.hex())
            if x['stats'].get('from_tree'):
                require(x['stats']['from_tree']==1 and doc['nodes'][0]['black'] in compatible(p),
                        'unsubstantiated root move hint')
            ok.add(p)
        if spread:
            require(batch.hexdigest()=='4770e8843b84800478028d9243f2a77f7c7059b53bc2e13e6f882cd2e2d50ffb',
                    'spread receipt stream changed')
        if name=='rescue':
            require(batch.hexdigest()=='d9d821e38592e6b94ca30b42d83f70f8808960b5ff7f0657dc577d91fed3e335',
                    'rescue receipt stream changed')
        require((summary is None or +stats==Counter(summary['stats'])) and ok|failed==actual, 'summary mismatch')
        return ok,failed,dict(stats=stats,failed=[group(p) for p in sorted(failed)],
                    unreported=[group(p) for p in sorted(want-actual)],summary_present=summary is not None,
                    unique_tasks=len({board(p) for p in actual}),unique_success=len({board(p) for p in ok}),
                    stream_sha256=batch.hexdigest())

    def coverage(ok):
        solved = {board(p) for p in ok}
        require(solved<=owners.keys(), 'off-frontier success')
        new = {i for i in needs if i not in old and needs[i]<=solved}
        touched = sum(len(owners[k]) for k in solved)
        # Recompute with direct child references. A guessed move never closes an edge.
        closed = set(old)
        for i in sorted(starts,key=lambda j:-len(starts[j])):
            if all(board(q) in solved for q in gap_paths(i)) and all(c in closed for _,c in rows[i][2]):
                closed.add(i)
        require(closed==old|new, 'closure mismatch')
        return dict(paths=len(ok),boards=len(solved),covered_edges=touched,
            remaining_edges=prior['stats']['missing']-touched,remaining_boards=len(owners)-len(solved),
            new_closed=sorted(new),closed=len(closed),root_closed=0 in closed,
            parents=[dict(id=i,path=group(starts[i]),solved=i in closed,
                success_paths=sum(q in ok for q in gap_paths(i)),
                missing=[group(q[-1:]) for q in gap_paths(i) if board(q) not in solved]) for i in IDS])

    ok,failed,spread = run('spread',expected)
    require(len(failed)==14, 'unexpected retry count')
    out = dict(offline_only=True,source=H.CLAIM,spread=spread,after_spread=coverage(ok))
    require(not (BASE/'extra').exists() or (BASE/'rescue').is_dir(),'extra requires rescue')
    if (BASE/'rescue').is_dir():
        recovered,remaining,rescue = run('rescue',failed|SINGLE)
        after = coverage(ok|recovered)
        rescue.update(repaired_spread=len(recovered&failed),solved_singletons=len(recovered&SINGLE),
                      incremental_closed=sorted(set(after['new_closed'])-set(out['after_spread']['new_closed'])))
        out.update(rescue=rescue,combined=after)
        if (BASE/'extra').is_dir():
            require(len(remaining)==2 and remaining<=failed, 'extra source mismatch')
            extra_ok,_,extra = run('extra',remaining)
            combined = coverage(ok|recovered|extra_ok)
            extra['incremental_closed']=sorted(set(combined['new_closed'])-set(after['new_closed']))
            out.update(extra=extra,after_rescue=after,combined=combined)
    return out


if __name__=='__main__':
    print(json.dumps(audit(),sort_keys=True,ensure_ascii=False,indent=2))
