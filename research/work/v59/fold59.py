"""Merge the four independent experiment arms, preserving every prior White decision."""
from paired59 import *
DB59=HOME59/'order.sqlite'
def layers59():
    return [(HOME59,'test-'+str(j)+'.sqlite',['test-'+str(j)]) for j in [0,3,1,2]]
def overlay():
    if DB59.exists():return
    tmp=HOME59/'initial-new.sqlite';copy_db(DB58,tmp);log={}
    with sqlite3.connect(tmp) as db:
        for base,file,labels in layers59():
            db.execute('attach ? as input',((base/file).as_uri()+'?mode=ro',))
            require(db.execute('select id from input.profile').fetchall()==[(ident8(),)],'scope')
            conflict=db.execute('select count(*) from input.extra i join main.extra e using(h,a) where e.ord<>i.ord').fetchone()[0]
            new=db.execute('insert or ignore into main.extra select * from input.extra').rowcount
            log[file]=[new,conflict]
            db.commit();db.execute('detach input')
    db.close();atomic(HOME59/'overlay.json',log);tmp.replace(DB59)
def restore59():
    guard59();f=resume58();overlay()
    repair8.STORE=seed50.stitch8.STORE=DB59;supplements(f)
    repair51.HOME51=HOME59;seal51.live=live59;solve50.safe=live59
    return f
def append59(f,w):
    seen={};u=w.u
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
    for base,file,labels in layers59():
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
                        newest=u.issue(q,t);replaced[cert['digest']]=newest['digest']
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
    atomic(HOME59/'rebound.json',dict(profile=ident8(),base=HASH58,arms=seen))

def setup59(f,u):
    w=prepare(f,u);cache58(f,w)
    for n in read(HOME58/'joint.json')['inputs']:w.ingest(str(HOME58/n))
    w.tried.clear();append59(f,w)
    w.rank={rt(bytes.fromhex(h)):(i,g['depth'],g['prefix'],s,g['gain'],len(g['paths'])) for g in read(S58/'next.json')['groups'] for h,i,s in zip(g['paths'],g['indices'],g['single'])}
    return w
if __name__=='__main__':
    f=restore59();grow(f)
    with tempfile.TemporaryDirectory(dir=HOME59) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=setup59(f,u)
            for i in range(240):
                guard59()
                if (HOME59/'src'/'prior59.py').exists():break
                time.sleep(2)
            import prior59
            prior59.run(f,w)
        finally:u.close()

