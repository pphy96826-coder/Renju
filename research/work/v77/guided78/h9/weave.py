from mend import *
def weave(nm,*files,stopping=()):
    work,out,holes=roots(nm)
    for s in files:
        f=BASE/(s+'.json.gz')
        if f.is_file():
            for h,t,*_ in read(f):
                if t:out[colored(bytes.fromhex(h))]=t
    seed=min(work.values(),key=len)[:-1]
    blocked=set()
    missing=[]
    def consume(q):
        k=colored(q)
        if k in out:return out[k]
        if k not in work or k in blocked or q in stopping:return
        a=q+bytes([work[k][-1]])
        subs={w:consume(a+bytes([w]))for w in bits(physical(a))}
        if all(subs.values()):
            t=combine(a,subs)
            if t:out[k]=t;return t
        blocked.add(k);missing.append(a)
    t=consume(seed)
    if t:
        print('assembled',seq(seed),t[-1][:3],len(t),flush=True)
        cost=check(seed.hex(),t);print('verified',cost,flush=True)
        dump(BASE/(nm+'.json.gz'),[[seed.hex(),t,0]])
        return True
    rows={};res={};inner=[]
    for a in missing:
        inner.append([a.hex(),None,'physical'])
        for w in bits(physical(a)):
            q=a+bytes([w]);k=colored(q)
            if k in out:rows[k]=[q.hex(),out[k],0]
            elif k not in blocked:res[k]=q
    print('residual',len(res),len(missing),len(rows),list(map(seq,list(res.values())[:3])),flush=True)
    dump(BASE/(nm+'-partial.json.gz'),list(rows.values()))
    dump(BASE/(nm+'-actions.json.gz'),inner)
    return False
if __name__=='__main__':
    for n in sys.argv[1:]:
        stop=[]
        if n=='activeK11' and 'stop' in sys.argv:stop=[start('G7 J10 I8 I10 K11 J7 J9 K10 L10 K7 L6')]
        if n=='stop':continue
        weave(n,'pinch','activeG10-secondary','activeG9','follow',stopping=stop)
