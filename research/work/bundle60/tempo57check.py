"""Offline replay of the crossed 80-position comparison and 12 local all-empty reply pairs.

The recorded timings and external judge flags are observations. Structural checks,
certificate identities and counts are recomputed without starting a solver.
"""
from collections import Counter
from pathlib import Path
import hashlib
import json
import math
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE if (HERE/'tempo').is_dir() else HERE/'bundle57'
T, V = ROOT/'tempo', ROOT/'v57'
sys.path[:0] = [str(ROOT),str(V/'src'),str(ROOT/'base/graph-v43/src')]
from verify51 import key, key51, ranks, validate8, digest, demand
from batches53 import _read, _blob, _in_area
import trial57
import closure43 as cl

SCOPE = _read(ROOT/'width8/scope.json')
PROFILE = bytes.fromhex(SCOPE['id'])
BASE = digest(ROOT/'v56/result/delta.json')


def valid_time(x):
    return type(x) in (float,int) and math.isfinite(x) and x > 0


def sample80():
    sample = _read(T/'sample.json')
    joint = _read(V/'joint.json')
    demand(sample['base']==BASE==joint['base'] and sample['profile']==joint['profile']==PROFILE.hex()
           and digest(V/'joint.json')==sample['joint'], 'wrong paired cohort lineage')
    demand(digest(T/'sample.json')=='e598291e97f80e26eb269d152e817dd767f728b85eebef87ac41863217b5758f',
           'changed fixed 80-case sample')
    rank = {h:i for g in _read(ROOT/'v56/result/next.json')['groups']
            for h,i in zip(g['paths'],g['indices'])}
    halves = sample['parts']
    demand(list(map(len,halves))==[40,40], 'cohort split')
    rows = [x for pair in zip(*halves) for x in pair]
    demand(len(set(key51(h) for h,_ in rows))==80 and
           rows==sorted(rows,key=lambda z:hashlib.sha256(b'tempo-58'+bytes.fromhex(z[0])).digest()),
           'cohort duplicate or order')
    for h,p in rows:
        q = bytes.fromhex(h)
        demand(4<=rank[p]<8 and h in joint['todo'][p] and len(q)<=28 and len(q)%2==0 and
               len(set(q))==len(q) and max(q)<225, 'not a residual weak-reply task')
    return [[h for h,_ in half] for half in halves]


def rebind(g, frozen):
    """A reordered reply set is safe only when every original child is present."""
    seen=set()
    def walk(p,i):
        if i in seen:
            return
        seen.add(i)
        node=g['nodes'][i]
        if 'white' not in node:
            return
        a = p+bytes([node['black']])
        order = frozen[key(a)]
        demand(set(node['order'])==set(order), 'missing witness after rank overlay')
        node['order']=order
        for w in order:
            walk(a+bytes([w]),node['white'][str(w)])
    walk(bytes(g['path']),0)
    return validate8(g,ranks(g),PROFILE,35).hex()


def arm(folder, frozen, expected=None):
    plan, summary = _read(folder/'plan.json'), _read(folder/'summary.json')
    tasks = plan['tasks']
    demand(plan['profile']==PROFILE.hex() and summary['complete'] is True and
           len(tasks)==len(set(map(key51,tasks))) and
           {p.name for p in folder.glob('*.json.gz')}=={h+'.json.gz' for h in tasks},
           'incomplete pack '+folder.name)
    if expected is not None:
        demand(tasks==expected and (plan['workers'],plan['secs'],plan['ms'])==(10,5,450)
               and valid_time(summary['seconds']), 'pair budget or cases')
    stats, used, accepted, changed = Counter(), Counter(), {}, {}
    measures = Counter()
    for h in tasks:
        p=bytes.fromhex(h)
        x=_blob(folder/(p.hex()+'.json.gz'))
        demand(x['profile']==PROFILE.hex() and x['path']==h==p.hex() and
               type(x['closed']) is bool,'wrong receipt')
        if x['closed']:
            demand(len(x['proofs'])==1 and x['proofs'][0]['graph']['path']==list(p),'closed root')
        c=x['counts']
        stats.update(tasks=1,solved=int(x['closed']),queries=c.get('black',0),
                     certificates=len(x['proofs']))
        measures.update(query_ms=c.get('query_ms',0),tape_offer=c.get('tape_offer',0))
        for cert in x['proofs']:
            g=cert['graph']
            q=bytes(g['path'])
            reg=ranks(g)
            old=cert['digest']
            demand(q.startswith(p) and (x['closed'] or len(q)>len(p)) and
                   cert['nodes']==len(g['nodes']) and validate8(g,reg,PROFILE,35).hex()==old,
                   'invalid raw proof '+folder.name)
            stats['nodes']+=cert['nodes']
            mismatch=False
            for a,ws in reg.items():
                if frozen.setdefault((h[:4],a),ws)!=ws:
                    mismatch=True
            if mismatch:
                used['rebind']+=1
                changed[old]=rebind(g,frozen)
            used['used']+=1
            if x['closed']:
                accepted[h]=old
        for z in x['gaps']:
            a=bytes.fromhex(z['a'])
            ws=z['ws']
            demand(a.startswith(p) and len(ws)==len(set(ws))==8 and
                   [w for w in ws if w in z['miss']]==z['miss'], 'residual rank')
            frozen.setdefault(key(a),ws)
    demand(+stats==Counter(summary['stats']),'pack accounting '+folder.name)
    measures.update(stats)
    if expected is not None:
        measures['seconds']=summary['seconds']
    return dict(accepted=accepted,changed=changed,counters=dict(used)),measures


