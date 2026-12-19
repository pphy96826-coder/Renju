"""Optional prior from the same Renju engine used in the Black search.
Export orders and candidate continuations only. Neither mate scores nor
principal variations are obligations or proof records.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from contextlib import ExitStack
import threading,time,sys,argparse,json
from collections import Counter
from live.rapfi_h8_bench_bridge import Deep
from defense import parsed,encode,digest,need,atomic
from check import cell
from harvest import legal
from bank import canonical
from queue33 import rows

def export(records,dest,horizons):
    ranks={};counts=Counter()
    for r in records:
        q=parsed(r['head'])
        for i,c in enumerate(r['options']):
            h=q
            for a,p in enumerate(parsed(c['line'])):
                if p in h or len(h)>=33:break
                if not legal(h+(p,)):break
                if len(h)%2 and (a or not i):
                    k=canonical(h,0)
                    merit=(-a,-i,c['depth'],r['budget'])
                    if k not in ranks or ranks[k][0]<merit:ranks[k]=(merit,h,p)
                h=h+(p,)
    lines=[]
    for a,h,w in ranks.values():
        for t in horizons:
            if len(h)+4>t:continue
            lines.append(' '.join(map(str,((t-len(h))//2,1,w,*h))))
            counts[t]+=1
    atomic(dest,''.join(l+'\n'for l in lines).encode())
    print('move suggestions',dict(counts),flush=True)

def shortlist(q,tab):
    # A negative record prunes suggestions only. The verifier uses no masks.
    if tab is None or len(q)%2==0:return None
    from book_probe import allowed
    return allowed(q,tab)

def run(a):
    tab=None
    if getattr(a,'mask',None):
        from book_pressure import masks
        tab=masks([a.mask],a.deadline,3)
    wanted={}
    for src in a.input:
        for s in src.read_text().splitlines():
            if not s:continue
            q=parsed(s);need(3<=len(q)<=29 and legal(q),'expected a live prefix')
            wanted.setdefault(canonical(q,0),q)
    a.out.mkdir(exist_ok=False,parents=True)
    opts=dict(input=len(wanted),exe=digest(a.exe.read_bytes()),depth_cap=a.game_cap,budget=a.budget,
        n=a.n,msec=a.msec,jobs=a.jobs,rule=4)
    if tab is not None:
        opts.update(mask=digest((a.mask/'survivors.txt').read_bytes()),through=a.deadline)
    atomic(a.out/'settings.json',(json.dumps(opts,indent=1)+'\n').encode())
    tls=threading.local();lock=threading.Lock();results=[];begin=time.time()
    with ExitStack()as stack,(a.out/'trials.jsonl').open('x')as f:
        def attempt(q):
            if not hasattr(tls,'e'):
                with lock:
                    tls.e=Deep(a.exe);stack.callback(tls.e.close)
                    if a.game_cap:tls.e.game_ply_cap=a.game_cap
            start=time.time()
            allowed=shortlist(q,tab)
            out=tls.e.query(bytes(q),a.n,a.msec,a.budget,allowed=allowed)
            chosen=[];seen=set()
            for r in out:
                m=r['move']
                if m not in q and (allowed is None or m in allowed) and m not in seen and 0<=m<225 and r['pv'] and r['pv'][0]==m:
                    seen.add(m)
                    chosen.append(dict(move=cell(m),eval=r['eval'],depth=r['depth'],selective=r['sel'],line=encode(r['pv'][:16])))
            return dict(head=encode(q),options=chosen,seconds=round(time.time()-start,4),budget=a.budget)
        def task(q):
            # Ranking runs outside the proof checker. A failed process loses
            # at most this hint, not the other completed analyses in a batch.
            for i in range(3):
                try:return attempt(q)
                except (TimeoutError,OSError,RuntimeError)as exc:
                    code=None
                    if hasattr(tls,'e'):
                        child=tls.e
                        del tls.e
                        code=child.p.poll()
                        child.close()
                    print('retry rank',encode(q),i+1,code,type(exc).__name__,str(exc)[:96],file=sys.stderr,flush=True)
                    time.sleep(0.6*(i+1))
            return dict(head=encode(q),options=[],budget=0,seconds=0,error='ranking unavailable')
        with ThreadPoolExecutor(max_workers=a.jobs)as pool:
            for ftr in as_completed([pool.submit(task,q)for q in wanted.values()]):
                r=ftr.result();results.append(r)
                print(json.dumps(r,separators=(',',':')),file=f,flush=True)
                print(r['head'],[(v['move'],v['eval'])for v in r['options'][:3]],flush=True)
    export(results,a.out/'hints.txt',a.through)
    print('unavailable',sum(1 for r in results if 'error'in r),flush=True)
    print('analysed',len(results),'s',round(time.time()-begin,1),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe',type=Path);p.add_argument('out',type=Path)
    p.add_argument('input',type=Path,nargs='+')
    p.add_argument('--mask',type=Path)
    p.add_argument('--deadline',type=int,choices=(29,31,33),default=31)
    p.add_argument('--through',nargs='+',type=int,default=[29,31,33]);p.add_argument('--game-cap',type=int,default=0)
    for k,v in dict(n=5,budget=700000,msec=4600,jobs=8).items():p.add_argument('--'+k,type=int,default=v)
    run(p.parse_args())
