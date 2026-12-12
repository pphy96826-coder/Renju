"""Expand longer strategies into real upper decisions. Terminal tactics stay at most 19 plies."""
from flow import *
def subgraph(t,idx):
    rows=[];order={}
    def get(i):
        if i in order:return order[i]
        b,d,f,*tail=t[i]
        row=[b,d,f]
        if f>=0:row.append(get(tail[0]))
        if f==-3:
            row.append(get(tail[0]))
            for w,j in zip(tail[1::2],tail[2::2]):row.extend((w,get(j)))
        order[i]=len(rows);rows.append(row)
        return len(rows)-1
    get(idx)
    return rows
def cut(doc):
    seen=set();out=[];long=[]
    for h,t,tag in doc['proofs']:
        p=bytes.fromhex(h)
        q=p if t else p[:-1];k=colored(q)
        need(k not in seen,'duplicate')
        seen.add(k)
        if t and t[-1][1]>19:long.append((q,t,tag))
        else:out.append([h,t,tag])
    for q,t,tag in long:
        cache={}
        def walk(q,i):
            b,d,f,*a=t[i]
            need(len(q)+d<=35 and guard(q,b),'too long or lock')
            if d<=19:
                if i not in cache:cache[i]=subgraph(t,i)
                out.append([q.hex(),cache[i],tag]);return
            p=q+bytes([b]);out.append([p.hex(),None,tag])
            need(f>=0 or f==-3,'invalid long branch')
            if f>=0:choices=[(f,a[0])]
            else:
                extras=dict(zip(a[1::2],a[2::2]))
                choices=[(w,extras.get(w,a[0]))for w in range(225)if w not in p]
            for w,j in choices:
                v=p+bytes([w]);k=colored(v)
                if k not in seen:
                    seen.add(k);walk(v,j)
        walk(q,len(t)-1)
    print('cut',len(long),len(doc['proofs']),len(out),flush=True)
    doc['proofs']=out
    return doc
if __name__=='__main__':dump(Path(sys.argv[2]),cut(read(Path(sys.argv[1]))))
