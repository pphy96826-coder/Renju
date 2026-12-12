"""Insert the trial proofs only if compatible with the immutable order. Re-issue changed graphs."""
from load60 import *
import dead59 as tactic
from types import SimpleNamespace
def layers60():
    return [(HOME60,'trial-'+str(j)+'.sqlite',['trial-'+str(j)]) for j in [0,3,1,2]]
def overlay():
    if (HOME60/'overlay.json').exists():return
    tmp=HOME60/'initial-new.sqlite';copy_db(DB59,tmp);log={}
    with sqlite3.connect(tmp) as db:
        for base,file,labels in layers60():
            db.execute('attach ? as input',((base/file).as_uri()+'?mode=ro',))
            require(db.execute('select id from input.profile').fetchall()==[(ident8(),)],'scope')
            conflict=db.execute('select count(*) from input.extra i join main.extra e using(h,a) where e.ord<>i.ord').fetchone()[0]
            new=db.execute('insert or ignore into main.extra select * from input.extra').rowcount
            log[file]=[new,conflict]
            db.commit();db.execute('detach input')
    db.close();atomic(HOME60/'overlay.json',log);tmp.replace(DB60)
def append60(f,w):
    seen={};u=w.u;fixed={}
    def ingest(p,t):
        k=rt(p)
        if k in f.trees:return
        f.trees[k]=t
        if t[0]=='g':
            for v,q in t[3].items():ingest(p+bytes([t[1],v]),q)
    def bind(p,t):
        if t[0]!='g':return t
        a=p+bytes([t[1]]);ws=f.rank.get(rt(a),[])[:8]
        if len(ws)!=8:return
        acc={}
        for v in ws:
            q=a+bytes([v])
            sub=bind(q,t[3][v]) if v in t[3] else u.direct(q)
            if not sub:return
            acc[v]=sub
        return ('g',t[1],tuple(ws),acc)
    for base,file,labels in layers60():
        for label in labels:
            stats=Counter();accepted={};replaced={}
            for doc in pack(str(base/label)):
                p=bytes.fromhex(doc['path'])
                if any(p[j] not in f.rank.get(rt(p[:j]),[])[:8] for j in range(3,len(p),2)):
                    stats['outside']+=1;continue
                w.tried[rt(p)]+=1
                for cert in doc['proofs']:
                    g=cert['graph'];q=bytes(g['path']);k=rt(q);m=required(V,g)
                    require(q.startswith(p) and validate8(g,m,repair8.profile,35).hex()==cert['digest'],'digest')
                    if any(q[j] not in f.rank.get(rt(q[:j]),[])[:8] for j in range(len(p)+1,len(q),2)):
                        stats['outside-child']+=1;continue
                    t=V.from_json(g)
                    if not all(f.rank.get((k[0],bytes.fromhex(h)),[])[:8]==ws for h,ws in m.items()):
                        stats['rebind']+=1;t=bind(q,t)
                        if not t:
                            stats['miss']+=1;continue
                        newest=u.issue(q,t);fixed[cert["digest"]]=newest;replaced[cert['digest']]=newest['digest']
                    ingest(q,t);stats['used']+=1
                    if doc['closed'] and p==q:accepted[p.hex()]=cert['digest']
                for d in doc['gaps']:
                    a=bytes.fromhex(d['a']);k=rt(a[:-1]);b=a[-1]
                    if f.rank.get(rt(a),[])[:8]!=d['ws']:continue
                    row=[d['value'],len(d['miss']),1,[],tuple(d['miss'])]
                    t=w.actions.setdefault(k,{})
                    if b not in t or (row[1],row[0])<(t[b][1],t[b][0]):t[b]=row
                    fast55.history.setdefault(k,{})[b]=t[b][:4]
            seen[label]=dict(accepted=accepted,changed=replaced,counters=stats)
            print('ADOPT',label,len(accepted),stats,flush=True)
    atomic(HOME60/'rebuilt.json',fixed)
    atomic(HOME60/'rebound.json',dict(profile=ident8(),base=HASH59,arms=seen))


def run():
    locked60();require('END TRANSFER' in (HOME60/'fuzzy60.log').read_text(),'premature')
    overlay()
    f=restore60();actions,attempts=warm(f)
    with tempfile.TemporaryDirectory(dir=HOME60) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=ParallelPlan.__new__(ParallelPlan)
            w.f=f;w.u=u;w.positions=f.frontier();w.actions=actions
            w.claims={};w.tried=Counter();w.origins={};w.costs={};w.invalid=set();w.errors=Counter()
            w.rank={rt(bytes.fromhex(h)):(i,g['depth'],g['prefix'],s,g['gain'],len(g['paths'])) for g in read(S59/'next.json')['groups'] for h,i,s in zip(g['paths'],g['indices'],g['single'])}
            append60(f,w)
            print('ADOPTED',len(w.actions),len(w.f.trees),flush=True)
            for i in range(300):
                locked60()
                if (HOME60/'src'/'patch60.py').exists():break
                time.sleep(2)
            import patch60
            patch60.run(f,w,attempts)
        finally:u.close()
if __name__=='__main__':run()

