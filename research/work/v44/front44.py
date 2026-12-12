"""Join known siblings bottom up. Identify one-gap parents of the exact frozen four-reply game."""
from proof44 import *
import ingest
def sites(h,z):
    known={}
    def insert(a,kind):
        if not a.startswith(bytes.fromhex(h)) or len(a)%2==0 or len(a)>31 or not V.valid(a):return
        order=z['ranks'].get(board(a).hex(),[])[:4]
        if len(order)!=4:return
        key=(board(a[:-1]),a[-1])
        if key not in known:known[key]=(a,order,kind)
    for label in ('split','focus'):
        doc=read(X/(label+'-'+h+'.json'))
        insert(moves(doc['prefix']),label)
    f=X/('relay-'+h+'.json')
    if f.exists():
        for num,lev in read(f)['levels'].items():
            if num=='16' and 'prefix' not in lev:
                require(lev['checks']>0,'invalid focus anchor')
                continue
            insert(moves(lev['prefix']),'relay')
    if z.get('hole'):
        path=moves(z['hole'])
        for i in range(3,len(path),2):insert(path[:i],'active')
    for he,row in z['paths'].items():
        p=bytes.fromhex(he)
        if len(p)>30:continue
        for b in row['black']:insert(p+bytes([b]),'history')
    return sorted(known.values(),key=lambda t:-len(t[0]))
def scan(h):
    z=read(MAIN/(h+'-progress.json'))
    g=Graph();ref=Referee();rr=Replay(ref,load_table(h));rows=[];cn=collections.Counter()
    seen={k for k, in g.db.execute('select distinct pos from witness where profile=?',(g.id,))}
    ranks=z['ranks'];plans={};added=[]
    try:
        for a,order,label in sites(h,z):
            p=a[:-1];b=a[-1];key=sha(board(p));cn['sites']+=1
            if cn['sites']%256==0:require(ok(),'STOP')
            if key in seen and label=='history':continue
            candidates={w:a+bytes([w]) for w in order}
            if label=='history' and sum(sha(board(q)) in seen for q in candidates.values())<2:continue
            if g.pins.get(board(p)) and b!=g.pins[board(p)][0]:continue
            if not reachable(p,rr,g.pins) or not check_action(rr,p,b):continue
            sub={}
            for w,q in candidates.items():
                k=sha(board(q))
                if k not in seen:continue
                if k not in plans:plans[k]=g.fetch(rr,q,ranks,False,False)[0]
                if plans[k]:sub[w]=plans[k]
            for w,q in candidates.items():
                if w in sub:continue
                hit=ref.ask(q,lines=[],search=True).get('vcf')
                if not hit:continue
                t=('v',tuple(hit))
                try:verify(ref,q,V.plan_json(q,t),4,ranks,g.pins,35)
                except ValueError:continue
                sub[w]=t
            missing=[w for w in order if w not in sub]
            r=dict(kind=label,prefix=seq(a),order=[co(w) for w in order],missing=[co(w) for w in missing],known=key in seen)
            if not missing and key not in seen:
                t=('g',b,tuple(order),sub);obj=V.plan_json(p,t)
                rec=g.put(ref,p,obj,ranks,'join44');seen.add(key);plans[key]=t
                r.update(receipt=rec.hex(),checked=len(obj['nodes']))
                added.append(dict(digest=rec.hex(),path=seq(p),graph=obj,ranks=required(V,obj)))
                cn['added']+=1
            if missing and key not in seen and len(missing)==1:
                cn['one_gap']+=1
            rows.append(r)
        report=dict(root=h,stats=dict(cn),sites=rows,joined=added)
        atomic(D/('front-'+h+'.json'),report)
        print('FRONT',h,cn,flush=True)
    finally:ref.close();g.close()
if __name__=='__main__':
    with (Y/'ingest.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(ok() and read(MAIN/'manifest.json')['active']==0,'active')
        ingest.Y=D
        with mp.get_context('fork').Pool(3) as pool:
            targets=[h for h in ROOTS if not (D/('front-'+h+'.json')).exists()]
            pool.map(ingest.ingest,[h for h in targets if not (D/('import-'+h+'.json')).exists()])
            pool.map(scan,targets)
        print('DONE')

