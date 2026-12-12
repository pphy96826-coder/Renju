"""Spend a full ordinary search budget after failed sibling replay, never count a timeout as negative."""
from base51 import *
from policy50 import import4
from guide50 import Guided
from audit50 import faster,prefer
from solve50 import work,pack
from waves50 import extend
import time
class Bank:
    def __init__(self,trees):
        self.new=Library({})
    def put(self,h,k,t):self.new.put(h,k,t)
    def proposals(self,q,order,limit=5):
        return self.new.proposals(q,order,limit)
class Follow(Guided):
    seconds=1.45
    tries=15
    def solve(self,p,end):
        if len(p)!=self.depth:return DeepChoices.solve(self,p,end)
        start=time.monotonic();self.left=self.tries;self.visited=set()
        self.stop=min(end,start+self.seconds)
        t=self.replay(p,None,0)
        self.counts['guide_ms']=round(1000*(time.monotonic()-start))
        if t:
            self.counts['before_engine']+=1
            return t
        self.counts['ordinary']+=1
        # Do not let an unsuccessful transfer use up the native solver's deadline.
        return DeepChoices.solve(self,p,end+time.monotonic()-start)
def warm():
    initdb();prefer();f=faster()
    waves50.live=set();import4(f)
    load50(f,read(R3/'delta.json')['inputs'])
    guide50.library=Bank(f.trees);waves50.live=set()
    return f
def runbatch(f,label,jobs,sec=13,ms=1800,n=15,follow=True):
    guard();folder=HOME51/label;solve50.Adaptive=Follow if follow else DeepChoices
    if not (folder/'summary.json').exists():work(f,str(folder),jobs,{},sec,ms,min(n,max(1,len(jobs))))
    plan=read(folder/'plan.json')
    require(plan['tasks']==[q.hex() for q in jobs] and plan['secs']==sec and plan['ms']==ms and plan['profile']==ident8(),'plan drift')
    return extend(f,str(folder))
def sections(groups,size):
    batch=[];n=0
    for g in groups:
        if n and n+len(g['paths'])>size:yield batch;batch=[];n=0
        batch.append(g);n+=len(g['paths'])
    if n:yield batch
def main():
    guard();f=warm()
    plan=read(HOME51/'impact.json');require(plan['base']==SNAP and plan['profile']==ident8(),'plan')
    groups=[x for x in plan['groups'] if x['depth']>=12]
    completed=[];counts=Counter()
    for n,section in enumerate(sections(groups,152)):
        for k in range(max(len(g['paths']) for g in section)):
            jobs=[bytes.fromhex(g['paths'][k]) for g in section if len(g['paths'])>k]
            jobs=[q for q in jobs if rt(q) not in f.trees]
            if not jobs:continue
            label=f'family-{n}-{k}';print('FAMILY',label,len(jobs),Counter(len(p) for p in jobs),flush=True)
            c=runbatch(f,label,jobs,sec=16 if not k else 13,ms=2150 if not k else 1800,follow=bool(completed))
            counts.update(c);completed.append(label)
            done=[p for g in groups for p in g['paths'] if rt(bytes.fromhex(p)) in f.trees]
            atomic(HOME51/'family.json',dict(profile=ident8(),base=SNAP,labels=completed,counts=counts,closed=done))
            print('CREDIT',len(done),'GUIDED',counts['before_engine'],flush=True)
    print('ALL DONE',len(completed),flush=True)
if __name__=='__main__':main()
