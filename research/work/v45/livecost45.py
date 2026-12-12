"""Four genuine engine calls per position, independent native sessions, counterbalanced order."""
from work45 import *
def trial(h,tag,records):
    switch(tag=='fast')
    V.RUN=MAIN;N.STATE=oldstate
    with tempfile.TemporaryDirectory(dir=A) as tmp:
        folder=Path(tmp);old=control.install_copy(folder,h)
        t0=time.monotonic()
        s=worker(bytes.fromhex(h),4,300,1000);s.trace=folder/'trace.json'
        s.dfpn_secs=0;s.flush_enabled=False;s.deep_budget=0
        try:
            s.before()
            init=time.monotonic()-t0
            s.saved_at=float('inf');s.last_beat=float('inf');s.saved_tx=float('inf');s.nextsave=float('inf')
            tape=Tape(s,records);cases=[]
            for kind in ('focus','split'):
                site=read(X/(kind+'-'+h+'.json'));a=moves(site['prefix'])
                order=s.frozen[board(a).hex()][:4]
                require(list(map(co,order))==site['order'],'anchor')
                for w in order:
                    q=a+bytes([w]);require(running(),'stop')
                    s.deadmemo.clear();s.hole=None;v=s.visits;s.dead=time.monotonic()+180
                    tape.begin(len(cases));stop=False
                    tic=time.perf_counter()
                    try:t=s.memo.get(board(q)) or s.phase_search(q,(36-len(q))//2)
                    except Limit:t=None;stop=True
                    dt=time.perf_counter()-tic
                    proof=None
                    if t:
                        g=V.plan_json(q,t)
                        verify(s.r,q,g,4,s.frozen,s.h,35);proof=sha(js(g).encode()).hex()
                    cases.append(dict(path=seq(q),requests=tape.n,stopped=stop,visits=s.visits-v,digest=proof,seconds=dt))
            require(all(s.frozen.get(k,[])[:len(v)]==v for k,v in old['ranks'].items()),'prefix')
            if tape.read:require(not tape.records,'unused tape')
            return dict(cases=cases,init=init,calls=len(tape.records),ranks=sha(js(s.frozen).encode()).hex())
        finally:s.exports.clear();s.done()

def run(h):
    parts={}
    for tag in (['old','fast'] if (ROOTS.index(h)%2==0)!=reverse else ['fast','old']):
        parts[tag]=trial(h,tag,None)
    print('PAIR',h,[(k,len(x['cases']),x['calls'],round(sum(c['seconds'] for c in x['cases']),3)) for k,x in parts.items()],flush=True)
    return parts
if __name__=='__main__':
    require(read(A/'index.json')['runtime']==runtime() and read(A/'matched.json')['passed'],'preflight')
    with (A/'work.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        control.CHECKPOINT,=Y.glob('before-5-*')
        worker=attach(live43.configure());oldstate=N.STATE
        for reverse in (False,True):
            with mp.get_context('fork').Pool(2,maxtasksperchild=1) as pool:parts=pool.map(run,ROOTS,chunksize=1)
            results={};proofs={}
            for tag in ('old','fast'):
                rows=[x for r in parts for x in r[tag]['cases']]
                require(len(rows)==len(set(x['path'] for x in rows))==32,'coverage')
                proofs[tag]={x['path']:x['digest'] for x in rows if x['digest']}
                results[tag]=dict(seconds=sum(x['seconds'] for x in rows),init=sum(x[tag]['init'] for x in parts),calls=sum(x['requests'] for x in rows),visits=sum(x['visits'] for x in rows),solved=len(proofs[tag]))
            result=dict(summary=results,parts=parts,proofs_equal=proofs['old']==proofs['fast'],reverse=reverse)
            atomic(A/('livecost-'+str(int(reverse))+'.json'),result)
            print('RESULT',results,result['proofs_equal'],flush=True)
