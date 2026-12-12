"""Check a private certificate against an immutable paused epoch, replay with the original driver and publish as one manifest update."""
from root48 import *
import gzip,shutil
END12=J/'end-12';RAW=END12/'checkpoint'/'width-v21';SEA=J/'release';C48=import47.driver
files48={'7051':'g10','7052':'root-fast'}
def merge(old,keys):
    result=dict(old);changes={}
    for k,v in keys.items():
        prev=old.get(k,[])[:4]
        require(len(v)==4 and v[:len(prev)]==prev,'rank collision '+k)
        if len(prev)<4:changes[k]=v
    result.update(changes)
    require(all(result[k][:len(v)]==v for k,v in old.items()),'prefix modified')
    return result,changes
def audit(h):
    p=bytes.fromhex(h);data=read(J/files48[h]/(h+'.json'));g=data['graph']
    old=read(RAW/(h+'-progress.json'))['ranks'];req=required(V,g)
    require(data['ranks']==req and data['cap']==35 and data['width']==4 and not data['conflict'],'profile')
    require(data['profile']==corekey().hex() and data['referee']==sha(Path('course-proof').read_bytes()).hex(),'engine')
    st,added=merge(old,req);pins=V.proof_pins(True);r=Referee()
    try:
        d=validate(g,req,corekey(),35).hex()
        require(d==data['digest'] and reachable(p,r,pins),'replay key')
        k=board(p+bytes([g['nodes'][0]['black']])).hex()
        bad={k:req[k][::-1]}
        try:merge(bad,req)
        except ValueError:pass
        else:raise AssertionError('bad order accepted')
        try:V.verify_phase(r,g,p,4,bad,pins,max_ply=35)
        except ValueError:pass
        else:raise AssertionError('driver accepted false prefix')
        n=V.verify_phase(r,g,p,4,st,pins,max_ply=35)
        require(n==data['nodes']==len(g['nodes']),'unvisited')
        obj=dict(scope=V.PHASE_SCOPE,width=4,max_ply=35,graph=g,ranks=req)
        prior=V.RUN
        try:
            V.RUN=SEA
            receipt=V.save_phase(obj)
            require(V.checked_root_receipt(r,receipt,p,4,pins),'receipt')
            require(not V.checked_root_receipt(r,receipt,p,8,pins),'scope')
        finally:V.RUN=prior
        info=dict(h=h,path=seq(p),receipt=receipt,digest=d,checks=n,ranks=len(req),added=len(added),
          width=4,cap=35,black=co(g['nodes'][0]['black']),white=list(map(co,g['nodes'][0]['order'])),bad_prefix_rejected=True,wrong_width_rejected=True)
        atomic(SEA/(h+'.json'),info)
        print('AUDIT',js(info),flush=True)
        return info
    finally:r.close()
def guard():
    rules();m=read(MAIN/'manifest.json')
    require(next43.can_resume(read(C48.STATE),m,12) and C48.allowed() and not C48.stats().get('error'),'not paused')
    require(set(m['phases']['4']['results'])==set(ROOTS) and m['phases']['4']['root_reps']==m['root_order'][:4],'roots')
    for f in ['manifest.json','supervisor.json']+[h+'-progress.json' for h in ROOTS]:
        require((MAIN/f).read_bytes()==(RAW/f).read_bytes(),'changed '+f)
    return m
def install():
    with (V.L.W/'supervisor.lock').open('a+') as sup,(V.L.W/'run.lock').open('a+') as lock:
        for l in (sup,lock):fcntl.flock(l,fcntl.LOCK_EX|fcntl.LOCK_NB)
        m=guard();original=read(RAW/'manifest.json')
        roots=m['phases']['4']['results'];writes={};rows={};judge=Referee();pins=V.proof_pins(True)
        try:
            for h in files48:
                info=read(SEA/(h+'.json'));p=bytes.fromhex(h)
                temp=SEA/info['receipt'];z=V.checked_bytes(temp)
                keys=required(V,z['graph']);name=h+'-progress.json';snap=read(RAW/name)
                require(info['digest']==validate(z['graph'],keys,corekey(),35).hex() and keys==z['ranks'],'corrupt')
                require(info['checks']==len(z['graph']['nodes']) and not roots[h].get('closed'),'counts')
                snap['ranks'],adds=merge(snap['ranks'],keys)
                require(len(adds)==info['added'] and snap['width']==4 and snap['max_ply']==35,'wrong stage')
                n=V.save_phase(z)
                require(n==info['receipt'] and V.checked_root_receipt(judge,n,p,4,pins),'driver readback')
                snap.update(hole='',best=4,t=time.time());writes[name]=snap
                rows[h]=dict(info,checked=True)
                roots[h].update(closed=True,receipt=n,checks=info['checks'],hole='',best=4,origin='solver-v48')
                print('VERIFIED',h,n,flush=True)
        finally:judge.close()
        guard()
        require(all(roots[h]==original['phases']['4']['results'][h] for h in set(ROOTS)-set(rows)),'open root touched')
        require(sum(f.stat().st_size for f in MAIN.glob('*.json'))+sum(max(0,len(js(x).encode())-(MAIN/n).stat().st_size) for n,x in writes.items())+65536<32*2**20,'size')
        marked=[]
        try:
            for n,x in writes.items():atomic(MAIN/n,x);marked.append(n)
            m['t']=time.time();atomic(MAIN/'manifest.json',m);marked.append('manifest.json')
            stats=C48.stats()
            require(stats['closed']==len(rows) and C48.allowed() and not stats['error'],'status')
            marked.append('supervisor.json');C48.save('paused',read(RAW/'supervisor.json')['reason'],12,stats)
            for n,x in writes.items():require(x==read(MAIN/n),'save')
            require(read(MAIN/'manifest.json')==m and read(C48.STATE)['closed']==len(rows),'manifest')
            atomic(SEA/'after.json',m)
            atomic(SEA/'installed.json',dict(roots=rows,before=read(RAW/'supervisor.json'),after=read(C48.STATE),utc=time.strftime('%F %T UTC',time.gmtime())))
        except BaseException:
            for n in reversed(marked):atomic(MAIN/n,read(RAW/n))
            raise
        print('INSTALLED',stats['closed'],stats['ranks'],flush=True)
if __name__=='__main__':
    SEA.mkdir(exist_ok=True);guard()
    if '--install' in sys.argv:install()
    else:
        with mp.get_context('fork').Pool(2,maxtasksperchild=1) as pool:pool.map(audit,list(files48))

