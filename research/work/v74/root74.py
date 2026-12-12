from adapter73 import *
import adapter73,shutil
D74=Path(__file__).resolve().parent.parent
DB74=D74/'ranks.sqlite'
E11=bytes.fromhex('7040')
def live74():
    return live70() and not (D74/'STOP').exists() and shutil.disk_usage(D74).free>1024**3
def baseline():
    safe70();require(live74(),'v74 stopped')
    t=time.monotonic()
    f=actual66()
    if not DB74.exists():
        with tempfile.TemporaryDirectory(dir=D74) as td:
            path=Path(td)/'copy.sqlite'
            copy_db(DB73,path)
            try:os.link(path,DB74)
            except FileExistsError:pass
    require(not DB74.samefile(DB73),'unisolated')
    attach65(f,DB74)
    solve50.safe=seal51.live=live74;repair51.HOME51=D74
    fast55.history={};supplements(f)
    c=read(D67/'final-J7.json')['claim']
    require(c['digest']==DIGEST,'J7')
    install(f,c)
    frontier=[q.hex() for q in f.frontier()]
    require(frontier==read(DEST/'frontier.json')['paths'],'v67 drift')
    x=read(D70/'tight/claims/7040.json')
    require(x['digest']=='97e1ce29ba6be4e84e1d0e79ccb6714e01a73e5472c40bd2daa8261990bbebf3','E11 changed')
    registers(f,[x])
    (D74/'claims').mkdir(exist_ok=True)
    if not (D74/'claims/7040.json').exists():
        require(seal(x,f)==x,'E11 replay');atomic(D74/'claims/7040.json',x)
    require(read(D74/'claims/7040.json')==x,'E11 mismatch')
    qs=[bytes.fromhex(p) for p in frontier if not p.startswith(E11.hex())]
    require(len(qs)==92,'frontier')
    print('BASELINE74',len(f.trees),len(f.rank),len(qs),round(time.monotonic()-t,3),flush=True)
    return f,qs
def submit(f,name,qs,seconds,n=14,worker=ShortWorker):
    require(live74() and len(qs)==len(set(map(rt,qs)))>0,'invalid job')
    where=D74/name
    solve50.Adaptive=worker
    for i in range(3):
        if (where/'summary.json').exists():break
        try:work(f,str(where),qs,{},seconds,1200,min(n,len(qs)))
        except (TimeoutError,BrokenPipeError,RuntimeError) as e:
            print('RETRY',repr(e),flush=True)
            require(live74(),'stopped')
    require(read(where/'summary.json')['complete'] and read(where/'plan.json')['tasks']==[q.hex() for q in qs],'batch')
    stats=Counter()
    for doc in pack(str(where)):stats.update(doc['counts'])
    print('WORK74',name,dict(stats),flush=True)
if __name__=='__main__':
    f,qs=baseline()
    submit(f,'front',qs,13)
