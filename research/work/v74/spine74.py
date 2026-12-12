"""Keep high-floor lines alive while another choice looks locally cheaper."""
from drive74 import *
import branch74,longfeed74
def prefer(rows):
    known=[r for r in rows if r[0] is not None]
    if known:
        best=min(known,key=lambda x:(-x[0],x[1]))
        if best[0]==1.0:return best
        other=[r for r in rows if r[0] is None]
        if not other:return best
        new=min(other,key=lambda x:x[1])
        if best[0]>=.5 and best[1]<1.3*new[1]:return best
        return new
    return min(rows,key=lambda x:x[1])

def guide(f,s,book,plans,above,done,closed,needs,qs,cover,i):
    lines={}
    for k,(p,left) in list(plans.items()):
        if k in done or not above[k] or any(p.startswith(y)or y.startswith(p) for y,t in closed):continue
        variants=[]
        for b in book.get(k,{}):
            if longfeed74.rating.get((k,b),(0,))[0]!=1.:continue
            a=p+bytes([b]);ws=f.rank.get(rt(a),[])[:8]
            if len(ws)!=8:continue
            x={}
            for w in ws:x.update(s.expand(a+bytes([w])))
            if not x:
                t=graft(s.u,p,b,ws)
                if t:
                    closed.append((p,t));done.add(k);f.trees[k]=t;break
            else:
                cost=sum(1+2*s.visits[j] for j in x)
                variants.append((cost,b,x))
        if variants and k not in done:
            lines[p]=[(b,tuple(v.values())) for _,b,v in sorted(variants)[:2]]
    return lines
def reserve(lines,f,counter,above,already,paused,i):
    todo={};details={}
    for p,choices in sorted(lines.items(),key=lambda row:len(row[1][0][1])):
        if not above[rt(p)]:continue
        for b,qs in choices:
            added=0
            order=sorted(qs,key=lambda q:(rt(q) in paused,counter[rt(q)],-len(q)))
            for q in order:
                k=rt(q)
                if len(q)>32 or tactic.exclude(q) or k in f.trees or k in already or k in todo:continue
                if k in paused and i%5:continue
                todo[k]=(q,12 if not counter[k] else 16);added+=1
                if added>=11 or len(todo)>=54:break
            details[(p+bytes([b])).hex()]=[len(qs),added]
            if len(todo)>=54:break
        if len(todo)>=54:break
    print('MAXIMIN_JOBS',len(lines),len(todo),flush=True)
    return todo,details
