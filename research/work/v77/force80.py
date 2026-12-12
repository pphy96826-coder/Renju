"""For newly resolved roots, try to cut straight to a verified attack after every White 6."""
from boot80 import query
from light80 import code,quickcanon,save
from check80 import *
from collections import defaultdict
from fastverify78.run import replay
from library79 import profiles
from orient import move_tree,T
from flow import TABLE
def force(q):
    for lim,cap,s in ((3,200,2),(9,3600,4),(13,12000,6),(17,37000,9)):
        t,c=query(q,lim,cap,s)
        if t:
            replay(q,t)
            return q.hex(),t,lim
    return q.hex(),None,0
def run():
    d=profiles(DATA/'complete80');qs=set()
    att=load(P/'draftattack.json.gz')
    changed={}
    for w,rows in att['proofs'].items():
        for h,t,tag in rows:
            a=bytes.fromhex(h)
            if len(a)==5 and not t:changed[a[:-1]]=a[-1]
    for q in unresolved(BASE):
        b=changed.get(q,pt(d[name(q[1])][name(q[3])]['black5']))
        a=q+bytes([b])
        for x in range(225):
            if x not in a:qs.add(a+bytes([x]))
    reps={code(q):q for q in sorted(qs)}
    print('start',len(qs),len(reps),flush=True);start=time.monotonic()
    with mp.get_context('fork').Pool(113)as pool:
        values={code(bytes.fromhex(h)):(bytes.fromhex(h),t)for h,t,l in pool.imap_unordered(force,reps.values(),chunksize=7)if t}
    expanded=defaultdict(list);hist=Counter()
    for q in sorted(qs):
        k=code(q)
        if k not in values:continue
        a,t=values[k]
        u,v=quickcanon(a)[1],quickcanon(q)[1]
        expanded[name(q[1])].append([q.hex(),move_tree(t,TABLE[u][v])])
        hist[t[-1][1]]+=1
    for w,rows in expanded.items():save('rush-'+w,rows)
    print('RUSH',len(values),sum(hist.values()),dict(hist),time.monotonic()-start,flush=True)
if __name__=='__main__':run()
