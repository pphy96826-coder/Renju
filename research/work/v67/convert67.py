"""Apply maximin winners at later bottlenecks, preserving existing verified choices when new searches get stuck."""
from snapshot67 import *
def approved():
    review=read(D67/'pivot.json')
    require(review['criterion']=='maximin' and review['ms']==2100 and review['base']==HASH65,'sampling')
    out=[]
    for r in review['rows']:
        p=bytes.fromhex(r['p'])
        require(len({o['b'] for o in r['options']})==4 and sorted(r['options'],key=order)==r['options'],'ranking')
        for o in r['options']:
            require(o['floor']==min(y['value']['rate'] for y in o['after']) and len(o['after'])==len(set(o['ws']))==8,'scores')
            if o['floor']!=1:continue
            for v,z in zip(o['ws'],o['after']):
                q=p+bytes([o['b'],v]);require(rt(q)==rt(bytes.fromhex(z['q'])),'move')
                seed[rt(q)]=z['value']
            out.append((p,o['b'],o['ws'],o['b']==r['best']))
    return out
def connect(f,src,plans,tag):
    acts=defaultdict(dict);left=[];issued={}
    for k,tab in src.items():acts[k].update(tab)
    for p,b,ws,best in plans:
        acts[rt(p)][b]=dict(a=(p+bytes([b])).hex(),ws=ws,value=0 if best else 1,miss=ws)
    root=roots();g=bytes.fromhex(root['p'])+bytes([113,111])
    with engine() as u:
        w=Solver(f,u,acts)
        for p,b,ws,best in plans:
            a=p+bytes([b])
            d=step(u,p,b);require(d and d['ws']==ws,'parent')
            for white in list(d['miss']):w.expand(a+bytes([white]))
            d=step(u,p,b)
            row=dict(a=a.hex(),ws=ws,left=d['miss'],first=best)
            if not d['miss']:
                t=graft(u,p,b,ws)
                issued[a.hex()]=u.issue(p,t)
                f.trees.setdefault(rt(p),t)
                w.cache.clear()
            left.append(row)
            print('TARGET',seq(a),str(best),seq(d['miss']),flush=True)
        w.cache.clear();w.expand(g)
        f.trees.update(u.memo)
        if u.lookup(g):
            claim=u.issue(g,u.lookup(g))
            atomic(D67/(tag+'-G8.json'),claim)
            print('ROOT HIT',seq(g),claim['nodes'],flush=True)
        w.cache.clear();w.inspect()
    atomic(D67/(tag+'-score.json'),left)
    blobs(tag+'-claims',list(issued.values()))
    return left,acts
def run():
    f=begin();labels=['retry','safety','spread','breadth']+['pool'+str(i) for i in range(5)]+['anchor'+str(i) for i in range(4)]
    src=restore(f,labels);plans=approved()
    left,acts=connect(f,src,plans,'base')
    tasks={}
    for winner in (True,False):
        for r in left:
            if r['first']!=winner:continue
            a=bytes.fromhex(r['a'])
            if not winner and (len(r['left'])>4 or rt(a[:-1]) in f.trees):continue
            for v in r['left']:
                q=a+bytes([v]);tasks.setdefault(rt(q),q)
    runbatch(f,'pivots',list(tasks.values()),17,12);labels.append('pivots')
    src=actions(labels);left,acts=connect(f,src,plans,'recheck')
    with engine() as u:
        w=Solver(f,u,acts);w.load(labels)
        tasks={};best={}
        for entry in left:
            a=bytes.fromhex(entry['a'])
            if rt(a[:-1]) in f.trees or not entry['left']:continue
            group={}
            for v in entry['left']:
                q=a+bytes([v])
                group.update(w.expand(q))
            if not group:continue
            viable=[c for c in group.values() if len(c)<34 and not tactic.exclude(c) and w.visits[rt(c)]<2]
            cost=len(group)+2*sum(w.visits[rt(t)] for t in viable)
            if len(viable)!=len(group):cost+=45
            key=rt(a[:-1])
            if key not in best or best[key][0]>cost:best[key]=(cost,viable,a)
        for cost,ts,a in sorted(best.values()):
            print('SUBTARGET',seq(a),cost,len(ts),flush=True)
            for t in ts[:36]:
                if len(tasks)<88:tasks.setdefault(rt(t),t)
        f.trees.update(u.memo)
    if tasks:
        runbatch(f,'pit',list(tasks.values()),14,13);labels.append('pit')
        src=actions(labels);connect(f,src,plans,'choice')
    details(f,'converted')
    atomic(D67/'finished.json',dict(labels=labels))
    print('END CONVERT',flush=True)
if __name__=='__main__':run()
