"""Check the paired experiment against v54, then verify the actual v55 imports on a shared frozen ranking."""
from cases55 import *
from collections import Counter, defaultdict
from batches53 import _blob, _read
B55 = D/'v55'
def main():
    old=current54()
    meta=_read(B55/'split.json')
    sample=_read(B55/'long.json')
    profile=bytes.fromhex(meta['profile'])
    groups=_read(old/'next.json')
    demand(meta['base']==sample['base']==digest(old/'delta.json') and
           sample['profile']==meta['profile']==groups['profile'],'experiment lineage')
    order={p:i+1 for g in groups['groups'] for p,i in zip(g['paths'],g['indices'])}
    demand(len(order)==414 and set(order)==set(_read(old/'frontier.json')['paths']),'cohort')
    a,b=meta['groups']
    demand(len(a)==len(b)==207 and set(a+b)==set(order),'full cohort')
    later=sorted((h for h,i in order.items() if i>=5),key=lambda h:hashlib.sha256(b'v55-long-replies'+bytes.fromhex(h)).digest())[:48]
    demand(later==sample['paths'],'selection changed')
    u=_read(B55/'union.json')
    demand(u['base']==meta['base'] and u['profile']==meta['profile'],'merge lineage')
    receipts={p:_blob(B55/'union-issued'/(p+'.json.gz')) for p in _read(B55/'union-issued/plan.json')['tasks']}
    def measure(names,groups,sec,ms):
        time=0.;docs={};ok=set();accepted=set()
        for tag,paths in zip(names,groups):
            f=B55/tag;plan=_read(f/'plan.json');s=_read(f/'summary.json')
            demand(plan['tasks']==paths and plan['profile']==meta['profile'] and
                   (plan['secs'],plan['ms'],plan['workers'])==(sec,ms,12) and s['complete'],'schedule')
            time+=s['seconds'];stats=Counter()
            for p in paths:
                x=_blob(f/(p+'.json.gz'))
                demand(p not in docs and x['path']==p and x['profile']==meta['profile'] and type(x['closed'])==bool,'input')
                docs[p]=x
                if x['closed']:
                    demand(len(x['proofs'])==1 and bytes(x['proofs'][0]['graph']['path']).hex()==p,'target')
                    ok.add(p)
                    records=[new for h,original,new in u['accepted'][tag] if h==p and original==x['proofs'][0]['digest']]
                    demand(len(records)==1,'missing adjudication')
                    if records[0]:
                        demand(p in receipts,'unadopted')
                        accepted.add(p)
                stats.update(tasks=1,solved=int(x['closed']),certificates=len(x['proofs']),queries=x['counts'].get('black',0))
                for proof in x['proofs']:
                    g=proof['graph']
                    demand(bytes(g['path']).hex().startswith(p) and len(g['nodes'])==proof['nodes'] and
                           validate8(g,ranks(g),profile,35).hex()==proof['digest'],'trial graph')
                    stats['nodes']+=proof['nodes']
            demand(+stats==Counter(s['stats']),'summary')
        print(names, 'tasks',len(docs),'raw',len(ok),'valid',len(accepted),'wall',round(time,4),'per min',round(60*len(accepted)/time,4))
        print('rank',sorted(Counter(order[h] for h in accepted).items()))
        for j in (0,1):
            ss=[p for p in docs if int(order[p]>=5)==j]
            if ss:print('early' if not j else 'late',len(ss),len(accepted.intersection(ss)),round(sum(docs[p]['seconds'] for p in ss),3),sum(docs[p]['counts'].get('black',0) for p in ss))
        return accepted,time
    s0,t0=measure(['prior0','prior1'],[a,b],6,1250)
    s1,t1=measure(['sprint0','sprint1'],[a,b],6,1250)
    arms=[later[::2],later[1::2]]
    c,r=measure(['long-0-follow','long-3-follow'],arms,16,2900)
    d,s=measure(['long-1-quick','long-2-quick'],arms,16,2900)
    print('long overlap',len(c&d),'rate ratio',round(len(d)*r/(s*len(c)),3) if c else 'undefined')
    planning=_read(B55/'planning.json')
    pt=sum(_read(B55/tag/'summary.json')['seconds'] for tag in planning['labels'][:-1])
    z={h for h,o,n in u['accepted'][planning['labels'][-1]] if n}
    print('planner',len(z),'batches wall',round(pt,3),'net gain',len(z-(c|d|s0|s1)))
    print('combined',len(receipts),'indirect',len(set(receipts)-(s0|s1|c|d|z)))
    if (B55/'current.json').exists():
        root=current55();m=_read(root/'delta.json')
        demand(set(receipts)==set(m['closed']),'issued versus adopted')
        def boundary(folder):
            edge=_read(folder/'edges.json')['boundary'];f=folder/edge['file']
            demand(digest(f)+'.json.gz'==f.name,'integrity')
            return {bytes(x['graph']['path']).hex():x for x in _blob(f)}
        prev,now=boundary(old),boundary(root)
        same={k for k in now if prev.get(k)==now[k]}
        rec=_read(root/'retained.json')
        demand(same==set(rec['reused']) and len(now)-len(same)==rec['replayed'],'boundary reuse')
        print('boundary',len(now),len(same),rec['replayed'])
if __name__=='__main__':main()
