"""Fixed-parent paired benchmark with identical root replies and finite deep search."""
import os,json,sys,time,random,tempfile
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from coverage import BASE,require,atomic,scoped_room,V,board,Referee
import source_h8_rapfi_cert_v20 as N
import transfer as TX
RUN=V.RUN
def bench(w):
    root=bytes([112,w])
    rng=random.Random(877+w)
    allcases=json.loads((BASE/'compare/cases.json').read_text())
    tasks=[]
    for g in ('overlap','recent'):
        rows=[(bytes.fromhex(h),order,g) for h,order,group in allcases if h.startswith(root.hex()) and group==g]
        if rows:tasks+=rng.sample(rows,6 if w in (96,97) else 12)
    rng.shuffle(tasks)
    os.environ['RENJU_ADAPTIVE_V26']='1'
    idx=TX.load_index(V);cls=TX.make_search(V,V.Search,idx,use_seeds=False)
    ranks=json.loads((RUN/(root.hex()+'-progress.json')).read_text())['ranks']
    r=Referee();log=[]
    jobs=[('base',V.Search),('tx',cls)]
    try:
        for tag,runner in (jobs if w%2 else jobs[::-1]):
            with tempfile.TemporaryDirectory(dir=BASE) as td:
                V.RUN=N.STATE=Path(td)
                s=runner(root,4,120,1550);s.trace=Path(td)/'trace.json'
                s.frozen=dict(ranks);s.cautious=False
                try:
                    for a,order,group in tasks:
                        require(scoped_room(),'STOP')
                        require(s.frozen[board(a).hex()][:4]==order,'prefix changed')
                        s.deadmemo.clear()
                        start=time.monotonic();s.dead=start+3.0
                        calls=s.calls;white=s.white_queries
                        sub={w:t for w,t in s.cheap_children(a,order).items() if s.short_leaf(a+bytes([w]),t)}
                        fast=len(sub)
                        for m in order:
                            if m in sub:continue
                            p=a+bytes([m])
                            t=s.phase_search(p,(36-len(p))//2)
                            if not t:break
                            sub[m]=t
                        n=0
                        if len(sub)==4:
                            g=V.plan_json(a[:-1],('g',a[-1],tuple(order),sub))
                            n=V.verify_phase(r,g,a[:-1],4,s.frozen,s.h,max_ply=35)
                        log.append(dict(run=tag,path=a.hex(),group=group,elapsed=time.monotonic()-start,fast=fast,checks=n,black=s.calls-calls,white=s.white_queries-white))
                        atomic(BASE/('paired-'+root.hex()+'.json'),log)
                finally:s.done()
    finally:r.close()
if __name__=='__main__':bench(int(sys.argv[1]))
