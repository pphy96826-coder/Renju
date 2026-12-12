from patterns9 import *
def single(q):
    steps=0
    for d,cap,s in [(17,29000,9),(19,168000,13)]:
        t,c=query(q,min(d,35-len(q)),cap,s);steps+=c
        if t:return [q.hex(),t,steps]
    t,z=solve(q,d=23,cap=280000,mode=1,prep=1)
    return [q.hex(),t,steps+z['ticks']]
def run(acts,name):
    starttime=time.monotonic()
    with mp.get_context('fork').Pool(3)as pool:
        actions={};rows=[]
        for a in acts:
            m=reply_mask(a)
            if m is None:continue
            keys=[a+bytes([w])for w in bits(m)]
            pre=[a+bytes([w])for w in probes(a,list(bits(m)))]
            first=list(pool.imap_unordered(single,pre))
            n=sum(not r[1]for r in first)
            if n>4:
                print('skip',seq(a[3:]),n,seq(bytes.fromhex(h)[-1]for h,t,c in first if not t),flush=True)
                rows+=first;continue
            other=[q for q in keys if q not in pre]
            full=first+list(pool.imap_unordered(single,other,chunksize=3));rows+=full
            fails=sorted(bytes.fromhex(h)[-1]for h,t,c in full if not t)
            actions[a.hex()]=fails
            print('try',seq(a[3:]),len(full),'miss',len(fails),seq(fails[:8]),round(time.monotonic()-starttime,2),flush=True)
            dump(BASE/(name+'.json.gz'),rows);dump(BASE/(name+'-actions.json'),actions)
def principal():
    a=[];ranked=report('rh9new')
    for h,vals in ranked.items():
        q=bytes.fromhex(h)
        if h!=start('G7 I8 G9').hex():continue
        for b,e,d,v in vals[:2]:
            for i in range(1,min(len(v),10),2):
                r=q+bytes(v[:i]);a.append(r)
    return a
if __name__=='__main__':run(principal(),'pv')
