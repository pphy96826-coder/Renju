"""Rebuild the move index exactly once from archived tasks. Skip rereading the same immutable White ranking."""
from base60 import *
import fold59
def checkonly(path,result):
    require(path==HOME59/'rebound.json' and read(path)==json.loads(js(result)),'drift in experiment')
def append59(f,w):
    seen={};u=w.u;fixed=read(HOME59/'rebuilt.json')
    def ingest(p,t):
        k=rt(p)
        if k in f.trees:return
        f.trees[k]=t
        if t[0]=='g':
            for v,q in t[3].items():ingest(p+bytes([t[1],v]),q)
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
                        stats['rebind']+=1
                        newest=fixed.get(cert['digest'])
                        if not newest:
                            stats['miss']+=1;continue
                        newgraph=newest['graph'];nr=required(V,newgraph)
                        require(bytes(newgraph['path'])==q and validate8(newgraph,nr,repair8.profile,35).hex()==newest['digest'] and all(f.rank.get((k[0],bytes.fromhex(h)),[])[:8]==ws for h,ws in nr.items()),'rank repair')
                        replaced[cert['digest']]=newest['digest'];t=V.from_json(newgraph)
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
    checkonly(HOME59/'rebound.json',dict(profile=ident8(),base=HASH58,arms=seen))

def setup59(f,u):
    w=prepare(f,u);cache58(f,w)
    for n in read(HOME58/'joint.json')['inputs']:w.ingest(str(HOME58/n))
    w.tried.clear();append59(f,w)
    w.rank={rt(bytes.fromhex(h)):(i,g['depth'],g['prefix'],s,g['gain'],len(g['paths'])) for g in read(S58/'next.json')['groups'] for h,i,s in zip(g['paths'],g['indices'],g['single'])}
    return w

def history(f,record):
    guard60();start=time.monotonic()
    grow(f);roots=set(f.trees)
    with tempfile.TemporaryDirectory(dir=HOME60) as td:
        u=Local8(td);u.counts=Counter()
        old=plan55.supplements;write=fold59.atomic
        try:

            plan55.supplements=lambda x:require(x is f,'wrong rank source')
            w=setup59(f,u)
            w.tried.clear()
            for label in read(HOME59/'joint.json')['inputs']:w.ingest(str(HOME59/label))
            additional={k:v for k,v in f.trees.items() if k not in roots}
            save60('history',(dict(w.actions),additional,dict(w.tried)),record)
            print('COMPILED',len(w.actions),len(additional),len(w.tried),round(time.monotonic()-start,3),flush=True)
        finally:
            u.close();plan55.supplements=old;fold59.atomic=write
if __name__=='__main__':
    r=read(HOME60/'base.json');raw=(HOME60/'base.dat').read_bytes()
    require(r['digest']==sha(raw).hex(),'base')
    f=Forest.__new__(Forest);f.__dict__.update(Safe(io.BytesIO(raw)).load())
    prefer();repair8.forest=f;repair8.profile=bytes.fromhex(ident8())
    repair8.STORE=seed50.stitch8.STORE=DB59
    f.propagate();cover_actual(f)
    history(f,{k:v for k,v in r.items() if k not in ('digest','profile')})

