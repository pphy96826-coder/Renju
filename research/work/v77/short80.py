from iterate80 import *
def quick(job):
    q,bs=job
    limit=min(35-len(q),19)
    t,c=query(q,limit,180000,14,must(q))
    if not t and len(q)>=6:t,c=query(q,limit,340000,17,must(q))
    if not t:
        for b in bs[:2]:
            t,c=query(q,limit,225000,14,b,True)
            if t:break
    if not t:
        for b in (bs[:1]+[-1]):
            t,r=deep(q,limit,510000,lock=b,width=9,prep=3,mode=11,quiet=8,replay=4500000)
            if t:break
    if t:tr.replay(q,t)
    return q.hex(),t,0
def run():
    start=time.monotonic()
    with mp.get_context('fork').Pool(42)as pp:
        g=Graph().load();qs=list(g.open.values())+[q for q in select(g,0)if len(q)>4 and g.val(code(q))>=300][:480]
        print('BEGIN',Counter(map(len,qs)),flush=True)
        out=[]
        for m in (4,6,8,10,12,14,16,18):
            group=[(q,g.ranking(q))for q in qs if len(q)==m]
            if not group:continue
            results=[x for x in pp.imap_unordered(quick,group)if x[1]]
            print('RESULT',m,len(group),len(results),Counter(t[-1][1]for h,t,c in results),round(time.monotonic()-start,1),flush=True)
            out+=results
        save('addonShort',dict(tag='short',edges=[],witnesses=out,visits=[],rk={}))
if __name__=='__main__':run()
