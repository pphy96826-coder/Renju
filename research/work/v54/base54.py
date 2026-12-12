"""Private search over restored v53, with independent frozen ranks and explicit stop checks."""
from pathlib import Path
import sys
HOME54=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME54.parent/'solver-v53'/'src'))
from reload53 import *
import base53,repair51
from salvage53 import updates
from and50 import Waves
HASH53='6078c9335292d126e1cfde36396855373b5b395c47bd39cd1a1e8296d234fffc'
DB54=HOME54/'order.sqlite'
def live54():return live53() and not (HOME54/'STOP').exists()
def guard54():
    guard53()
    require(live54() and read(HOME53/'current.json')['sha256']==HASH53 and sha((HOME53/'result/delta.json').read_bytes()).hex()==HASH53,'v53 lineage')
    require(sha((HOME53/'result/frontier.json').read_bytes()).hex()=='0d612efa4824ec39917d18d86da6dfc1fd665de1fc28d062c4e1c171366e5b99','frontier')
def restore54():
    guard54();prefer()
    with (HOME54/'init.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if not DB54.exists():
            tmp=DB54.with_suffix('.new')
            with sqlite3.connect(DB53.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(tmp) as dst:src.backup(dst)
            src.close();dst.close();tmp.replace(DB54)
    base53.DB53=DB54
    f=resume53()
    require(repair8.STORE==DB54 and seed50.stitch8.STORE==DB54,'wrong db')
    solve50.safe=live54;seal51.live=live54
    repair51.HOME51=HOME54
    return f
def name54(name):return '../solver-v54/'+name
def focus():
    f=restore54();grow(f);waves50.live=set()
    prior=read(HOME53/'anchor.json');history=[name53(n) for n in prior['ingested']+prior['labels']]
    want={bytes.fromhex(p) for p in prior['todo']}
    require(want<=set(f.frontier()) and len(want)==3,'missing targets')
    choices={bytes.fromhex(x['p']):x['options'] for x in read(HOME53/'six.json')['rows'] if bytes.fromhex(x['p']) in want}
    claims={};labels=[]
    with tempfile.TemporaryDirectory(dir=HOME54) as tmp:
        u=Local8(tmp);u.counts=Counter()
        try:
            w=Waves(f,u,history);guide50.library=Rich(f.trees)
            for p,opts in choices.items():
                for x in opts:
                    a=p+bytes([x['b']]);require(x['ws']==f.rank[rt(a)][:8],'rank')
                    w.actions[rt(p)][x['b']]=dict(a=a,v=x['estimate'],ws=x['ws'])
            budgets=[(12,2200,70),(14,2450,72),(15,2950,64),(16,3450,57),(20,4200,55),(23,4800,46),(26,5400,38)]
            for i in range(len(budgets)+1):
                guard54();todo={}
                for p in sorted(want):
                    if rt(p) in claims:continue
                    tail=w.expand(p,1)
                    if tail:todo[p.hex()]=[q.hex() for q in tail]
                    else:
                        z=u.lookup(p);claims[rt(p)]=u.issue(p,z);f.trees[rt(p)]=z
                        print('JOIN',seq(p),claims[rt(p)]['nodes'],flush=True)
                issued='focus-issued'+str(i);repair51.receipt(claims,issued)
                atomic(HOME54/'focus.json',dict(base=HASH53,profile=ident8(),history=history,todo=todo,labels=labels+[issued]))
                print('FOCUS',i,len(claims),[(seq(bytes.fromhex(h)),len(q)) for h,q in todo.items()],flush=True)
                if not todo or i==len(budgets):break
                sec,ms,cap=budgets[i];tasks=schedule(dict(todo=todo),[n for n in history if 'issued' not in n]+[name54(n) for n in labels],sec,ms,cap)
                if not tasks:break
                tag='focus-work'+str(i);runbatch(f,str(HOME54/tag),tasks,sec,ms,9,True)
                labels.append(tag);updates(w,f,[name54(tag)])
            print('END FOCUS',len(claims),flush=True)
        finally:u.close()
if __name__=='__main__':focus()

