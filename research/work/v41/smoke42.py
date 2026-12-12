"""Exercise import and corrupted orders in per-worker copies of the current run."""
from live42 import *
import copy
def smoke(h):
    live=read(V.RUN/(h+'-progress.json'))
    with tempfile.TemporaryDirectory(dir=X) as d:
        folder=Path(d);install_copy(folder,h)
        atomic(V.RUN/(h+'-progress.json'),live)
        s=V.Search(bytes.fromhex(h),4,95,150)
        s.trace=folder/'isolate.json'
        s.enabled=True
        try:
            old=dict(s.frozen)
            s.before()
            require(bool(s.memo),'no supplemental witnesses')
            count=len(s.memo)
            row=next(g for g,patch in s.pool.values() if 'white' in g['nodes'][0] and (V.board(bytes(g['path'])) in s.memo))
            p=bytes(row['path']);b=row['nodes'][0]['black'];k=V.board(p+bytes([b])).hex()
            previous=s.frozen[k];s.frozen[k]=list(reversed(previous))
            try:ledger.stage(V,s,p,row,{})
            except ValueError:pass
            else:raise AssertionError('accepted changed order')
            s.frozen[k]=previous
            fake=copy.deepcopy(row)
            fake['nodes'][0]['white'].pop(str(previous[0]))
            try:ledger.stage(V,s,p,fake,{})
            except ValueError:pass
            else:raise AssertionError('accepted missing white')
            hit=s.phase_search(p,(36-len(p))//2)
            require(bool(hit),'memo miss')
            g=V.plan_json(p,hit)
            n=V.verify_phase(s.r,g,p,4,s.frozen,s.h,max_ply=35)
            require(n>0 and all(s.frozen[k][:len(v)]==v for k,v in old.items()),'old rank changed')
            s.save(force=True);fresh=read(s.snap)
            require(all(fresh['ranks'][k][:len(v)]==v for k,v in old.items()),'saved prefix')
            result=dict(tag=tag,digest=read(X/(tag+'-'+h+'.json'))['sha256'],prefix=True,negative=True,verified=n,
                        test=V.seq(p),memo=count,old_ranks=len(old),extended=len(s.frozen)-len(old),extra=dict(s.extra))
            atomic(X/('smoke-'+h+'.json'),result);print(h,result,flush=True)
        finally:
            s.exports.clear();s.done()
if __name__=='__main__':
    import multiprocessing as mp
    tag=sys.argv[1]
    V.Search=runner(tag)
    with mp.get_context('fork').Pool(4) as pool:
        pool.map(smoke,ROOTS)
    print('ALL OK')
