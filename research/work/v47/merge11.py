"""Replay against frozen prefixes plus compatible private extensions. Do not edit the checkpoint."""
from back11 import *
import shutil
rank47.END=E11
def sig():
    specs=[PUB/('candidates-'+h+'.json') for h in ROOTS]+[Path(__file__),E11/'checkpoint/hashes.json']
    return sha(b''.join(sha(f.read_bytes()) for f in specs)).hex()
def count(g):
    return g.db.execute('select count(*) from witness where profile=? and verified=1',(g.id,)).fetchone()[0]
def merge(g,real):
    start=time.monotonic();n0=count(g)
    out=dict(before=n0,signature=sig(),roots={},live=real)
    for h in ROOTS:
        ranks=rank47.frozen10(h)['ranks'];rows=read(PUB/('candidates-'+h+'.json'))
        require(rows['profile']==g.id.hex() and rows['tag']==h,'scope')
        r=Referee();fresh=Referee()
        try:
            results=[]
            base=dict(ranks);patch=rows['pending']
            require(all(len(ranks.get(k,[]))<4 and ranks.get(k,[])==v[:len(ranks.get(k,[]))] for k,v in patch.items()),'changed prefix')
            ranks.update(patch)
            for z in rows['items']+rows['compatible']:
                p=moves(z['path']);doc=z['graph']
                require(p[:2].hex()==h and reachable(p,r,g.pins) and go(),'not reachable')
                ids=required(V,doc);d=validate(doc,ids,g.id,35)
                require(d.hex()==z['digest'] and len(doc['nodes'])==z['nodes'] and all(ranks[k][:4]==v for k,v in ids.items()),'stale proof')
                if not real and ids:
                    bad=dict(ids);k=next(iter(ids));bad[k]=list(reversed(bad[k]))
                    try:verify(r,p,doc,4,collections.ChainMap(bad,ranks),g.pins,35)
                    except ValueError:pass
                    else:raise ValueError('accepted swapped rank')
                code=g.put(r,p,doc,ranks,'v47-recovered',queue=True)
                require(code==d,'insert mismatch')
                loaded=g.unpack(d,p)
                n=verify(fresh,p,loaded,4,ranks,g.pins,35)
                require(validate(loaded,required(V,loaded),g.id,35)==d,'reload failed')
                results.append(dict(path=seq(p),id=d.hex(),nodes=n))
            require(all(ranks.get(k,[])[:len(v)]==v for k,v in base.items()),'old rank')
            out.setdefault('extensions',{})[h]=len(patch)
            out['roots'][h]=results
            print('REPLAY',h,len(results),count(g)-n0,flush=True)
        finally:fresh.close();r.close()
    require(g.db.execute('pragma integrity_check').fetchone()==('ok',) and not g.db.execute('pragma foreign_key_check').fetchone(),'database')
    out.update(after=count(g),seconds=time.monotonic()-start,passed=True)
    return out
def do(real):
    stop11()
    with tempfile.TemporaryDirectory(dir=PUB) as tmp:
        if not real:
            f=Path(tmp)/'graph.db'
            shutil.copyfile(E11/'graph.sqlite3',f);g=IndexedGraph(4,35,f)
        else:
            z=read(PUB/'trial.json')
            require(z['passed'] and z['signature']==sig() and not z['live'],'no private replay')
            g=IndexedGraph()
            require(count(g)==z['before'],'unexpected graph state')
        try:out=merge(g,real)
        finally:g.close()
        if real:require(out['roots']==z['roots'] and out['after']==z['after'],'different roots')
        atomic(PUB/('installed.json' if real else 'trial.json'),out)
        print('COMPLETE',real,out['before'],out['after'],out['seconds'])
if __name__=='__main__':
    with (V.L.W/'supervisor.lock').open('a+') as l,(V.L.W/'run.lock').open('a+') as m:
        for f in [l,m]:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        do('--install' in sys.argv)

