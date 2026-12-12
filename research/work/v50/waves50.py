"""Sibling waves in frozen reply order. Coordinator ingests only positive certificates."""
from guide50 import *
import guide50
from collections import defaultdict
AB=['guided-a','guided-b','base-a','base-b']
class Scout(Guided):
    guide_only=True
    tries=17
    seconds=1.6
    def replay(self,p,via,depth):
        t=super().replay(p,via,depth)
        if depth==0 and t and 'donor' in self.counts:
            s=self.counts['donor'];src=rt(p[:-1]+bytes([s]))
            if src in live and self.counts.get('won_strong') and not self.counts.get('won_rotated'):
                self.counts['fresh_sibling']=1
        return t
def plan_order(rows):
    # Even if paths transpose, all immediate siblings wait for earlier pending
    # siblings of the same exact parent. No weaker-rank barrier within a wave.
    groups=defaultdict(list)
    for x in rows:
        p=bytes.fromhex(x['q'])
        groups[rt(p[:-1])].append(x)
    tiers=defaultdict(list)
    for siblings in groups.values():
        ordered=sorted(siblings,key=lambda x:x['r'][-1])
        require(len({x['r'][-1] for x in ordered})==len(ordered),'duplicated sibling')
        for index,d in enumerate(ordered):tiers[index].append(d)
    return [[x['q'] for x in sorted(tiers[i],key=lambda x:(x['r'],-x['closure'],x['q']))] for i in range(len(tiers))]
def extend(f,label):
    # Each task already passed issue(). Check graph digest, anchor and rank binding on receipt.
    supplements(f);n=0;codes=Counter()
    for x in pack(label):
        codes.update(x['counts'])
        for row in x['proofs']:
            g=row['graph'];q=bytes(g['path']);r=required(V,g)
            require(q.startswith(bytes.fromhex(x['path'])) and validate8(g,r,repair8.profile,35).hex()==row['digest'] and row['nodes']==len(g['nodes']),'task hash')
            require(all(f.rank[(q[:2].hex(),bytes.fromhex(k))][:8]==v for k,v in r.items()),'unfrozen')
            def walk(a,t):
                k=rt(a)
                if k in live:return
                if k not in f.trees:
                    f.trees[k]=t;guide50.library.put(*k,t);live.add(k)
                if t[0]=='g':
                    for w,y in t[3].items():walk(a+bytes([t[1],w]),y)
            walk(q,V.from_json(g));n+=1
    codes.pop('donor',None)
    print('MERGE',label,n,len(live),dict(codes),flush=True)
    return dict(codes)
def sweep():
    global live
    checks();prefer();solve50.Adaptive=Scout;live=set();f=faster();guide50.library=Library(f.trees)
    for name in AB:extend(f,name)
    incoming=read(U/'transfer.json');require(incoming['profile']==ident8(),'profile')
    rows=incoming['rows']
    require(len(rows)==len(set(rt(bytes.fromhex(x['q'])) for x in rows))==1424,'frontier')
    tiers=plan_order([x for x in rows if rt(bytes.fromhex(x['q'])) not in f.trees])
    meta=dict(profile=ident8(),waves=tiers,seed=AB,frozen='local-index-ascending',selected=sum(map(len,tiers)))
    if (U/'waves.json').exists():require(read(U/'waves.json')==meta,'changed plan')
    else:atomic(U/'waves.json',meta)
    print('WAVES',list(map(len,tiers)),flush=True)
    counts=Counter();labels=[]
    for j,tier in enumerate(tiers):
        checks();label=f'relay-{j}';labels.append(label)
        jobs=[q for q in map(bytes.fromhex,tier) if rt(q) not in f.trees]
        if not (U/label/'summary.json').exists():work(f,label,jobs,{},3,1000,min(14,max(1,len(jobs))))
        counts.update(extend(f,label))
        atomic(U/'wave-progress.json',dict(profile=ident8(),labels=labels,added=len(live),counts=counts))
    print('END',labels,counts,flush=True)
if __name__=='__main__':sweep()
