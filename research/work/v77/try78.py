from push78 import *
from quiet78 import raw as quiet
def shortlist(d,width=3):
    parents=defaultdict(list);base={}
    for h,ws in d['gaps'].items():
        a=bytes.fromhex(h)
        if len(ws)<=width:parents[colored(a[:-1])].append((a,ws))
    seen=set()
    def visit(q,cost):
        k=colored(q)
        if k in seen:return
        seen.add(k)
        if len(q)>=6:base.setdefault(canon(q)[0],q)
        if cost>5:return
        for a,ws in parents.get(k,[]):
            for w in ws:visit(a+bytes([w]),cost+len(ws)-1)
    for q in dependencies(d):
        visit(q,0)
    for q in ordered(d):base.setdefault(canon(q)[0],q)
    return base
def trial(q):
    cost=0
    for p,c,w,s in [(1,450000,7,6),(2,800000,6,5)]:
        t,stats=quiet(q,19,cap=c,width=w,replay=380000,prep=p,quiet=s);cost+=stats['ticks']
        if t and guard(q,t):return q.hex(),t,cost,p
    return q.hex(),None,cost,0
def run(n):
    doc=report('p782')
    tasks=shortlist(doc)
    print(len(tasks),Counter(map(group,tasks.values())),flush=True);start=time.monotonic()
    rows=[]
    with mp.get_context('fork').Pool(n)as pool:
        for r in pool.imap_unordered(trial,tasks.values()):
            rows.append(r)
            if len(rows)%500==0:print('trials',len(rows),sum(bool(x[1])for x in rows),time.monotonic()-start,flush=True)
    print('complete',len(rows),sum(bool(r[1])for r in rows),time.monotonic()-start,flush=True)
    dump(OUT/'patchquiet78.json.gz',rows)
if __name__=='__main__':run(int(sys.argv[1]))
