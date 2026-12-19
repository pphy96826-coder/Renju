"""Finite, positive-only Black counter search at selected H9 bottlenecks.
Every certificate is replayed over the complete White move set.
SPDX-License-Identifier: GPL-3.0-only
"""
from h9_black_audit import *
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from live.rapfi_h8_bench_bridge import Deep
from h9_resources import safe_jobs
import threading
from collections import Counter

def pending(q):
    return [h for h in children(q) if not dest(h).exists()]
def fold(front):
    done=set()
    for q in sorted(front,key=len,reverse=True):
        if dest(q[:-1]).is_file() or pending(q):continue
        # Only complete, nonterminal nodes can join. No score here.
        need(legal(q) and len(q)%2==1 and len(q)<32,'bad attacking move')
        dump(q[:-1],dict(head=encode(q[:-1]),black=q[-1]))
        done.add(q)
    return done

def run_case(file,jobs,limit,rounds,width,beam,scorecap,threshold):
    roots=[parsed(z)for z in P(file).read_text().splitlines()if z.strip()]
    need(all(7<=len(q)<=29 and len(q)%2 and legal(q) and q[:2]==(112,97)for q in roots),'invalid targets')
    folder.mkdir(exist_ok=True)
    until=time.monotonic()+limit
    todo=dict.fromkeys(roots);ranked={};tested={};tls=threading.local()
    seen=set();outcomes=set();pending_count=Counter()
    def carry():
        for q in roots:
            if q in outcomes:continue
            if not pending(q):
                export(q);outcomes.add(q)
    def alive(q):
        return all(not dest(q[:j]).exists() for j in range(6,len(q),2))
    with ExitStack()as ctx:
        pool=ctx.enter_context(ProcessPoolExecutor(jobs))
        ranks=ctx.enter_context(ThreadPoolExecutor(min(5,jobs)))
        # Start process workers before creating the first ranking engine.
        def evaluate(h):
            vals=[]
            for trial in range(3):
                try:
                    if not hasattr(tls,'worker'):
                        tls.worker=Deep('rapfi-build/pbrain-rapfi');ctx.callback(tls.worker.close)
                        tls.worker.game_ply_cap=33
                    vals=tls.worker.query(bytes(h),width,7500,scorecap)
                    break
                except (RuntimeError,TimeoutError,OSError)as exc:
                    print('rank unavailable',trial,encode(h),str(exc)[:64],flush=True)
                    if hasattr(tls,'worker'):
                        tls.worker.close()
                        del tls.worker
                    time.sleep(1+trial)

            options=[]
            for m in vals:
                b=m['move'];v=m.get('eval')or ''
                if b in h or not 0<=b<225 or not legal(h+(b,)):continue
                if v.startswith('+M') and v[2:].isdigit() and int(v[2:])<=33-len(h):
                    options.append((b,int(v[2:])))
            return options
        for rnd in range(rounds):
            if time.monotonic()>=until or len(outcomes)==len(roots):break
            limit_now,_=safe_jobs(jobs,62000000000)
            if limit_now<jobs:print('resource checkpoint');break
            fold(todo);carry()
            active=[q for q in todo if alive(q)]
            if not active:break
            # Process one layer of verified Black attacks, then inspect
            # remaining White moves. Rank deeper attacks at the hard points.
            fresh=[q for q in active if q not in seen]
            if len(fresh)>beam:fresh=fresh[:beam]
            seen.update(fresh)
            for cap,max_left in [(190000,225),(2100000,25),(5200000,3)]:
                req=[]
                for q in fresh:
                    a=pending(q)
                    if len(a)<=max_left:
                        req.extend((h,cap,-1)for h in a)
                if req and time.monotonic()<until:
                    calls=list(pool.map(solve,req,chunksize=2 if len(req)>100 else 1))
            fold(todo);carry()
            need_rank=[]
            active=[q for q in todo if alive(q)and q in seen]
            for q in sorted(active,key=lambda x:(len(pending(x)),-len(x))):
                a=pending(q)
                if len(a)>threshold or len(q)>=29:continue
                for h in a:
                    if h not in ranked and legal(h) and len(need_rank)<beam:need_rank.append(h)
            if need_rank and time.monotonic()<until:
                for h,moves in zip(need_rank,ranks.map(evaluate,need_rank)):
                    ranked[h]=moves
                try_locked=[(h,1600000,ranked[h][0][0])for h in need_rank if ranked[h]]
                if try_locked:list(pool.map(solve,try_locked))
                fold(todo);carry()
            added=0;opts=[]
            for q in active:
                if not alive(q):continue
                a=pending(q)
                if len(a)>threshold:continue
                for h in a:
                    if h not in ranked:continue
                    for i,(b,dist) in enumerate(ranked[h]):
                        line=h+(b,)
                        if line in todo:continue
                        if i and any(x[:-1]==h and x not in seen for x in todo):continue
                        opts.append((i,len(a),dist,-len(h),line));break
            for *_,line in sorted(opts)[:beam]:
                todo[line]=None;added+=1
            print('round',rnd+1,'front',len(todo),'tested',len(fresh),'ranked',len(need_rank),'new',added,'roots',
                  [(encode(q[5:]),len(pending(q)))for q in roots],flush=True)
            if not added and not need_rank and not any(q not in seen and alive(q)for q in todo):break
    fold(todo);carry()
    save=P(file+'.open.json')
    atomic(save,json.dumps({encode(q):[encode(h)for h in pending(q)]for q in todo if alive(q)},separators=(',',':')).encode())
    print('finished',len(outcomes),len(roots),len(todo),flush=True)
if __name__=='__main__':run_case(sys.argv[1],*map(int,sys.argv[2:]))
