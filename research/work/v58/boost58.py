"""Merge exact terminal proofs on a single ranking, then target bundles with shared residual costs."""
from tempo58 import *
from reload57 import resume57
HASH57='19d2b20e498e268dc6e338bd0563182555ef0345dd5075d2207c71bab8455dc7'
S57=HOME57/'result'
DB58=HOME58/'order.sqlite'
def locked():
    guard58()
    require(read(HOME57/'current.json')['sha256']==HASH57 and sha((S57/'delta.json').read_bytes()).hex()==HASH57,'snapshot')
    require(sha((S57/'frontier.json').read_bytes()).hex()=='d2da8344a8e58308c12c39b0a63540e339bdaa9b623d363d40dd04b1290364e5','frontier')
def layers():
    tags=['pair-0','pair-3','pair-1','pair-2']
    exp=read(HOME57/'fill.json')
    return [(HOME58,tag+'.sqlite',[tag]) for tag in tags]+[(HOME57,'mapped.sqlite',exp['inputs']+exp['labels'])]
def overlay():
    if DB58.exists():return
    tmp=HOME58/'initial-new.sqlite';copy_db(DB57,tmp);log={}
    with sqlite3.connect(tmp) as db:
        for base,file,labels in layers():
            db.execute('attach ? as input',((base/file).as_uri()+'?mode=ro',))
            require(db.execute('select id from input.profile').fetchall()==[(ident8(),)],'scope')
            conflict=db.execute('select count(*) from input.extra i join main.extra e using(h,a) where e.ord<>i.ord').fetchone()[0]
            new=db.execute('insert or ignore into main.extra select * from input.extra').rowcount
            log[file]=[new,conflict]
            db.commit();db.execute('detach input')
    db.close();atomic(HOME58/'overlay.json',log);tmp.replace(DB58)
def restore58():
    locked();f=resume57();overlay()
    repair8.STORE=seed50.stitch8.STORE=DB58;supplements(f)
    repair51.HOME51=HOME58;seal51.live=live58;solve50.safe=live58
    return f
def adopt(f,w):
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
    atomic(HOME58/'rebound.json',dict(profile=ident8(),base=HASH57,arms=seen))
def main():
    f=restore58();grow(f)
    with tempfile.TemporaryDirectory(dir=HOME58) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=prepare(f,u);w.tried.clear();adopt(f,w)
            w.rank={rt(bytes.fromhex(h)):(i,g['depth'],g['prefix'],s,g['gain'],len(g['paths'])) for g in read(S57/'next.json')['groups'] for h,i,s in zip(g['paths'],g['indices'],g['single'])}
            labels=[];reports=[]
            budgets=[(5,124),(5,124),(5,124),(6,110),(6,110),(6,110),(7,96),(7,96),(7,96),(8,90)]
            for i in range(len(budgets)+1):
                locked();todo=w.examine()
                name='boost-issued'+str(i);repair51.receipt(w.claims,name)
                print('STEP',i,len(w.claims),sum(w.rank[k][0]>=4 for k in w.claims),len(todo),sum(map(len,todo.values())),flush=True)
                record=dict(base=HASH57,profile=ident8(),inputs=list(labels),labels=[name],summary=reports,todo={p.hex():[q.hex() for q in ts] for p,ts in todo.items()})
                atomic(HOME58/'boost.json',record)
                if i==len(budgets) or not todo:break
                sec,cap=budgets[i];tasks=dispatch(w,todo,cap,i)
                if not tasks:break
                tag='boost-work'+str(i);folder=HOME58/tag
                if not (folder/'summary.json').exists():
                    solve50.Adaptive=Tape
                    work(f,str(folder),tasks,{},sec,450,12)
                require(read(folder/'plan.json')['tasks']==[q.hex() for q in tasks],'changed jobs')
                w.ingest(str(folder));labels.append(tag)
                counts=Counter()
                for x in pack(str(folder)):
                    counts.update(tasks=1,solved=int(x['closed']),picks=x['counts'].get('strong_pick',0),sibling=x['counts'].get('root_sibling',0),tape=x['counts'].get('tape_offer',0))
                reports.append(dict(counts));print('HINTS',tag,counts,flush=True)
            locked();require(not (HOME58/'joint.json').exists(),'already merged')
            repair51.receipt(w.claims,'joint-issued');record['labels']=['joint-issued'];atomic(HOME58/'joint.json',record)
            print('END BOOST',len(w.claims),flush=True)
        finally:u.close()
if __name__=='__main__':main()
