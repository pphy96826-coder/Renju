"""Move the re-search boundary toward the root; never equate a native score with proof."""
from layers50 import *
import solve50
def weighted(p,entries):
    limit=35-len(p)
    def key(d):
        m=d['estimate'];n=len(d['miss'])
        return (n!=0,m>limit,m+min(1.25,n*.18),n)
    return sorted(entries,key=key)
class DeepChoices(Adaptive):
    def query(self,p,ms,k=3):
        # Re-probe every unresolved tactical position, even when a stale tape has a suggestion.
        if len(p)<=self.depth+4:ms=max(ms,min(1050,1700-(len(p)-self.depth)*175))
        return super().query(p,ms,k)
    def solve(self,p,end):
        if self.lookup(p) is None:self.hints.pop(rt(p),None)
        return super().solve(p,end)
def prefer():
    solve50.select=weighted;solve50.Adaptive=DeepChoices
def roots50(f,allh=False):
    rows=read(U/'level6.json');top={}
    for row in rows:
        p=bytes.fromhex(row['p'])
        if co(p[1])!='F10' and not allh:continue
        d=pick(row)
        top[p]=p+bytes([d['b']])
    return top
def connect(f,u,p,b,ws):
    if rt(p) in f.trees:return []
    t,miss=attach(u,p,b,ws)
    if t:
        f.trees[rt(p)]=t;return []
    return miss
def small(f,labels,show=True):
    acts,_=consume(f,labels);q10={};chosen={};p8={};p6={}
    with tempfile.TemporaryDirectory(dir=U) as td:
        u=Local8(td);u.counts=Counter()
        try:
            for x in read(U/'level8.json'):
                p=bytes.fromhex(x['p'])
                if co(p[1])!='F10' or rt(p) in f.trees:continue
                opts=[]
                for d in acts[rt(p)].values():
                    b=d['a'][-1];miss=connect(f,u,p,b,d['ws'])
                    if not miss:break
                    opts.append(dict(b=b,miss=miss,estimate=d['v'],ws=d['ws']))
                if rt(p) in f.trees:continue
                d=weighted(p,opts)[0];a=p+bytes([d['b']]);chosen[p.hex()]=d;p8[rt(p)]=p
                if show:print('P8',seq(a),d['estimate'],seq(d['miss']),flush=True)
                for w in d['miss']:
                    q=a+bytes([w]);q10.setdefault(rt(q),q)
            for p,a in roots50(f).items():
                missing=connect(f,u,p,a[-1],f.rank[rt(a)])
                p6[p.hex()]=[co(w) for w in missing]
        finally:u.close()
    return q10,chosen,p6
if __name__=='__main__':
    prev(['first','second']);prefer();f=faster()
    q10,chosen,p6=small(f,['first','second'])
    print('P6',p6,flush=True)
    atomic(U/'chosen.json',dict(actions=chosen,left=p6))
    jobs=sorted(q10.values(),key=lambda q:(co(q[5])!='K8',q))
    if jobs:work(f,'probe10',jobs,{},19,2950,14)
