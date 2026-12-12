"""Estimate the cost of short native queries plus line hints on previously untouched leaves of the residual proof plan."""
from pathlib import Path
import sys
HOME58=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME58.parent/'solver-v57'/'src'))
from share57 import *
import plan55
def live58():return live57() and not (HOME58/'STOP').exists()
def guard58():
    guard57();require(live58(),'stopped')
class Tape(Shared):
    def probe(self,p,ms):
        if len(p)==self.depth:limit=148 if len(p)<=12 else 112
        elif len(p)<=self.depth+4:limit=92
        else:limit=52
        return super().probe(p,min(limit,ms))
    def visit(self,p,end,donor,pv,depth):
        if depth and not pv and not self.lookup(p):
            hint=self.hints.get(rt(p))
            if hint:
                valid=[b for b,value in hint.items() if b not in p and V.in_area(b,p) and (value>=1000 or 0<=value<=35-len(p))]
                if valid:
                    m=min(valid,key=lambda b:(-hint[b] if hint[b]>=1000 else hint[b],b))
                    pv=[m];self.counts['tape_offer']+=1
        return super().visit(p,end,donor,pv,depth)
def prepare(f,u):
    w=ParallelPlan(f,u);history56(f,w)
    prev=plan55.supplements
    try:
        # Immutable rank snapshot already loaded, do not rescan the same SQLite file per archive.
        plan55.supplements=lambda obj:require(obj is f,'wrong forest')
        for folder in (HOME56,HOME57):
            for n in read(folder/'joint.json')['inputs']:w.ingest(str(folder/n))
    finally:plan55.supplements=prev
    return w
def split(f,w):
    d=read(HOME57/'joint.json');spec=read(S56/'next.json')['groups']
    require(d['base']==HASH56 and d['profile']==ident8(),'lineage')
    eligible={}
    for group in spec:
        for p,i in zip(group['paths'],group['indices']):
            if p not in d['todo'] or i<4:continue
            for h in d['todo'][p]:
                q=bytes.fromhex(h);k=rt(q)
                if len(q)>28 or k in f.trees or w.tried[k] or k in w.actions:continue
                eligible.setdefault(k,(q,p))
    rows=sorted(eligible.values(),key=lambda v:sha(b'tempo-58'+v[0]))[:80]
    require(len(rows)==80,'short sample')
    parts=[rows[::2],rows[1::2]]
    return dict(base=HASH56,joint=sha((HOME57/'joint.json').read_bytes()).hex(),profile=ident8(),count=len(eligible),
                parts=[[[q.hex(),p] for q,p in part] for part in parts])
def main():
    guard58();f=restore57()
    for _ in range(140):
        if (HOME57/'joint.json').exists():break
        guard58();time.sleep(2)
    else:raise RuntimeError('not finished')
    # Use independent copies including the same frozen higher-level ranks.
    db=HOME58/'sample.sqlite'
    if not db.exists():copy_db(DB57,db)
    repair8.STORE=seed50.stitch8.STORE=db;supplements(f)
    apply(f,[str(HOME57/'joint-issued')]);grow(f)
    with tempfile.TemporaryDirectory(dir=HOME58) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=prepare(f,u);layout=split(f,w)
        finally:u.close()
    target=HOME58/'sample.json'
    if not target.exists():atomic(target,layout)
    require(read(target)==layout,'sample drift')
    solve50.safe=live58
    for j,method in enumerate([Shared,Tape,Tape,Shared]):
        guard58();idx=j//2;tag='pair-'+str(j);dest=HOME58/tag
        db2=HOME58/(tag+'.sqlite')
        if not db2.exists():copy_db(db,db2)
        repair8.STORE=seed50.stitch8.STORE=db2
        solve50.Adaptive=method
        tasks=[bytes.fromhex(p) for p,h in layout['parts'][idx]]
        if not (dest/'summary.json').exists():work(f,str(dest),tasks,{},5,450,10)
        data=read(dest/'summary.json');require(data['complete'],'interrupted')
        stats=Counter()
        for item in pack(str(dest)):
            for key in ['tape_offer','query_ms','root_probe','root_sibling','pv_ok','restarted','deferred']:stats[key]+=item['counts'].get(key,0)
        print('MEASURE',j,method.__name__,data['stats'],data['seconds'],stats,flush=True)
    print('END PAIRED',flush=True)
if __name__=='__main__':main()
