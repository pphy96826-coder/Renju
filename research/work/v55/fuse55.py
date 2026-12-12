"""Freeze a common rank extension, replay positive targets, then close exact AND/OR joins."""
from plan55 import *
from collections import defaultdict
short=['prior0','prior1','sprint1','sprint0']
long=['long-0-follow','long-3-follow','long-1-quick','long-2-quick']
def overlay(dest,tags):
    # Base rankings always win. On new keys the reference solver gets precedence.
    stats={}
    with sqlite3.connect(dest,timeout=30) as db:
        for name in tags:
            src=HOME55/(name+'.sqlite')
            db.execute('attach ? as s',(src.as_uri()+'?mode=ro',))
            require(db.execute('select id from s.profile').fetchall()==[(ident8(),)],'identity')
            collision=db.execute('select count(*) from s.extra e inner join main.extra p using(h,a) where e.ord<>p.ord').fetchone()[0]
            added=db.execute('insert or ignore into main.extra select * from s.extra').rowcount
            db.commit();db.execute('detach s');stats[name]=[added,collision]
    db.close();print('UNION',stats,flush=True);return stats
def merge(f,w,labels,slug):
    u=w.u;old={rt(p):p for p in w.positions}
    stats=Counter();log=defaultdict(list);sources=defaultdict(dict)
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
                        if k in old:log[label].append([old[k].hex(),cert['digest'],None])
                        stats['discard']+=1;continue
                if k in old:
                    # Exact, already referee-issued receipts need no second identical pass. All changed boards are checked again.
                    checked=cert if q==old[k] and not changed else u.issue(old[k],t)
                    log[label].append([old[k].hex(),cert['digest'],checked['digest']])
                    if k not in w.claims or w.claims[k]['nodes']>checked['nodes']:
                        w.claims[k]=checked
                    stats['rebound' if changed else 'unchanged']+=1
                ingest(q,t)
            for d in x.get('gaps',[]):
                a=bytes.fromhex(d['a']);k=rt(a[:-1]);b=a[-1]
                if f.rank.get(rt(a),[])[:8]!=d['ws']:continue
                row=[d['value'],len(d['miss']),1,[],tuple(d['miss'])]
                t=w.actions.setdefault(k,{})
                if b not in t or (row[1],row[0])<(t[b][1],t[b][0]):t[b]=row
                fast55.history.setdefault(k,{})[b]=t[b][:4]
        print('SOURCE',label,len(log[label]),sum(z[2]!=None for z in log[label]),len(w.claims),flush=True)
    print('BEFORE',len(w.claims),dict(stats),flush=True)
    todo=w.examine()
    receipt=slug+'-issued';repair51.receipt(w.claims,receipt)
    atomic(HOME55/(slug+'.json'),dict(profile=ident8(),base=HASH54,inputs=labels,accepted=log,counters=stats,labels=[receipt],
        todo={p.hex():[q.hex() for q in left] for p,left in todo.items()}))
    print('END MERGE',slug,len(w.claims),flush=True)
    return todo
def run(mode):
    guard55()
    if mode=='union':
        for i in range(180):
            guard55()
            if all(tag in (HOME55/file).read_text() for tag,file in [('END LONG','long.log'),('END PLAN','planning.log')]):break
            time.sleep(4)
        else:raise RuntimeError('workers still active')
    groups=short if mode=='check' else short+long
    for n in groups:require(read(HOME55/n/'summary.json')['complete'],'batch not final')
    plan=read(HOME55/'planning.json')
    labels=groups+plan['labels']
    db=HOME55/(mode+'.sqlite')
    if not db.exists():copy_db(DB55,db)
    stats=overlay(db,groups+['plan'])
    atomic(HOME55/(mode+'-ranks.json'),stats)
    f=restore55();grow(f);repair8.STORE=seed50.stitch8.STORE=db;supplements(f)
    with tempfile.TemporaryDirectory(dir=HOME55) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=Plan(f,u)
            todo=merge(f,w,labels,mode)
            if mode=='union':
                guard55()
                # Preserve the seed database. Publication uses union.sqlite explicitly.
                atomic(HOME55/'union-ready.json',dict(base=HASH54,digest=sha((HOME55/'union.json').read_bytes()).hex()))
        finally:u.close()
if __name__=='__main__':run(sys.argv[1])

