"""Build reusable width-4 subproofs from frozen ranked edges, deepest first."""
import os,sys,json,time,hashlib,fcntl,tempfile,collections,argparse
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import source_h8_rapfi_width_v21 as V
import source_h8_rapfi_cert_v20 as N
from stage import Referee,board,co,check_action
from focus_v1 import seq
import transfer as TX
from coverage import BASE,require,atomic,scoped_room,scope
RUN=V.RUN

def harvest(w,seconds):
    root=bytes([112,w]);tag=root.hex()
    os.environ['RENJU_ADAPTIVE_V26']='1'
    ctx=scope();idx=TX.load_index(V)
    cls=TX.make_search(V,V.Search,idx,use_seeds=False)
    live=json.loads((RUN/(tag+'-progress.json')).read_text())
    require(live['width']==4 and live['max_ply']==35 and live['policy']==V.POLICY,'unsupported snapshot')
    before=time.monotonic();log=collections.Counter()
    with tempfile.TemporaryDirectory(dir=BASE) as td:
        V.RUN=N.STATE=Path(td)
        s=cls(root,4,seconds,430);s.trace=Path(td)/'trace.json';r=Referee()
        try:
            s.frozen=live['ranks']
            fixed=s.h
            by={}
            def add(p,b):
                if not p.startswith(root) or len(p)%2 or len(p)>32 or b in p or not V.in_area(b,p):return
                if fixed.get(board(p)) and b!=fixed[board(p)][0]:return
                a=p+bytes([b]);order=s.frozen.get(board(a).hex(),[])[:4]
                if len(order)!=4 or not V.valid(a):return
                by.setdefault((board(p),b),(p,b,order))
            for z in json.loads((BASE/'extended.json').read_text())['rows']:
                a=bytes.fromhex(z['path']);add(a[:-1],a[-1])
            for h,entry in live['paths'].items():
                p=bytes.fromhex(h)
                for b in entry['black']:add(p,b)
            for h,order,_ in json.loads((BASE/'compare/cases.json').read_text()):
                a=bytes.fromhex(h);add(a[:-1],a[-1])
            stats=collections.Counter();plans={};edges={}
            for (k,b),(p,b,order) in sorted(by.items(),key=lambda v:-len(v[1][0])):
                if time.monotonic()>=s.dead:break
                if k in plans:continue
                if not log['tested']%250:
                    require(scoped_room(),'disk or STOP')
                    print(co(w),'tested',log['tested'],'solved',len(edges),flush=True)
                log['tested']+=1
                a=p+bytes([b]);sub={}
                for m in order:
                    ck=board(a+bytes([m]))
                    if ck in plans:sub[m]=plans[ck]
                need=[m for m in order if m not in sub]
                if need:sub.update(s.cheap_children(a,need))
                if len(sub)!=4:continue
                t=('g',b,tuple(order),sub)
                g=V.plan_json(p,t)
                n=V.verify_phase(r,g,p,4,s.frozen,fixed,max_ply=35)
                plans[k]=t;log['solved']+=1;stats[len(p)]+=1
                if any(t0[0]=='g' for t0 in sub.values()):log['stitched']+=1
                edges[k.hex()]=dict(p=p.hex(),b=b,order=order,n=n,
                    leaves={str(m):t0[1] for m,t0 in sub.items() if t0[0]=='v'})
            data=dict(scope=ctx,width=4,source_time=live['t'],stats=dict(log),root=tag,
                      depth=dict(stats),elapsed=round(time.monotonic()-before,2),
                      ready_edges=len(by),edges=edges)
            atomic(BASE/('seeds-'+tag+'.json'),data)
            print('HARVEST',co(w),len(by),dict(log),stats,data['elapsed'],flush=True)
        finally:s.done();r.close()
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('white',type=int,choices=[97,96,82,81])
    parser.add_argument('--seconds',type=int,default=180)
    args=parser.parse_args()
    lock=(BASE/('harvest-'+str(args.white)+'.lock')).open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    harvest(args.white,args.seconds)
