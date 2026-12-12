"""Early backjump trigger. A low score interrupts an attempt, never certifies a loss."""
from jump64 import *
def trigger64(u,q,score_after,*,confirmed_drop=False,refutation=False):
    require(len(q)%2==0,'black perspective only')
    low=score_after is not None and score_after<.50
    if not (low or confirmed_drop or refutation):return None
    where=next(anchors(u,q),None)
    if not where:return dict(reason='no-eligible-anchor',low=low)
    p,b,skip=where
    return dict(p=p.hex(),exclude=[b],skipped=skip,low=low,drop=confirmed_drop,counter=refutation)
def judge(job):
    category,p,b,w,ws=job
    with tempfile.TemporaryDirectory(dir=HOME64) as td:
        u=Local8(td);u.counts=Counter()
        try:
            q=p+bytes([b,w]);require(w in ws,'unranked')
            x=next(iter(measure(u,p,850)),None)
            y=next(iter(measure(u,q,850)),None)
            event=trigger64(u,q,y and y['rate'],refutation=category=='known')
            result=dict(category=category,p=p.hex(),b=b,w=w,ws=ws,before=x,after=y,delta=drop(x,y),alert=trigger(x,y),event=event)
            # The first signal is recorded without waiting. Repeat separately for stability.
            if result['alert'] or (event and event['low']):
                xx=next(iter(measure(u,p,2100)),None);yy=next(iter(measure(u,q,2100)),None)
                result.update(pre2=xx,post2=yy,delta2=drop(xx,yy),confirmed=trigger(xx,yy))
                if not event:result['event']=trigger64(u,q,yy and yy['rate'],confirmed_drop=result['confirmed'])
            print('CHECK',category,p.hex(),x and x['eval'],y and y['eval'],flush=True)
            return result
        finally:u.close()
def run():
    f=load64()
    todo=read(HOME63/'joint.json')['todo'];cases=[]
    for h,ts in todo.items():
        p=bytes.fromhex(h);nexts=Counter()
        for t in ts:
            if t.startswith(h) and len(t)>=len(h)+4:
                b,w=bytes.fromhex(t[len(h):len(h)+4]);nexts[b,w]+=1
        if not nexts:continue
        b,w=min(nexts,key=lambda z:(-nexts[z],z))
        cases.append(('active',p,b,w,f.rank[rt(p+bytes([b]))][:8]))
    for g in read(HOME64/'layout.json'):
        q=bytes.fromhex(g['line']);cases.append(('known',q[:-2],q[-2],q[-1],f.rank[rt(q[:-1])][:8]))
    print('FLOOR',len(cases),flush=True)
    with mp.get_context('fork').Pool(6) as pool:rows=pool.map(judge,cases,chunksize=1)
    atomic(HOME64/'threshold.json',dict(base=HASH63,profile=ident8(),rows=rows))
    print('END FLOOR',len(rows),flush=True)
if __name__=='__main__':run()
