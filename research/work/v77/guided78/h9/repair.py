from heal9 import *
from long78.split import subgraph
def damaged(q,t):
    unresolved=[]
    def inner(o,i,steps):
        sub=subgraph(t,i)
        if test(o,sub):return
        b,d,f,*tail=t[i];a=o+bytes([b]);m=physical(a)
        if m is None or not m or f in (-1,-2):
            unresolved.append((o,cell(b),f));return
        if f==-3:
            choices=dict(zip(tail[1::2],tail[2::2]))
            for w in bits(m):inner(a+bytes([w]),choices.get(w,tail[0]),steps+1)
        elif f>=0 and m==1<<f:inner(a+bytes([f]),tail[0],steps+1)
        else:unresolved.append((o,cell(b),f))
    inner(q,len(t)-1,0)
    print('invalid',len(unresolved),[(seq(o),b,f)for o,b,f in unresolved[:4]])
    return unresolved
def source():
    d={colored(bytes.fromhex(h)):t for h,t,v in report('xg7i7J6')if t}
    for h in read(BASE/'k7-holes.json.gz'):
        q=bytes.fromhex(h);t=rotated(d[colored(mkey(q))],q)
        yield q,t
if __name__=='__main__':
    for q,t in source():
        print('root',seq(q),t[-1][:6],reply_mask(q+bytes([t[-1][0]])))
        damaged(q,t)
def rework(q,t):
    calls=Counter()
    def replace(o,i):
        sub=subgraph(t,i)
        if test(o,sub):return sub
        calls['bad']+=1
        if calls['bad']>=30:raise ValueError('defer costly repair')
        if len(o)>=14:
            for cap in [16000,260000]:
                r,c=query(o,min(19,35-len(o)),cap,12)
                if r:calls['solved']+=1;return r
        b,d,f,*tail=t[i];a=o+bytes([b]);m=physical(a)
        if m is None or not m or f in(-1,-2):return
        if f==-3:
            choices=dict(zip(tail[1::2],tail[2::2]))
            subs={}
            for w in bits(m):
                v=replace(a+bytes([w]),choices.get(w,tail[0]))
                if not v:return
                subs[w]=v
        elif f>=0 and m==1<<f:subs={f:replace(a+bytes([f]),tail[0])}
        else:return
        if all(subs.values()):
            z=combine(a,subs)
            if z:return z
        print('residual',seq(o),len(subs),seq(w for w,t in subs.items()if not t)[:64])
    t=replace(q,len(t)-1)
    print('calls',calls,len(t)if t else 0)
    return t
def remainder():
    db=load_data(['k7-rows'])
    for q,t in source():
        v=rework(q,t)
        if v:db[q]=v
    actions=set()
    for o,t in source():
        for i in range(7,len(o),2):actions.add(o[:i])
    for a in sorted(actions,key=len,reverse=True):
        lookup={colored(q):t for q,t in db.items()}
        for w in bits(physical(a)):
            q=a+bytes([w]);k=colored(q)
            if q not in db and k in lookup:db[q]=lookup[k]
        closed(db,seq(a[3:]))
    q=start('J10 J8 K7')
    if q in db:
        t=db[q];print('verified',check(q.hex(),t));dump(BASE/'k7.json.gz',[[q.hex(),t,0]])
