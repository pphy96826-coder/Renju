"""Follow pending AND edges only, deduplicating exact positions within an opening."""
from cascade49 import *
def report8(f):
    tops=read(J8/'top.json')['roots'];rows=[]
    def trace(p):
        stack=[p];seen=set();wait={};closed=set()
        while stack:
            q=stack.pop();k=rt(q)
            if k in f.trees:
                closed.add(k);continue
            if k not in f.gaps:
                wait[k]=q;continue
            if k in seen:continue
            seen.add(k)
            a=q+bytes([f.actions[k]])
            stack.extend(a+bytes([w]) for w in f.gaps[k])
        return seen,wait
    allwait=set();allopen=set()
    for r in tops:
        q=bytes.fromhex(r['p']);h=q.hex();k=rt(q);a=q+bytes([r['b']])
        seen,wait=trace(q)
        allwait.update(wait);allopen.update(seen)
        detail=[]
        for w in r['ord']:
            p=a+bytes([w]);key=rt(p);local,gaps=trace(p)
            replies=f.rank[f.source[key]];left=f.gaps.get(key,[])
            example=min(gaps.values(),key=lambda x:(len(x),x)) if gaps else None
            detail.append(dict(white=co(w),black=co(f.actions[key]),order=seq(replies),missing=seq(left),blocked=len(local),
               pending=len(gaps),sample=seq(example) if example else '',solved=key in f.trees))
        c=f.stats[h]
        rows.append(dict(white=co(q[1]),black=co(r['b']),h=h,white4=detail,missing=seq(f.gaps.get(k,[])),blocked=len(seen),
             pending=len(wait),parents=c['parents'],closed=c['closed'],one=c['one'],verified=k in f.trees))
    require(allopen==set(f.gaps) and allwait=={rt(q) for q in f.frontier()},'unreachable obligations')
    return dict(profile=ident8(),rows=rows,open=len(allopen),pending=len(allwait),verified=sum(r['verified'] for r in rows),utc=time.strftime('%F %T UTC',time.gmtime()))
if __name__=='__main__':
    m,_=guard8();f=Forest(m);f.top();f.propagate()
    z=report8(f)
    for r in z['rows']:print(r['white'],r['black'],r['closed'],r['blocked'],r['pending'],r['missing'])
    atomic(J8/'pressure.json',z)
