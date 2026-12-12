from compact import *
def searchone(q):
    for d,m,p,c in [(19,0,2,850000),(23,5,3,1800000)]:
        t,s=solve(q,d=d,mode=m,prep=p,cap=c,width=10)
        if t:return [q.hex(),t,s['ticks']]
    x=Search();x.clock=time.monotonic()-115
    rows=x.forced(q,0)
    if not rows:return [q.hex(),None,x.cost]
    book={};actions=[]
    for h,v in rows:
        k=bytes.fromhex(h)
        if v=='action':actions.append(k)
        elif v:book[k]=v
    try:
        for a in sorted(actions,key=len,reverse=True):
            book[a[:-1]]=combine(a,{w:book[a+bytes([w])]for w in bits(reply_mask(a))})
    except (ValueError,KeyError,TypeError):return [q.hex(),None,x.cost]
    return [q.hex(),book.get(q),x.cost]
def recover(names,limit=2):
    byq=load_data(names);completed=[];units=[]
    for nm in names:
        for h,ws in read(BASE/(nm+'-actions.json')).items():
            a=bytes.fromhex(h)
            if 0<len(ws)<=limit and len(a)==7:units.append((a,ws))
    jobs=list(dict.fromkeys(a+bytes([w])for a,ws in sorted(units,key=lambda x:len(x[1]))for w in ws))
    t0=time.monotonic();print('jobs',len(jobs),flush=True)
    out=[];done=set()
    with mp.get_context('fork').Pool(3)as pool:
        for h,t,c in pool.imap_unordered(searchone,jobs):
            q=bytes.fromhex(h);out.append([h,t,c])
            print('probe',seq(q[3:]),bool(t),round(time.monotonic()-t0,2),flush=True)
            if not t:continue
            byq[q]=t
            for a,ws in units:
                if a in done or not q.startswith(a)or not all(a+bytes([w])in byq for w in ws):continue
                done.add(a)
                try:v=closed(byq,seq(a[3:]))
                except ValueError:continue
                if v:
                    check(a[:-1].hex(),v)
                    completed.append([a[:-1].hex(),v,0]);dump(BASE/'completed.json.gz',completed)
                    print('VERIFIED',seq(a[3:]),flush=True)
    dump(BASE/'recover.json.gz',out)
if __name__=='__main__':recover(sys.argv[1:],1)
