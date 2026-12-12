"""Replay the one-gap events on a sealed checkpoint. Rebuild parents from independent evidence only.
Prune work below a compatible positive certificate. Never infer a loss from queue exhaustion."""
from schedule44 import *
from contextlib import ExitStack
Z=D/'frontier6'
def process(h):
    base=D/'end-6'/'checkpoint';key='width-v21/'+h+'-progress.json'
    raw=(base/key).read_bytes()
    require(sha(raw).hex()==read(base/'hashes.json')[key] and raw==(MAIN/(h+'-progress.json')).read_bytes(),'checkpoint changed')
    z=json.loads(raw);ranks=z['ranks'];g=Graph();r=Referee();rr=Replay(r,load_table(h))
    visited={};failed=set();cn=collections.Counter();ready=[];added=[];start=time.monotonic()
    def lookup(p,rank,probes=False):
        k=board(p)
        if k in visited:return visited[k]
        if k not in failed:
            t,_=g.fetch(rr,p,rank,False,False)
            if t:visited[k]=t;return t
            failed.add(k)
        if probes:
            vcf=r.ask(p,lines=[],search=True).get('vcf')
            cn['probes']+=1
            if vcf:
                t=('v',tuple(vcf))
                try:verify(r,p,V.plan_json(p,t),4,rank,g.pins,35)
                except ValueError:return
                visited[k]=t;return t
    def save(p,t,kind):
        obj=V.plan_json(p,t)
        hid=g.put(r,p,obj,ranks,'drain44-'+kind)
        visited[board(p)]=t
        cn[kind]+=1
        added.append(dict(graph=obj,ranks=required(V,obj),path=seq(p),digest=hid.hex(),kind=kind))
    try:
        for mode in ('shallow','partials'):
            for obj in z[mode].values():
                require(ok(),'stop')
                p=bytes(obj['path'])
                if g.options(p,1):continue
                try:save(p,V.from_json(obj),mode)
                except ValueError:cn['incompatible']+=1
        items=read(D/('gaps6-'+h+'.json'))['rows']
        # Reverse ply order propagates newly solved positions into every shallower candidate.
        for row in sorted(items,key=lambda j:-len(j['path'].split())):
            require(ok(),'stop')
            a=moves(row['path']);p=a[:-1];b=a[-1]
            order=ranks.get(board(a).hex(),[])[:4]
            require(a[:2].hex()==h and len(a)%2==1 and len(order)==4 and row['order']==list(map(co,order)),'rank')
            cn['events']+=1
            if lookup(p,ranks):
                cn['covered']+=1;continue
            if any(lookup(a[:i],ranks) for i in range(4,len(p),2)):
                cn['ancestor']+=1;continue
            if not all(a[i] in ranks.get(board(a[:i]).hex(),[])[:4] for i in range(3,len(a),2)):
                cn['outside']+=1;continue
            if not reachable(p,rr,g.pins) or (board(p) in g.pins and b!=g.pins[board(p)][0]) or not V.in_area(b,p) or not check_action(rr,p,b):
                cn['rejected']+=1;continue
            sub={}
            for w in order:
                t=lookup(a+bytes([w]),ranks,True)
                if t:sub[w]=t
            missing=[w for w in order if w not in sub]
            if not missing:
                save(p,('g',b,tuple(order),sub),'join')
            elif len(missing)==1:
                ready.append(dict(prefix=seq(a),order=row['order'],missing=[co(missing[0])],kind='drain',known=False))
            else:cn['unconfirmed']+=1
        keep=[]
        for row in ready:
            a=moves(row['prefix'])
            if any(lookup(a[:i],ranks) for i in range(4,len(a),2)):
                cn['pruned']+=1;continue
            keep.append(row)
        cn['ready']=len(keep)
        require(sum(cn[k] for k in ['covered','ancestor','outside','rejected','join','ready','pruned','unconfirmed'])==len(items),'accounting')
        atomic(Z/(h+'.json'),dict(root=h,stats=dict(cn),source=sha(raw).hex(),sites=keep,joined=added,seconds=round(time.monotonic()-start,3)))
        print(h,dict(cn),flush=True)
    finally:r.close();g.close()
if __name__=='__main__':
    with ExitStack() as e:
        for key in [V.L.W/'supervisor.lock',V.L.W/'run.lock',Y/'ingest.lock']:
            f=e.enter_context(key.open('a+'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        preflight()
        require(next43.can_resume(read(C.STATE),read(MAIN/'manifest.json'),6),'wrong state')
        Z.mkdir(exist_ok=True)
        with mp.get_context('fork').Pool(3) as pool:pool.map(process,[h for h in ROOTS if not (Z/(h+'.json')).exists()])
        print('DONE')
