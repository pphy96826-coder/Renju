"""Isolated replay of earlier complementary moves under their recorded White rankings. Never replace a live ranking."""
from advance65 import *
from trial64 import Repair
H11=BB+bytes([83,82,67])
def reinstate(f):
    tmp=HOME65/'archive.sqlite'
    if not tmp.exists():copy_db(DB65,tmp)
    stats=Counter()
    with sqlite3.connect(tmp) as db:
        for h,ws in read(HOME60/'finish-ranks.json'):
            a=bytes.fromhex(h)
            if a[:2]!=BB[:2]:continue
            k=rt(a)
            if k in f.rank:
                if f.rank[k][:8]!=ws:stats['conflict']+=1
                else:stats['same']+=1
                continue
            require(len(ws)==len(set(ws))==8 and not set(a)&set(ws),'archived order')
            stats['extra']+=db.execute('insert or ignore into extra values(?,?,?,?,?)',(*k,bytes(ws),a,'restored60')).rowcount
        db.commit()
    db.close();attach65(f,tmp);supplements(f);print('RECOVER',stats,flush=True)
def plant(w,c,stats):
    g=c['graph'];p=bytes(g['path']);keys=required(V,g)
    require(validate8(g,keys,repair8.profile,35).hex()==c['digest'],'bad archive')
    if not all(w.f.rank.get((p[:2].hex(),bytes.fromhex(h)),[])[:8]==ws for h,ws in keys.items()):
        stats['incompatible']+=1;return
    def deep(q,t):
        if rt(q) in w.f.trees:return
        w.f.trees[rt(q)]=t;stats['nodes']+=1
        if t[0]=='g':
            for v,u in t[3].items():deep(q+bytes([t[1],v]),u)
    deep(p,V.from_json(g))
def replay(w):
    out=Counter()
    for n in ('sibling-0','sibling-1','sibling-2'):
        for x in pack(str(HOME60/n)):
            for c in x['proofs']:plant(w,c,out)
            for d in x['gaps']:
                if offer(w,bytes.fromhex(d['a']),d['ws'],d['miss'],d['value']):out['hints']+=1
    for i in range(1,6):
        for path in (HOME60/('climb-'+str(i))).glob('*.json.gz'):
            c=json.loads(gzip.decompress(path.read_bytes()))['proof']
            if c:plant(w,c,out)
    print('PLANT',out,flush=True)
def lift(w,p,b):
    u=w.u;d=step(u,p,b)
    if not d or d.get('terminal'):return
    a=p+bytes([b])
    for v in d['miss']:w.solve(a+bytes([v]))
    d=step(u,p,b)
    print('LIFT',seq(a),seq(d['miss']),flush=True)
    if not d['miss']:
        t=('g',b,tuple(d['ws']),{m:u.lookup(a+bytes([m])) for m in d['ws']})
        require(all(t[3].values()),'partial')
        u.memo[rt(p)]=t
    return d
def preview(w):
    u=w.u;parts=[];w.cache={};w.filtered.clear()
    for a in [H11,BB+bytes([83,82,68]),BB+bytes([70,56,99]),AA+bytes([70,56,96]),BB+bytes([83]),BB+bytes([70]),AA+bytes([70])]:
        p=a[:-1];b=a[-1]
        d=lift(w,p,b)
        if not d:continue
        pending={};claims={}
        for v in d['ws']:
            q=a+bytes([v]);t=u.lookup(q)
            if not t:pending[str(v)]=[x.hex() for x in w.solve(q)]
            elif a==H11:claims[str(v)]=u.issue(q,t)
        print('OPEN',seq(a[-3:]),{k:len(v) for k,v in pending.items()},flush=True)
        claim=u.issue(p,u.lookup(p)) if not pending and u.lookup(p) else None
        parts.append(dict(a=a.hex(),ws=d['ws'],miss=d['miss'],pending=pending,subclaims=claims,claim=claim))
    return parts
def run():
    guard65();f=prepare65();reinstate(f)
    with tempfile.TemporaryDirectory(dir=HOME65) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=collect65(f,u);replay(w)
            for j in range(5):
                root=HOME65/('paired'+str(j))
                if (root/'summary.json').exists():w.ingest(str(root))
            parts=preview(w);atomic(HOME65/'restore0.json',parts)
            for turn in range(3):
                guard65()
                if parts[4]['claim'] or not parts[0]['pending']:break
                tasks={}
                for r in parts[:2]:
                    for m,values in r['pending'].items():
                        q=bytes.fromhex(r['a'])+bytes([int(m)])
                        for t in [q]+list(map(bytes.fromhex,values)):
                            if not w.u.lookup(t) and len(t)<34 and not defense.exclude(t) and w.tried[rt(t)]<=turn:
                                tasks.setdefault(rt(t),t)
                        if len(tasks)>24:break
                    if len(tasks)>=24:break
                if not tasks:break
                root=HOME65/('arch'+str(turn));solve50.Adaptive=Rescue
                if not (root/'summary.json').exists():work(f,str(root),list(tasks.values())[:24],{},13,1200,5)
                w.ingest(str(root));parts=preview(w)
                atomic(HOME65/('restore'+str(turn+1)+'.json'),parts)
            print('END RESTORE',flush=True)
        finally:u.close()
if __name__=='__main__':run()
