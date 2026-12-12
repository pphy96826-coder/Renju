"""Close full groups first, then re-price unsolved AND nodes after each short batch."""
from bench68 import *
from itertools import product
CLAIMS=D68/'claims'
def past(prefix):
    return set(rt(bytes.fromhex(h)) for loc in prefix for h in read(loc/'plan.json')['tasks'])
def bundle(f,src,u,prior):
    t0=time.monotonic()
    s=Solver(f,u,src)
    allrows=[]
    for r in choices():
        p=bytes.fromhex(r['p'])
        best=max(o['floor'] for o in r['options'] if not o['shadow'])
        opts=[]
        for o in r['options']:
            if o['shadow'] or o['floor']<best:continue
            b=o['b'];a=p+bytes([b])
            require(best==1 and len(o['ws'])==len(set(o['ws']))==len(o['after'])==8,'incomplete comparison')
            require(min(z['value']['rate'] for z in o['after'])==best and u.rank8(p,b)==o['ws'],'floor or rank')
            for v,z in zip(o['ws'],o['after']):
                q=a+bytes([v]);require(rt(q)==rt(bytes.fromhex(z['q'])),'score key')
                if not u.direct(q):s.expand(q)
            opts.append((a,o))
        allrows.append(opts)
    f.trees.update(u.memo);s.cache.clear()
    grouped=[];out=[]
    for opts in allrows:
        candidates=[]
        for a,o in opts:
            b=a[-1];p=a[:-1];ws=o['ws'];terms={};left={}
            for v in ws:
                q=a+bytes([v])
                if u.lookup(q):continue
                more=s.expand(q)
                if not more:continue
                left[rt(q)]=(q,more)
                terms.update(more)
            d=step(u,p,b)
            require(d['ws']==ws and d['miss']==[q[-1] for q,ts in left.values()],'incomplete cost')
            valid={k:q for k,q in terms.items() if k not in prior and len(q)<34 and not tactic.exclude(q)}
            cost=len(valid)+12*(len(terms)-len(valid))
            candidates.append(dict(a=a,ws=ws,left=left,valid=valid,cost=cost,length=o['length']))
            out.append(dict(a=a.hex(),ws=ws,left=d['miss'],cost=cost,tasks=len(terms),fresh=len(valid)))
        n=min(len(z['left']) for z in candidates)
        grouped.append([z for z in candidates if len(z['left'])==n])
    def price(plan):
        return (len(set().union(*(t['left'].keys() for t in plan))),sum(t['cost'] for t in plan),
                sum(t['length'] for t in plan),tuple(t['a'] for t in plan))
    chosen=min(product(*grouped),key=price)
    f.trees.update(u.memo)
    return chosen,dict(choices=out,selected=[t['a'].hex() for t in chosen],coverage=sum(8-len(t['left']) for t in chosen),
            missing=price(chosen)[0],closed=sum(not t['left'] for t in chosen),plan_s=round(time.monotonic()-t0,4))
def dispatch(chosen,age,limit):
    todo={};assigned=[];used=set()
    freq=Counter(k for z in chosen for k in z['valid'])
    def priority(z):
        a=z['a']
        return (0 if age[a[:4]]>=2 else 1, len(z['left']), z['cost']/max(1,len(z['valid']))+.05*z['cost'],a)
    for z in sorted(chosen,key=priority):
        a=z['a']
        if not z['valid']:continue
        start=len(todo);unions=[]
        for q,branch in sorted(z['left'].values(),key=lambda r:(len(r[1]),r[0])):
            toadd=[k for k in branch if k in z['valid'] and k not in todo]
            if not toadd:continue
            if start>0 and len(toadd)+len(todo)>limit:continue
            for k in sorted(toadd,key=lambda j:(-freq[j],len(branch[j]),branch[j])):
                if len(todo)>=limit:break
                todo[k]=branch[k]
            unions.append(q.hex())
        if len(todo)>start:
            assigned.append([a.hex(),unions,len(todo)-start])
            used.add(a[:4])
    for z in chosen:
        p=z['a'][:4];age[p]=0 if p in used else age[p]+1
    return list(todo.values()),assigned
def submit(chosen,f,u):
    t0=time.monotonic();ids={};links={}
    for z in chosen:
        if z['left']:continue
        a=z['a'];p=a[:-1];target=CLAIMS/(p.hex()+'.json')
        if not target.exists():
            t=graft(u,p,a[-1],z['ws'])
            require(t and reachable8(p,u.r,u.pins),'missing parent')
            c=u.issue(p,t)
            atomic(target,c)
            print('RECEIPT',seq(a),c['nodes'],c['digest'],flush=True)
        c=read(target);g=c['graph'];links[p[3]]=V.from_json(g)
        require(bytes(g['path'])==p and g['nodes'][0]['black']==a[-1] and validate8(g,required(V,g),repair8.profile,35).hex()==c['digest'],'bad parent')
        ids[p.hex()]=c['digest']
    if len(links)==8:
        order=u.rank8(STEM[:-1],STEM[-1])
        require(set(order)==set(links),'opening')
        c=u.issue(STEM[:-1],('g',STEM[-1],tuple(order),links))
        atomic(D68/'opening.json',c)
        print('FULL',c['nodes'],c['digest'],flush=True)
    return ids,round(time.monotonic()-t0,4)
def run():
    begin=time.monotonic();f=start68();src=bootstrap(f)
    CLAIMS.mkdir(exist_ok=True)
    labels=['target']
    for n in labels:
        load50(f,[str(D68/n)]);incorporate(f,src,n)
    c=read(D68/'after-parent.json')
    require(seal(c,f)==c,'G13 re-adjudication')
    g=c['graph'];t=V.from_json(g)
    for v in t[2]:f.trees[rt(P[:5]+bytes([v]))]=t[3][v]
    atomic(CLAIMS/(P[:4].hex()+'.json'),c)
    prior=past([D67/n for n in read(D67/'verification.json')['labels']]+[D68/'target'])
    start=time.monotonic();history=[];age=Counter()
    for j in range(int(sys.argv[1])+1):
        check68()
        with trial() as u:
            chosen,stat=bundle(f,src,u,prior)
            ids,elapsed=submit(chosen,f,u)
        paths,groups=dispatch(chosen,age,54)
        name='close'+str(j)
        print('SNAP',j,stat['coverage'],stat['missing'],stat['closed'],stat['plan_s'],elapsed,len(paths),groups,flush=True)
        stat.update(claims=ids,issue_s=elapsed,queued=groups)
        history.append(stat)
        atomic(D68/'session.json',dict(base=HASH67,profile=ident8(),labels=labels,history=history,init_s=start-begin,loop_s=time.monotonic()-start))
        if not paths or j>=int(sys.argv[1]):break
        play(f,name,paths,11,12)
        prior.update(map(rt,paths));labels.append(name);incorporate(f,src,name)
    print('END',round(time.monotonic()-begin,3),flush=True)
if __name__=='__main__':run()
