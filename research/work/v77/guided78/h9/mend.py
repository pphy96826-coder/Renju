from lift import *
def patched(q):
    y,c=query(q,min(35-len(q),19),580000,15)
    if y:return y
    t,s=solve(q,d=23,cap=1100000,prep=2,mode=5,width=11)
    if t:return t
    return
def roots(name):
    p=read(BASE/(name+'-work.json.gz'))
    work={}
    for h in p:
        a=bytes.fromhex(h)
        work[colored(a[:-1])]=a
    rows=read(BASE/(name+'-rows.json.gz'))
    bykey={colored(bytes.fromhex(h)):t for h,t,c in rows}
    holes=[bytes.fromhex(h)for h in read(BASE/(name+'-holes.json.gz'))]
    return work,bykey,holes
def tidy(name,more=None,trymore=False):
    work,leaves,holes=roots(name)
    target=min(work.values(),key=len)[:-1]
    if more:
        for nm in more:
            for h,t,*_ in read(BASE/(nm+'.json.gz')):
                if t:leaves[colored(bytes.fromhex(h))]=t
    collected=[];bads=[]
    def add(q,v):
        leaves[colored(q)]=v;collected.append([q.hex(),v,0])
        dump(BASE/(name+'-fixed.json.gz'),collected)
    for q in holes:
        if colored(q)in leaves:continue
        v=patched(q)
        print('native',len(q),seq(q[7:]),bool(v),flush=True)
        if v:add(q,v)
    unresolved=[]
    def walk(q):
        k=colored(q)
        if k in leaves:return leaves[k]
        if k not in work:return
        if k in bads:return
        a=q+bytes([work[k][-1]]);subs={w:walk(a+bytes([w]))for w in bits(physical(a))}
        if all(subs.values()):
            z=combine(a,subs)
            if z:leaves[k]=z;return z
        if trymore and len(q)>=14:
            v=patched(q)
            if v:
                print('replacement',seq(q[7:]),len(v),v[-1][:3],flush=True);add(q,v);return v
        print('missing',seq(a[7:]),seq(w for w,t in subs.items()if not t)[:70],flush=True)
        bads.append(k)
        unresolved.append(a)
        return
    z=walk(target)
    if z:
        print('final',seq(target),len(z),z[-1][:3],'verified',check(target.hex(),z))
        dump(BASE/(name+'.json.gz'),[[target.hex(),z,0]])
    else:
        solved=[];seen=set()
        for a in unresolved:
            for w in bits(physical(a)):
                q=a+bytes([w]);k=colored(q)
                if k in leaves and k not in seen:
                    solved.append([q.hex(),leaves[k],0]);seen.add(k)
        dump(BASE/(name+'-ready.json.gz'),solved)
        print('partial',len(solved))
if __name__=='__main__':tidy(sys.argv[1],sys.argv[2:],True)
