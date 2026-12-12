from target import *
def tailjob(task):
    q,ticks=task
    used=0
    for d,cap,prep,mode in [(19,340000,1,1),(23,950000,2,5),(23,ticks,3,8)]:
        t,s=solve(q,-1,d,cap,prep,mode,width=10)
        used+=s['ticks']
        if t:return q.hex(),t,used
    return q.hex(),None,used
def runend(name,qs):
    rows=[]
    with mp.get_context('fork').Pool(3)as pool:
        for h,t,c in pool.imap_unordered(tailjob,[(q,1700000)for q in qs]):
            print(seq(bytes.fromhex(h)[3:]),t[-1][:3]if t else None,c,flush=True)
            rows.append([h,t,c]);dump(D/(name+'.json.gz'),rows)
if __name__=='__main__':
    qs=[]
    for z in ['J9 H6 K8 I7 K9 H9 H7','J9 H6 K8 I7 K9 J6 K5']:
        q=p(z)
        for h,t,c in read(D/'eleven2.json.gz'):
            a=bytes.fromhex(h)
            if not t and a.startswith(q) and cell(a[-2])not in ('H11','I10','K10','I9','F4','G5'):qs.append(a)
    runend('tails',qs)
