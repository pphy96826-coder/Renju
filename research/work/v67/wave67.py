"""Rejoin proof fragments bottom up; split work across actual White responses, one task per board."""
from solve67 import *
from contextlib import suppress
def roots():
    for r in read(HOME66/'maximin.json')['rows']:
        if r['p']=='70616281':
            require(r['best']==113 and r['options'][0]['floor']==1,'wrong comparison')
            return r
    raise RuntimeError('missing J7')
def graft(u,p,b,ws):
    d=step(u,p,b)
    if not d:return
    if d.get('terminal'):return ('t',b)
    if ws:require(d['ws']==ws,'stale position')
    if d['miss']:return
    moves=d['ws']
    t=('g',b,tuple(moves),{v:u.lookup(p+bytes([b,v])) for v in moves})
    require(all(t[3].values()),'no child')
    return t
def actions(labels):
    files=[HOME66/n/'children' for n in read(HOME66/'complete.json')['labels']]+[D67/n for n in labels]
    out=defaultdict(dict)
    for folder in files:
        for doc in pack(str(folder)):
            for d in doc['gaps']:
                a=bytes.fromhex(d['a']);k=rt(a[:-1]);b=a[-1]
                if k not in out or b not in out[k] or len(out[k][b]['miss'])>len(d['miss']):out[k][b]=d
    return out
def parents():
    bag,active=initial()
    other=roots();extra=set()
    for o in other['options'][:1]:
        for v,z in zip(o['ws'],o['after']):
            q=bytes.fromhex(other['p'])+bytes([o['b'],v]);bag[rt(q)]=(None,q,z['value']);extra.add(rt(q))
    for k,(_,q,x) in bag.items():seed[k]=x
    return bag,active,extra
def replay(f,labels):
    src=actions(labels);bag,active,extra=parents()
    num=Counter()
    with engine() as u:
        for k,vals in sorted(src.items(),key=lambda row:-len(row[0][1])):
            if k in f.trees:continue
            for b,d in sorted(vals.items(),key=lambda x:len(x[1]['miss'])):
                if sum(rt(bytes.fromhex(d['a'])+bytes([w])) not in f.trees for w in d['miss'])>0:continue
                p=bytes.fromhex(d['a'])[:-1]
                t=graft(u,p,b,d['ws'])
                if t:
                    f.trees[k]=t;num['merged']+=1;break
        for k,(_,q,x) in bag.items():
            if k in f.trees:continue
            t=u.direct(q)
            if t:f.trees[k]=t;num['shortcut']+=1
        print('CLOSURES',num,'E11',len(active&f.trees.keys()),'J7',len(extra&f.trees.keys()),flush=True)
    return src
def details(f,label):
    rows=report(f,label)
    root=roots();test=[]
    with engine() as u:
        p=bytes.fromhex(root['p']);o=root['options'][0]
        d=step(u,p,o['b'])
        require(d['ws']==o['ws'],'scope')
        claim=None
        if not d['miss']:claim=u.issue(p,graft(u,p,o['b'],o['ws']))
        atomic(D67/(label+'-J7.json'),dict(p=p.hex(),b=o['b'],ws=o['ws'],left=d['miss'],claim=claim))
        print('COMPARE',seq(p),seq(d['miss']),flush=True)
        for i in choices():
            r=min((row for row in rows if row['p']==i['p']),key=lambda r:len(r['left']))
            test.append((seq(bytes.fromhex(r['p'])[-1:]),seq([r['b']]),len(r['left'])))
    print('BEST',test,'GAPS',sum(t[-1] for t in test),flush=True)
    return rows
def covered(f):
    group=[]
    for r in choices()+[roots()]:
        p=bytes.fromhex(r['p']);opts=[]
        for o in r['options']:
            if o['floor']!=1:continue
            a=p+bytes([o['b']]);missing=[a+bytes([v]) for v in o['ws'] if rt(a+bytes([v])) not in f.trees]
            opts.append((len(missing),rank5(o),o['b'],missing,o))
        if min(opts)[0]:group.append((p,sorted(opts)))
    return group
def plan(f,src,label,limit):
    bag,active,extra=parents();plan=[];priority={};freq=Counter()
    for p,opts in covered(f):
        for i,(n,rank,b,missing,o) in enumerate(opts):
            if i and (n>3 or i>1):continue
            for q in missing:
                k=rt(q);freq[k]+=1
                merit=(n,i,0 if k in extra else 1,0 if k in active else 1,q)
                if merit<priority.get(k,(100,)):priority[k]=merit
    todo={}
    with engine() as u:
        for k in sorted(priority,key=lambda k:(priority[k][0]/freq[k],priority[k])):
            n,i,g,prev,q=priority[k];x=bag[k][2];pv=x.get('pv') or [x['move']]
            opts=list(dict.fromkeys([x['move']]+sorted(src.get(k,{}),key=lambda b:len(src[k][b]['miss']))))
            offers=[]
            for b in opts[:4]:
                d=step(u,q,b)
                if not d or d.get('terminal'):continue
                if tactic.refutes(q,b,d['miss'])!=None:continue
                if not d['miss']:
                    t=graft(u,q,b,d['ws']);require(t,'missing completion');f.trees[k]=t;break
                for w in d['miss']:
                    a=q+bytes([b,w])
                    if pv[:2]==[b,w] and len(pv)>2:seed[rt(a)]={'pv':pv[2:]}
                offers.append(d)
            if k in f.trees or not offers:continue
            d=min(offers,key=lambda z:(len(z['miss'])+1.4*(z['b']!=x['move']),z['b']))
            need=[q+bytes([d['b'],w]) for w in d['miss']]
            if len(todo)+len(need)>limit:continue
            plan.append(d)
            for a in need:todo.setdefault(rt(a),a)
            print('DECOMPOSE',seq(q),seq([d['b']]),seq(d['miss']),flush=True)
    atomic(D67/(label+'-plan.json'),plan)
    return list(todo.values())
def merge(f,plan):
    for d in plan:
        q=bytes.fromhex(d['p'])
        if rt(q) in f.trees:continue
        with engine() as u:
            t=graft(u,q,d['b'],d['ws'])
            if t:f.trees[rt(q)]=t
def loadlabels(f,labels):
    load50(f,[str(D67/n) for n in labels])
    src=replay(f,labels)
    return src
def run():
    f=begin()
    for _ in range(120):
        if (D67/'initial.json').exists():break
        guard();time.sleep(2)
    else:raise RuntimeError('missing initial')
    labels=['retry','safety']
    src=loadlabels(f,labels)
    paths=plan(f,src,'spread',84)
    runbatch(f,'spread',paths,14,14)
    src=replay(f,labels+['spread']);merge(f,read(D67/'spread-plan.json'))
    details(f,'split');guard()
    print('END SPREAD',flush=True)
if __name__=='__main__':run()
