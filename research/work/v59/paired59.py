"""Crossed experiment using independent copies of the existing frozen White orders."""
from pathlib import Path
import sys
HOME59=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME59.parent/'solver-v58'/'src'))
from reload58 import *
S58=HOME58/'result'
HASH58='0e648841d581232acb3fad532ea4fa971bad21f968c9d58e6e729b98925eff7c'
def live59():return live58() and not (HOME59/'STOP').exists()
def guard59():
    locked();require(live59() and read(HOME58/'current.json')['sha256']==HASH58 and sha((S58/'delta.json').read_bytes()).hex()==HASH58,'scope')
    require(sha((S58/'frontier.json').read_bytes()).hex()=='eb3ba92b44b45f1f97e308f52e99b615b8e119f8165a5223552a62e037b8e941','frontier')
def cache58(f,w):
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
    for base,file,labels in layers():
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
    require(read(HOME58/'rebound.json')==json.loads(js(dict(profile=ident8(),base=HASH57,arms=seen))),'rebind')
def design(f):
    d=read(HOME58/'joint.json')
    require(d['base']==HASH57 and d['profile']==ident8(),'source')
    previous={rt(bytes.fromhex(p)) for n in d['inputs'] for p in read(HOME58/n/'plan.json')['tasks']}
    c=defaultdict(dict)
    for g in read(S58/'next.json')['groups']:
        for p,i in zip(g['paths'],g['indices']):
            if i<4:continue
            for h in d['todo'][p]:
                q=bytes.fromhex(h);a=q[:-1]
                if len(q)>28 or rt(q) in previous or rt(q) in f.trees:continue
                c[a][q[-1]]=p
    sections=[];used=set()
    for a in sorted(c,key=lambda a:sha(b'paired-family-59'+a)):
        if len(c[a])<4:continue
        order=list(f.rank[rt(a)][:8])
        qs=[a+bytes([w]) for w in order if w in c[a]]
        require(len(qs)==len(c[a]),'stale ranking')
        pick=qs[:2]+qs[-2:]
        if any(rt(q) in used for q in pick):continue
        used.update(map(rt,pick))
        sections.append(dict(a=a.hex(),order=order,tasks=[q.hex() for q in pick],origins=[c[a][q[-1]] for q in pick]))
        if len(sections)==24:break
    require(len(sections)==24,'families insufficient')
    return dict(profile=ident8(),base=HASH58,parts=[sections[::2],sections[1::2]])
def setup():
    guard59();f=resume58();grow(f)
    db=HOME59/'initial.sqlite'
    if not db.exists():copy_db(DB58,db)
    repair8.STORE=seed50.stitch8.STORE=db
    solve50.safe=live59
    with tempfile.TemporaryDirectory(dir=HOME59) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=prepare(f,u);cache58(f,w)
            for n in read(HOME58/'joint.json')['inputs']:w.ingest(str(HOME58/n))
            layout=design(f)
        finally:u.close()
    target=HOME59/'sample.json'
    if not target.exists():atomic(target,layout)
    require(read(target)==layout,'changed')
    return f,layout
if __name__=='__main__':
    f,layout=setup()
    print('FAMILIES READY',flush=True)
    for i in range(240):
        guard59()
        if (HOME59/'src'/'groups59.py').exists():break
        time.sleep(2)
    import groups59
    groups59.experiment(f,layout)

