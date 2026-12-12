"""Retire sharp drops in the working plan only. Rebuild every alternative on the destination board."""
from swing63 import *
from pilot50 import score
import counter63
H=bytes.fromhex('7061627e54715163428d46387f605352442643453334553783353657569c')
def prepare63(f,u):
    actions,extra,last=restore('prior')
    for k,t in extra.items():f.trees.setdefault(k,t)
    fast55.history={k:{b:v[:4] for b,v in a.items()} for k,a in actions.items()}
    w=planning63(f,u,actions,last)
    w.retired=defaultdict(set);w.cuts=[]
    w.solve=types.MethodType(replan,w)
    return w
def replan(w,p):
    k=rt(p)
    if k not in w.filtered and len(p) in (26,28,30) and not w.u.lookup(p):
        for b in w.actions.get(k,{}):
            hit=counter63.cut(p,b,w.f.rank[rt(p+bytes([b]))][:8],lambda q,c:w.f.rank.get(rt(q+bytes([c])),[])[:8])
            if hit and (k,b) not in w.invalid:
                w.invalid.add((k,b));w.errors['counter']+=1;w.cuts.append(hit)
    return prune(w,p)
def route(w):
    f=w.f;u=w.u
    # One independent follow-up on H9. Never assume an unranked White reply.
    red=step(u,H,111)
    supplements(f)
    print('G8',seq(red['ws']) if red else 'none',flush=True)
    rows=read(HOME63/'review.json')
    require(rows['base']==HASH62 and rows['profile']==ident8(),'changed review')
    ranks={}
    for r in rows['rows']:
        for b in [r['b']]+[a['move'] for a in r['alternatives']]:
            a=bytes.fromhex(r['p'])+bytes([b])
            ranks[a.hex()]=f.rank[rt(a)][:8]
    atomic(HOME63/'review-ranks.json',ranks)
    reviewed=[(bytes.fromhex(r['p']),r['b'],r['alternatives'],True) for r in rows['rows'] if r['confirmed']]
    for group in read(HOME63/'tested.json')['groups']:
        p=bytes.fromhex(group['path'])
        if len(p) in (22,24,28):
            reviewed.append((p,group['prior'],[dict(move=x['b']) for x in group['tests'] if 'miss' in x],False))
    results=[]
    for p,b,options,isrisk in reviewed:
        k=rt(p);alts=[]
        for choice in options:
            c=choice['move'];require(c!=b,'exclusion')
            d=step(u,p,c)
            if d and (d.get('terminal') or defense.refutes(p,c,d['ws']) is None):
                alts.append((c,d,score(choice)))
        if any(rt(p+bytes([c])) not in f.rank for c,d,v in alts if not d.get('terminal')):supplements(f)
        event=dict(p=p.hex(),old=b,risk=isrisk,alternatives=[])
        for c,d,v in alts:
            if d.get('terminal'):u.memo[k]=('t',c)
            else:
                a=p+bytes([c])
                if counter63.cut(p,c,d['ws'],lambda q,m:f.rank.get(rt(q+bytes([m])),[])[:8]):continue
                require(offer(w,a,d['ws'],d['miss'],v),'missing order')
            event['alternatives'].append(dict(move=c,ws=d['ws'],miss=d['miss']))
        if isrisk and event['alternatives'] and not u.lookup(p):
            w.retired[k].add(b);w.invalid.add((k,b))
            fast55.history.get(k,{}).pop(b,None)
            event['retired']=True
        results.append(event)
    todo=refresh(w)
    for event in results:
        p=bytes.fromhex(event['p']);q=w.solve(p);t=u.lookup(p)
        event['leaves']=len(q);event['new']=t[1] if t and t[0] in ('g','t') else q[0][len(p)] if q and len(q[0])>len(p) else None
        print('SWITCH',len(p)+1,seq([event['old']]),'to',seq([event['new']]) if event['new']!=None else '-',len(q),[len(x['miss']) for x in event['alternatives']],flush=True)
        if t:
            claim=u.issue(p,t);event['claim']=claim
    atomic(HOME63/'rerouted.json',dict(base=HASH62,rows=results,g8=red,cuts=w.cuts))
    print('ROUTED',w.errors,len(todo),sum(map(len,todo.values())),flush=True)
    return todo
def run63(callback=None):
    f=init63();use(f,SEARCH);supplements(f)
    with tempfile.TemporaryDirectory(dir=HOME63) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=prepare63(f,u);todo=route(w)
            if callback:callback(w,todo)
            else:atomic(HOME63/'route-plan.json',pack_todo(todo))
        finally:u.close()
if __name__=='__main__':run63()

