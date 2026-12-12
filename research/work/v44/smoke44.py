"""Private proof database and checkpoints, real engines, no writes to production queues or ranks."""
from schedule44 import *
import control
def smoke(h):
    root=bytes.fromhex(h)
    with tempfile.TemporaryDirectory(dir=tmpdir) as temp:
        folder=Path(temp);old=control.install_copy(folder,h)
        s=worker(root,4,95,500);s.trace=folder/'trace.json';s.test44=True
        s.dfpn_secs=10;s.jobs44=2;s.max44=5
        s.graph.close();s.graph=Graph(4,35,dbcopy)
        try:
            first=min(s.priority44,key=lambda q:s.priority44[q][0])
            s.before()
            state=s.graph.db.execute('select status,last from task where profile=? and path=?',(s.graph.id,first)).fetchone()
            require(state and state[0] in ('open','verified') and state[1],'priority not attempted')
            require(s.gstats['dfpn_jobs'] and s.cache44.count['hits']>0 and s.r is s.cache44.raw,'cache restore')
            s.dead=time.monotonic()+5
            t=s.phase_search(root,17)
            if t:verify(s.r,root,V.plan_json(root,t),4,s.frozen,s.h,35)
            s.save(force=True)
            z=read(s.snap)
            require(all(z['ranks'][k][:len(v)]==v for k,v in old['ranks'].items()),'prefix')
            require(s.trace.parent==folder and s.snap.parent==V.RUN and s.cache.parent==N.STATE,'path')
            return h,dict(ok=True,first=seq(first),jobs=s.gstats['dfpn_jobs'],status=state[0],counts=dict(s.cache44.count),visits=s.visits)
        finally:s.exports.clear();s.done()
if __name__=='__main__':
    preflight();worker=configure44()
    control.CHECKPOINT=SOURCE
    with tempfile.TemporaryDirectory(dir=D) as td:
        tmpdir=Path(td);dbcopy=tmpdir/'sandbox.sqlite3'
        orig=Graph();dest=sqlite3.connect(str(dbcopy))
        orig.db.backup(dest);dest.close();orig.close()
        with mp.get_context('fork').Pool(4) as pool:parts=dict(pool.map(smoke,ROOTS))
    out=dict(signature=signature(),parts=parts,ok=len(parts)==4)
    atomic(D/'smoke.json',out);print(js(out))