def paired():
    halves=sample80()
    rebound=_read(T/'rebound.json')
    demand(rebound['base']==digest(V/'result/delta.json')==_read(V/'current.json')['sha256']
           and rebound['profile']==PROFILE.hex(), 'rebound lineage')
    fill=_read(V/'fill.json')
    demand(fill['base']==BASE and fill['profile']==PROFILE.hex(), 'other experiment lineage')
    other=['mapped-replay']+['fill-work'+str(i) for i in range(5)]+['fill-issued5']
    demand(fill['inputs']+fill['labels']==other, 'unexpected mapped source')
    frozen={key51(h):ws for h,ws,_ in _read(V/'result/extra.json')}
    reconstructed={}
    totals={'Shared':Counter(),'Tape':Counter()}
    solved={k:set() for k in totals}
    # Overlay precedence differs from trial execution order (Shared,Tape,Tape,Shared).
    for j in (0,3,1,2):
        name='pair-'+str(j)
        record,metrics=arm(T/name,frozen,halves[j//2])
        reconstructed[name]=record
        method='Shared' if j in (0,3) else 'Tape'
        demand(not (method=='Shared' and metrics['tape_offer']), 'hint in baseline arm')
        totals[method].update(metrics)
        solved[method].update(record['accepted'])
    for name in other:
        reconstructed[name],_=arm(V/name,frozen)
    demand(reconstructed==rebound['arms'], 'rebound acceptance, digest or counters changed')
    summary=Counter()
    for row in reconstructed.values():
        summary.update(row['counters'])
        summary['accepted_records']+=len(row['accepted'])
    print('rebound',len(reconstructed),'packs',dict(summary))
    for method,x in totals.items():
        demand(len(solved[method])==x['solved'] and x['tasks']==80,'paired totals')
        print('tempo',method,dict(x))
    a,b=solved.values()
    print('paired results',dict(both=len(a&b),Shared_only=len(a-b),Tape_only=len(b-a),
                                neither=80-len(a|b)))


def all12():
    source=V/'src/sample57.json'
    data=_read(source)
    folder=V/'all12'
    result=_read(folder/'results.json')
    spec=SCOPE['spec']
    demand(result['sample']==digest(source) and result['base']==data['base']==BASE and
           data['profile']==PROFILE.hex() and data['closure']==digest(Path(cl.__file__)) and
           data['driver']==spec['verifier'] and data['referee']==spec['scope']['referee'],
           'all12 source identity')
    rows=result['rows']
    demand(len(rows)==24 and len(data['sample'])==12 and
           len({key(bytes(x['p'])) for x in data['sample']})==12, 'all12 case count')
    aggregate={'point':Counter(),'mask':Counter()}
    for i,item in enumerate(data['sample']):
        p=bytes(item['p'])
        trial57.prefix(p,None)
        skeleton,base_counts,residual=trial57.encode(item,'mask',None)
        order=('point','mask') if i%2==0 else ('mask','point')
        previous=None
        for row,mode in zip(rows[2*i:2*i+2],order):
            demand((row['id'],row['mode'],row['kind'],row['path'])==
                   (i,mode,item['kind'],cl.group(p)) and row['path']==item['path'] and
                   row['verified'] is True and not row['gaps'] and valid_time(row['build_s'])
                   and valid_time(row['verify_s']), 'paired trial metadata')
            compact=_blob(folder/f'{i}-{mode}.json.gz')
            demand(compact['cap']==35 and compact['path']==list(p) and
                   len(cl.js(compact))==row['compact_bytes'],'wrong compact certificate')
            # Compact JSON sorts object keys as strings. The original encoder
            # walks bit positions numerically, which fixes expanded node IDs.
            def restore_order(n):
                n['subs']=dict(sorted(n['subs'].items(),key=lambda item:int(item[0])))
                for child in n['subs'].values():
                    restore_order(child)
            restore_order(compact['tree'])
            doc=trial57.expand(p,compact['tree'])
            raw=cl.js(doc)
            demand(cl.verify(doc,False)==len(doc['nodes'])==row['nodes'] and
                   len(raw)==row['expanded_bytes'] and hashlib.sha256(raw).hexdigest()==row['digest'],
                   'expanded proof mismatch')
            demand(previous is None or raw==previous,'different expanded strategies')
            previous=raw
            observed=Counter()
            def inspect(q,node,seed):
                demand(node['black']==seed['black'] and set(node['subs'])==set(seed['subs']),
                       'sample branch changed')
                a=q+bytes([node['black']])
                groups={tuple(line):int(h,16) for line,h in node['groups']}
                demand(len(groups)==len(node['groups']) and all(
                    groups.get(tuple(line),0)&int(h,16)==int(h,16) for line,h in seed['groups']),
                    'altered source witness')
                observed.update(branches=1,groups=len(groups),white=225-len(a),
                                outside=sum(not _in_area(w,a) for w in set(range(225))-set(a)))
                for w,child in node['subs'].items():
                    inspect(a+bytes([int(w)]),child,seed['subs'][w])
            inspect(p,compact['tree'],skeleton)
            observed['native_queries']=len(residual)
            observed['point_queries']=len(residual) if mode=='mask' else row['nodes']-observed['branches']
            demand(observed['white']==base_counts['white'] and
                   +observed==Counter(row['counts']),'query or node totals')
            aggregate[mode].update(observed)
            aggregate[mode].update(cases=1,nodes=row['nodes'],build_s=row['build_s'],verify_s=row['verify_s'])
    for mode,x in aggregate.items():
        x['total_s']=x['build_s']+x['verify_s']
        x['total_queries']=x['point_queries']+x['native_queries']
        print('all12',mode,dict(x))
    print('12/12 expanded documents identical, structural replay only')


if __name__=='__main__':
    paired()
    all12()
