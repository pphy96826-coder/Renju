"""Filter side searches through current policy, rank and replay checks. No live writes."""
from focus import *
from types import SimpleNamespace
import gzip,ledger
from coverage import scope

def select(h,live):
    pending=[]
    for name in ('relay','split','focus'):
        f=X/(name+'-'+h+'.json')
        if not f.exists():continue
        z=read(f)
        require(z['root']==h and z['policy']==V.POLICY,'bad task')
        for k,g in z['graphs'].items():pending.append((name,k,g,z.get('needed',{})))
    for fn in sorted(X.glob('saved-'+h+'-*.json.gz')):
        raw=fn.read_bytes()
        require(hashlib.sha256(raw).hexdigest()==fn.name[:-8].split('-')[-1],'corrupt export')
        z=json.loads(gzip.decompress(raw))
        require(z['width']==4 and z['root']==h and z['cap']==35,'wrong export')
        for k,g in z['graphs'].items():pending.append(('saved',k,g,{}))
    # Benchmark ranks must never be imported. Only a match to existing live
    # orders allows a trial graph through.
    for fn in sorted(X.glob('v??-'+h+'-graphs.json')):
        for k,g in read(fn)['graphs'].items():pending.append(('matched',k,g,{}))
    return pending
def generate(h,tag):
    require(scoped_room(),'STOP')
    ref=V.Referee()
    live=read(V.RUN/(h+'-progress.json'))
    require(live['width']==4 and live['max_ply']==35 and live['policy']==V.POLICY,'wrong policy')
    state=SimpleNamespace(p=bytes.fromhex(h),frozen=dict(live['ranks']),r=ref,h=V.proof_pins(True))
    pool={};stats=collections.Counter();samples=[];needed={};bad=[]
    skipped=set(live['shallow'])|set(live['partials'])|set(read(T/('seeds-'+h+'.json'))['edges'])
    try:
        for src,k,g,proposed in select(h,live):
            if len(pool)>=4500:break
            if not scoped_room():raise RuntimeError('STOP')
            if k in pool or (src=='matched' and k in skipped):continue
            p=bytes(g['path'])
            require(V.board(p).hex()==k and p.startswith(state.p),'invalid board key')
            delta={}
            for kk,order in required(V,g).items():
                if live['ranks'].get(kk,[])[:len(order)]==order:continue
                if proposed.get(kk)==order and src!='matched':
                    delta[kk]=order
                else:break
            else:
                try:t,patch=ledger.stage(V,state,p,g,delta)
                except ValueError as exc:
                    stats['declined']+=1
                    if len(bad)<5:bad.append([V.seq(p),str(exc)])
                    continue
                state.frozen.update(patch);needed.update(patch)
                pool[k]=(g,delta)
                stats[src]+=1
                if src not in ('matched','saved'):
                    samples.append(dict(source=src,path=V.seq(p),nodes=len(g['nodes']),extended=len(delta)))
                continue
            stats['rank_not_present_or_changed']+=1
        require(all(state.frozen[k][:len(v)]==v for k,v in live['ranks'].items()),'old order changed')
        z=dict(scope=scope(),width=4,root=h,pool=pool)
        raw=gzip.compress(json.dumps(z,separators=(',',':')).encode(),mtime=0)
        require(len(raw)<8<<20,'index cap')
        path=X/(tag+'-'+h+'.json.gz');tmp=path.with_suffix('.new');tmp.write_bytes(raw);tmp.replace(path)
        meta=dict(root=h,source_time=live['t'],counts=dict(stats),total=len(pool),added_orders=len(needed),samples=samples,bad=bad,
                  sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))
        atomic(X/(tag+'-'+h+'.json'),meta)
        print('CATALOG',h,stats,len(needed),len(raw),flush=True)
    finally:ref.close()
def load(tag):
    index={}
    for h in ROOTS:
        info=read(X/(tag+'-'+h+'.json'));raw=(X/(tag+'-'+h+'.json.gz')).read_bytes()
        require(hashlib.sha256(raw).hexdigest()==info['sha256'],'catalog digest')
        z=json.loads(gzip.decompress(raw))
        require(z['root']==h and z['width']==4 and z['scope']==scope() and len(z['pool'])==info['total'],'catalog scope')
        index[h]=z['pool']
    return index
if __name__=='__main__':
    import multiprocessing as mp
    tag=sys.argv[1]
    with (X/(tag+'.lock')).open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with mp.get_context('fork').Pool(4) as pool:
            pool.starmap(generate,[(h,tag) for h in ROOTS])
    print(tag,'loaded',sum(map(len,load(tag).values())),flush=True)
