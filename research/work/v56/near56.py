"""Complete White-4 clusters with at most two remaining boards. All evidence is replayed before use."""
from pathlib import Path
import sys
HOME56=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME56.parent/'solver-v55'/'src'))
from reload55 import *
from plan55 import Plan,fast55,Sprint,copy_db
S55=HOME55/'result'
HASH55='b948136dee84069ff9a492f6962cfd69df46885f3872a5f92a88a8c344c17d9b'
DB56=HOME56/'order.sqlite'
def live56():return live55() and not (HOME56/'STOP').exists()
def guard56():
    guard55()
    require(live56() and read(HOME55/'current.json')['sha256']==HASH55 and sha((S55/'delta.json').read_bytes()).hex()==HASH55,'snapshot')
    require(sha((S55/'frontier.json').read_bytes()).hex()=='fcd6ad978149617cef7041caf5a0a10f10076090c27b04e5c2b9926d8c1e4d33','frontier')
def restore56():
    guard56()
    f=resume55()
    if not DB56.exists():copy_db(HOME55/'union.sqlite',DB56)
    repair8.STORE=seed50.stitch8.STORE=DB56;supplements(f)
    solve50.safe=live56;repair51.HOME51=HOME56;seal51.live=live56
    return f
def previous(f,w):
    u=w.u;stats=Counter();before=len(f.trees);labels=read(HOME55/'union.json')['inputs']
    def ingest(p,t):
        k=rt(p)
        if k in f.trees:return
        f.trees[k]=t
        if t[0]=='g':
            for white,sub in t[3].items():ingest(p+bytes([t[1],white]),sub)
    def bind(p,t):
        if t[0]!='g':return t
        a=p+bytes([t[1]]);order=f.rank.get(rt(a),[])[:8]
        if len(order)!=8:return
        kids={}
        for white in order:
            child=a+bytes([white])
            if white in t[3]:v=bind(child,t[3][white])
            else:v=u.direct(child)
            if not v:return
            kids[white]=v
        return ('g',t[1],tuple(order),kids)
    for label in labels:
        for x in pack(str(HOME55/label)):
            p=bytes.fromhex(x['path']);w.tried[rt(p)]+=1
            for cert in x['proofs']:
                g=cert['graph'];q=bytes(g['path']);k=rt(q);m=required(V,g)
                require(q.startswith(p) and validate8(g,m,repair8.profile,35).hex()==cert['digest'],'bad certificate')
                t=V.from_json(g);changed=False
                if not all(f.rank.get((k[0],bytes.fromhex(h)),[])[:8]==ws for h,ws in m.items()):
                    stats['disagree']+=1;t=bind(q,t);changed=True
                    if not t:
                        stats['discard']+=1
                        continue
                ingest(q,t)
                stats['retained']+=1
            for d in x.get('gaps',[]):
                a=bytes.fromhex(d['a']);k=rt(a[:-1]);b=a[-1]
                if f.rank.get(rt(a),[])[:8]!=d['ws']:continue
                row=[d['value'],len(d['miss']),1,[],tuple(d['miss'])]
                t=w.actions.setdefault(k,{})
                if b not in t or (row[1],row[0])<(t[b][1],t[b][0]):t[b]=row
                fast55.history.setdefault(k,{})[b]=t[b][:4]

    print('RESTORED PARTIALS',dict(stats),len(f.trees)-before,flush=True)

def goal(f):
    settings=read(S55/'pressure.json')['rows']
    targets={moves('H8 '+r['white']+' '+r['black']+' '+d['white']) for r in settings for d in r['white4'] if 0<d['pending']<=2}
    chosen=set();origins=defaultdict(set)
    def walk(p,start):
        k=rt(p)
        if k in f.ready:return
        if k not in f.gaps:chosen.add(k);origins[k].add(start.hex());return
        for v in f.gaps[k]:walk(p+bytes([f.actions[k],v]),start)
    for p in targets:walk(p,p)
    paths=[q for q in f.frontier() if rt(q) in chosen]
    require(len(paths)==len(chosen) and len(targets)==8,'selection')
    return paths,{q.hex():sorted(origins[rt(q)]) for q in paths}
def main():
    require(not (HOME56/'near.json').exists(),'previous trial present, run joint56')
    f=restore56();ps,orig=goal(f);grow(f)
    print('TARGETS',len(ps),flush=True)
    with tempfile.TemporaryDirectory(dir=HOME56) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=Plan(f,u);w.positions=ps;previous(f,w);w.tried.clear()
            w.rank={rt(bytes.fromhex(h)):(i,g['depth'],g['prefix'],s,g['gain'],len(g['paths'])) for g in read(S55/'next.json')['groups'] for h,i,s in zip(g['paths'],g['indices'],g['single'])}
            budgets=[(5,110),(6,110),(7,85),(8,72),(10,68),(13,64)]
            labels=[]
            for j in range(len(budgets)+1):
                guard56();todo=w.examine()
                mark='close-issued'+str(j);repair51.receipt(w.claims,mark)
                atomic(HOME56/'near.json',dict(base=HASH55,profile=ident8(),origins=orig,labels=labels+[mark],todo={p.hex():[q.hex() for q in ts] for p,ts in todo.items()}))
                print('NEAR',j,len(w.claims),[(seq(p),len(v)) for p,v in todo.items()],flush=True)
                if not todo or j==len(budgets):break
                sec,cap=budgets[j];tasks=w.jobs(todo,cap)
                if not tasks:break
                tag='close-work'+str(j);root=HOME56/tag
                if not (root/'summary.json').exists():
                    solve50.Adaptive=Sprint
                    work(f,str(root),tasks,{},sec,450,12)
                require(read(root/'plan.json')['tasks']==[p.hex() for p in tasks],'drift')
                w.ingest(str(root));labels.append(tag)
            print('END NEAR',len(w.claims),flush=True)
        finally:u.close()
if __name__=='__main__':main()

