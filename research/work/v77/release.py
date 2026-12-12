"""Export actual white-four strategies only. Each claim is independently replayable."""
from flow import *
from inherit import Inherit
def build(g,name,only=None):
    started=time.monotonic();selected={};parents=defaultdict(int);claims=[];sources=Counter()
    def expand(a):
        m=reply_mask(a)
        need(m is not None,'bad parent')
        # The replay reader derives all physical non-winning-square replies itself.
        B,W=mask(a[::2]),mask(a[1::2])
        f=completions(B,W)
        union=ALL&~(B|W)
        if f:union=f if f.bit_count()==1 else 0
        need(m&~union==0,'unknown obligations')
        if union&~m:parents[a]|=union&~m
        for w in bits(m):walk(a+bytes([w]))
    def walk(q):
        k=colored(q)
        if k in selected:return
        a,t,tag=g.proof(q)
        if t:
            need(colored(a)==k and guard(q,t),'leaf')
            selected[k]=[q.hex(),t,tag]
        else:
            need(colored(a[:-1])==k and guard(q,a[-1]),'action')
            p=q+bytes([a[-1]])
            selected[k]=[p.hex(),None,tag];expand(p)
        sources[tag]+=1
    for gname in TAG:
        p=ROOTS[gname];m=OLD[colored(p)];n=0
        for w in bits(ALL&~mask(p)):
            q=p+bytes([w])
            if only is not None and q not in only:continue
            if not (m>>w)&1:parents[p]|=1<<w
            elif not g.proof(q):continue
            else:walk(q)
            claims.append(q.hex());n+=1
        print(gname,n,len(selected),len(parents),flush=True)
    print('claims',len(claims),'parents',len(parents),'need',sum(m.bit_count()for m in parents.values()),flush=True)
    if not claims:return
    out=list(selected.values());seen=set(selected)
    if parents:
        src=Inherit(verify=False)
        for h,t,tag in src.iter_export(parents,seen=seen):out.append([h,t,tag]);sources[tag]+=1
    doc={'format':'seven-v77','roots':[ROOTS[g].hex()for g in TAG],'claims':claims,'proofs':out}
    dump(OUT/(name+'.json.gz'),doc)
    print('wrote',len(out),sources,time.monotonic()-started,flush=True)
if __name__=='__main__':build(load(),sys.argv[1])
