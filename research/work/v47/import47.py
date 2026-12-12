"""Merge only verified transpositions. Trial on end-10 clone, then replay on the paused graph."""
from fixed47 import *
from index45 import MAIN,next43,preflight,runtime,Y
import source_h8_width_continue_v23 as driver
import shutil
def check10():
    preflight()
    require(go() and next43.can_resume(read(driver.STATE),read(MAIN/'manifest.json'),10),'driver moved')
    require(read(OUT/'r10/completed.json')==read(Y/'round-10.json'),'round moved')
    require(read(A/'index.json')['runtime']==runtime(),'code changed')
    for h in ROOTS:
        name=h+'-progress.json'
        require(read(MAIN/name)==frozen10(h),'rank state changed')
def sig():
    specs=[HOME47/('fixed-'+h+'.json') for h in ROOTS]+[Path(__file__),END/'checkpoint/hashes.json']
    return sha(b''.join(sha(f.read_bytes()) for f in specs)).hex()
def count(g):
    return g.db.execute('select count(*) from witness where profile=? and verified=1',(g.id,)).fetchone()[0]
def merge(g,real):
    start=time.monotonic();n0=count(g)
    out=dict(before=n0,signature=sig(),roots={},live=real)
    for h in ROOTS:
        ranks=frozen10(h)['ranks'];rows=read(HOME47/('fixed-'+h+'.json'))
        require(rows['profile']==g.id.hex() and rows['tag']==h,'scope')
        r=Referee();fresh=Referee()
        try:
            results=[]
            for z in rows['items']:
                p=moves(z['path']);doc=z['graph']
                require(p[:2].hex()==h and reachable(p,r,g.pins) and go(),'not reachable')
                ids=required(V,doc);d=validate(doc,ids,g.id,35)
                require(d.hex()==z['digest'] and len(doc['nodes'])==z['nodes'] and all(ranks[k][:4]==v for k,v in ids.items()),'stale proof')
                if not real:
                    bad=dict(ids);k=next(iter(ids));bad[k]=list(reversed(bad[k]))
                    try:verify(r,p,doc,4,collections.ChainMap(bad,ranks),g.pins,35)
                    except ValueError:pass
                    else:raise ValueError('accepted swapped rank')
                code=g.put(r,p,doc,ranks,'v47-frozen',queue=True)
                require(code==d,'insert mismatch')
                loaded=g.unpack(d,p)
                n=verify(fresh,p,loaded,4,ranks,g.pins,35)
                require(validate(loaded,required(V,loaded),g.id,35)==d,'reload failed')
                results.append(dict(path=seq(p),id=d.hex(),nodes=n))
            out['roots'][h]=results
            print('REPLAY',h,len(results),count(g)-n0,flush=True)
        finally:fresh.close();r.close()
    require(g.db.execute('pragma integrity_check').fetchone()==('ok',) and not g.db.execute('pragma foreign_key_check').fetchone(),'database')
    out.update(after=count(g),seconds=time.monotonic()-start,passed=True)
    return out
def do(real):
    check10()
    with tempfile.TemporaryDirectory(dir=HOME47) as tmp:
        if not real:
            f=Path(tmp)/'graph.db'
            shutil.copyfile(END/'graph.sqlite3',f);g=IndexedGraph(4,35,f)
        else:
            z=read(HOME47/'trial.json')
            require(z['passed'] and z['signature']==sig() and not z['live'],'no private replay')
            g=IndexedGraph()
            require(count(g)==z['before'],'unexpected graph state')
        try:out=merge(g,real)
        finally:g.close()
        if real:require(out['roots']==z['roots'] and out['after']==z['after'],'different roots')
        atomic(HOME47/('installed.json' if real else 'trial.json'),out)
        print('COMPLETE',real,out['before'],out['after'],out['seconds'])
if __name__=='__main__':
    with (V.L.W/'supervisor.lock').open('a+') as l,(V.L.W/'run.lock').open('a+') as m:
        for f in [l,m]:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        do('--install' in sys.argv)
