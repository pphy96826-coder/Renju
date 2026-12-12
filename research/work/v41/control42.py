"""Two versions, one immutable production checkpoint, separate lifecycle per root."""
from pathlib import Path
import sys,json,time,os,hashlib,shutil,tempfile,collections,fcntl,argparse
sys.path.insert(0,str(Path.cwd()))
import source_h8_rapfi_width_v21 as V
import source_h8_rapfi_cert_v20 as N
X=V.W/'advance-v41'
T=V.W/'coverage-v40'
sys.path.insert(0,str(T/'src'))
import transfer as TX
from recover import RecoveryNative
from coverage import atomic, require, scoped_room
ROOTS=['7061','7060','7052','7051']
CHECKPOINT=T/'before-3-1797025065660315296'
def read(p):return json.loads(p.read_text())
def copycheck(folder,rel,checks):
    path=CHECKPOINT/rel
    require(hashlib.sha256(path.read_bytes()).hexdigest()==checks[rel],'backup differs')
    dst=folder/rel
    dst.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(path,dst)
def install_copy(folder,h):
    files=read(CHECKPOINT/'hashes.json')
    for rel in files:
        if (rel.endswith('.enabled') or rel.endswith('/'+h+'-progress.json') or rel.endswith('/'+h+'-checkpoint.json') or
              rel.endswith('/backward-v27/'+h+'.json')):
            copycheck(folder,rel,files)
    V.RUN=folder/'width-v21'
    N.STATE=folder/'rapfi-source-v19'
    for name in ('warm-policy-v26-trial','author35-reverse-v30','near-v29-trial'):
        if (V.W/name).is_dir():(folder/name).symlink_to(V.W/name,target_is_directory=True)
    require(V.adaptive_active(V.RUN) and V.spine_active(V.RUN),'incomplete copy')
    return read(V.RUN/(h+'-progress.json'))
def benchmark(h,tag,seconds,folder):
    require(scoped_room(),'STOP')
    root=bytes.fromhex(h)
    base=V.Search
    if tag!='v21':
        N.Native=RecoveryNative
        base=TX.make_search(V,base,TX.load_index(V))
    if tag in ('v41','v42'):
        import finish as advance
        base=advance.adapt(V,base,export=False)
    before=install_copy(folder,h)
    # Both versions see the same stop conditions. All writes stay inside this job.
    spans=collections.Counter();history={}; initial=set()
    class Meter(base):
        def hold(self,p,z):
            if z[0]=='g':history[V.board(p)]=(p,z)
            return super().hold(p,z)
        def beats(self,p,*args,**kw):
            if not scoped_room():raise RuntimeError('STOP')
            return super().beats(p,*args,**kw)
        def cheap_children(self,a,ws):
            start=time.monotonic()
            d=super().cheap_children(a,ws)
            spans.update(white=len(ws),direct=len(d),cost=time.monotonic()-start)
            return d
    for kind in ('partials','shallow'):
        initial.update(before[kind])
    initial.update(read(T/('seeds-'+h+'.json'))['edges'])
    f=V.RUN/'backward-v27'/(h+'.json')
    if f.is_file():initial.update(read(f)['entries'])
    s=Meter(root,4,seconds,2100)
    s.trace=folder/'local-trace.json'
    start=time.monotonic();s.dead=start+seconds
    try:
        z=s.run()
        elapsed=time.monotonic()-start
        require(all(s.frozen[k][:len(a)]==a for k,a in before['ranks'].items()),'rank changed')
        r=V.Referee()
        validated={};fresh=[];stored={}
        try:
            for k,(p,t) in sorted(history.items(),key=lambda kv:len(kv[1][0])):
                require(scoped_room(),'STOP audit')
                g=V.plan_json(p,t)
                n=V.verify_phase(r,g,p,4,s.frozen,s.h,max_ply=35)
                validated[k.hex()]=n
                if k.hex() not in initial:fresh.append(k.hex())
                if n<=500 and len(stored)<1200:stored[k.hex()]=g
        finally:r.close()
        result=dict(version=tag,root=V.seq(root),cap=seconds,elapsed=elapsed,visits=s.visits,
            verified=len(validated),not_in_initial=len(fresh),closed=z['closed'],hole=z['hole'],
            ranks=len(s.frozen)-len(before['ranks']),black=s.calls,white=s.white_queries,
            counts=dict(spans),tx=dict(getattr(s,'tx',{})),extra=dict(getattr(s,'extra',{})),
            fixed_before=len(before['ranks']),shallow=len(s.shallow),best=s.best)
        atomic(X/(tag+'-'+h+'-graphs.json'),dict(verified=validated,graphs=stored,fresh=fresh))
        atomic(X/(tag+'-'+h+'.json'),result)
        print('CONTROL',result,flush=True)
    finally:s.done()
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('tag',choices=['v42'])
    ap.add_argument('h',choices=ROOTS)
    ap.add_argument('--seconds',type=int,default=180)
    a=ap.parse_args()
    name=a.tag+'-'+a.h
    with (X/(name+'.lock')).open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(not (X/(name+'.json')).exists(),'already completed')
        with tempfile.TemporaryDirectory(dir=X) as td:benchmark(a.h,a.tag,a.seconds,Path(td))

