"""Width 4 entry point. Default is a read-only preflight, one explicit round per --run."""
import sys, os, time, json, fcntl, hashlib, shutil, argparse, multiprocessing as mp
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import source_h8_rapfi_width_v21 as V
import source_h8_rapfi_cert_v20 as N
import source_h8_width_continue_v23 as C
from coverage import BASE, require, atomic, scope, roots, GATE
import transfer as TX
from recover import RecoveryNative, parser_fault

ROOTS=[97,96,82,81]
FAULT=repr(RuntimeError(parser_fault(3500)))
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def ready():
    require(C.allowed(),'disk limit or STOP')
    require(sha(Path(V.__file__))=='0dcb778f184fddd18f156df9e6e76d14c0b2d597265be33bfe8802b877d6c216','v21 changed')
    require(mp.get_start_method()=='fork','worker initialization requires fork')
    m=C.read(V.RUN/'manifest.json')
    require(m.get('width')==4 and m['max_ply']==35 and m['root_order'][:4]==ROOTS and
            not m['phases']['4']['complete'] and m['phases']['4']['root_reps']==ROOTS and
            m['scope']==V.PHASE_SCOPE and m['policy']==V.POLICY and m['rank_policy']==V.SPINE_RULE
            and m['author_main']=='pu-author-main-fixed-v36' and V.adaptive_active(V.RUN),'unexpected policy')
    ctx=scope()
    r=V.Referee()
    try:
        sizes={p.hex():len(z['graph']['nodes']) for p,z in roots(r)}
    finally:r.close()
    index=TX.load_index(V)
    cnt=C.read(BASE/'seeds-verified.json')
    nums={}
    for w in ROOTS:
        h=bytes([112,w]).hex()
        seed=C.read(BASE/('seeds-'+h+'.json'))
        nums[h]=len(seed['edges'])
        require(seed['scope']==ctx and seed['width']==4 and seed['root']==h and
            0<nums[h]==cnt[h]['verified'],'unchecked seed map')
    tests=C.read(BASE/'recover-tested.json')
    require(tests['repeated']['calls']==2 and tests['injected']['cap']==35 and
            not tests['injected']['warm'] and tests['unrelated']['propagated'],'retry check missing')
    V.report(dict(event='v40-ready',gate=GATE,width2_nodes=sizes,positions=len(index),seeds=nums))
    return index

def install(index):
    N.Native=RecoveryNative
    V.Search=TX.make_search(V,V.Search,index)

def snapshot(folder):
    folder.mkdir(exist_ok=False)
    sums={}
    paths=[V.W/'manifest.json',V.RUN/'manifest.json',C.STATE]
    for name in ('*-progress.json','*.json.gz','*.enabled','backward-v27/*.json'):
        paths.extend(V.RUN.glob(name))
    for w in ROOTS:
        h=bytes([112,w]).hex()
        paths.append(N.STATE/(h+'-checkpoint.json'))
    for f in paths:
        dst=folder/f.relative_to(V.W)
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(f,dst)
        sums[str(dst.relative_to(folder))]=sha(dst)
        require(sums[str(dst.relative_to(folder))]==sha(f),'unstable backup')
    atomic(folder/'hashes.json',sums)
    V.report(dict(event='v40-snapshot',name=folder.name,files=len(sums)))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--run',action='store_true')
    ap.add_argument('--recover-h10',action='store_true')
    ap.add_argument('--wait-pid',type=int)
    args=ap.parse_args()
    if not args.run:
        ready()
        return
    if args.wait_pid:
        require(args.wait_pid>1 and args.recover_h10,'need H10 recovery mode')
        deadline=time.monotonic()+600
        proc=Path('/proc')/str(args.wait_pid)
        V.report(dict(event='v40-wait',pid=args.wait_pid))
        while proc.exists():
            require(C.allowed() and time.monotonic()<deadline,'stopped or wait expired')
            s=C.read(C.STATE)
            require(s['round']==2 and s['width']==4 and s['state'] in ('running','paused'),'job changed')
            time.sleep(4)
    with (V.L.W/'supervisor.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        state=C.read(C.STATE)
        m=C.read(V.RUN/'manifest.json')
        require(m['active']==0 and state['state']=='paused' and state['width']==4,'another run or stale state')
        errors={h:z['error'] for h,z in m['phases']['4']['results'].items() if z.get('error')}
        if args.recover_h10:
            require(state['round']==2 and errors=={'7052':FAULT} and state['error']==FAULT and
                    state['reason']=='该轮求解器报错，保留原断点','unknown failure')
        else:
            require(not errors and not state.get('error'),'previous error')
        install(ready())
        before=C.stats()
        n=state['round']+1
        with (V.L.W/'run.lock').open('a+') as guard:
            fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
            snapshot(BASE/('before-'+str(n)+'-'+str(time.time_ns())))
        require(C.allowed(),'disk or STOP before search')
        C.save('running','从已有断点续跑，启用 v40 子树与连续冲四复验',n,before)
        try:
            V.run(1150,2100,1)
        except BaseException:
            C.save('paused','v40 搜索异常，保留断点',n)
            raise
        after=C.stats()
        why=('v40 求解器报错，保留断点' if after.get('error') else
             '宽度 4 已封证，暂停在下一宽度' if after['width']>4 else
             'v40 本轮完成，保留断点' if C.gain(before,after) else '本轮没有新增进展，暂停')
        C.save('paused',why,n,after)
        atomic(BASE/('round-'+str(n)+'.json'),dict(before=before,after=after,reason=why))
        if after.get('error'):raise RuntimeError(after['error'])
if __name__=='__main__':main()

