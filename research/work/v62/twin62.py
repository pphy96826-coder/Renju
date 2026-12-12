"""Compile candidate transpositions checked at both parents, then solve only one set of children."""
from engine62 import *
DB=HOME62/'twins.sqlite'
def match(f,u,group,row):
    data=[]
    for s in row['sides']:
        p=bytes.fromhex(s['p']);b=s['black'];a=p+bytes([b])
        if group=='roots':require(p in f.frontier(),'position not in frontier')
        if not reachable8(p,u.r,u.pins) or any(p[k] not in f.rank.get(rt(p[:k]),[])[:8] for k in range(3,len(p),2)):return {'reject':'prefix'}
        d=step(u,p,b)
        if not d or d.get('terminal'):return {'reject':'move'}
        if row['ws']:require(d['ws']==row['ws'],'old order')
        if defense.refutes(p,b,d['ws']) is not None:return {'reject':'white threat'}
        data.append((a,d))
    (a,d),(c,e)=data
    require(rt(a)==rt(c) and d['ws']==e['ws'],'not the same board')
    missing=[]
    for w in d['ws']:
        q=a+bytes([w]);r=c+bytes([w])
        require(rt(q)==rt(r),'children differ')
        if not u.lookup(q):missing.append(w)
    return dict(paths=[a.hex(),c.hex()],ws=d['ws'],miss=missing)
def start():
    f=init();locked62();spec=read(HOME62/'src'/'twins.json')
    require(spec['base']==HASH61,'wrong source')
    if not DB.exists():copy_db(DB62,DB)
    bind62(f,DB)
    with tempfile.TemporaryDirectory(dir=HOME62) as td:
        u=Local8(td);u.counts=Counter()
        try:
            actions,attempts=warm(f)
            w=ParallelPlan.__new__(ParallelPlan);w.actions=actions;w.tried=Counter();w.f=f;w.u=u;w.previous=Counter()
            old=plan55.supplements
            try:
                plan55.supplements=lambda x:require(x is f,'forest changed')
                for name in ('direct-61','exchange-61'):w.ingest(str(HOME61/name))
                for name in ['pair-0','wave-0','wave-1']:w.ingest(str(HOME62/name))
            finally:plan55.supplements=old
            checked={};qs={};rows=[]
            for group in ['roots','tasks']:
                checked[group]=[]
                for idx,row in enumerate(spec[group]):
                    rec={'reject':'forced or refuted'} if row['cut'] else match(f,u,group,row)
                    checked[group].append(rec)
                    if 'reject' in rec:continue
                    a,c=map(bytes.fromhex,rec['paths']);rows.append(rec)
                    print('TWIN',group,idx,seq(a),seq(c),seq(rec['miss']),flush=True)
                    if group=='roots':
                        for v in rec['miss']:
                            q=a+bytes([v])
                            if not w.tried[rt(q)]:qs[rt(q)]=q
            atomic(HOME62/'meet.json',dict(base=HASH61,checked=checked))
            print('COMPILED',len(rows),len(qs),flush=True)
            if qs:
                dest=HOME62/'meet-0'
                if not (dest/'summary.json').exists():
                    solve50.Adaptive=Focus;work(f,str(dest),list(qs.values()),{},11,450,5)
                w.ingest(str(dest))
            issued={};counts=[]
            for item in rows:
                a,c=map(bytes.fromhex,item['paths'])
                miss=[z for z in item['ws'] if not u.lookup(a+bytes([z]))];counts.append(miss)
                if miss:continue
                for p in [a,c]:
                    tree=('g',p[-1],tuple(item['ws']),{v:u.lookup(p+bytes([v])) for v in item['ws']})
                    issued[p.hex()]=u.issue(p[:-1],tree)
            atomic(HOME62/'meet-results.json',dict(base=HASH61,missing=counts,claims=issued))
            print('END MEET',len(issued),list(map(len,counts)),flush=True)
        finally:u.close()
if __name__=='__main__':start()
