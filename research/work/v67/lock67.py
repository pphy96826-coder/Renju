"""Isolate a scored opening line. At the White 8 split, prefer K7 over the repeatedly exhausted J10 attack."""
from snapshot67 import *
def forcedkeys():
    o=roots()['options'][0];p=bytes.fromhex(roots()['p'])
    hints={}
    for v,z in zip(o['ws'],o['after']):
        if seq([v])!='G8':continue
        q=p+bytes([o['b'],v]);pv=z['value']['pv']
        require(seq(pv[:3])=='I10 I7 K7','unexpected recommendation')
        for j in [0,2,4]:
            if j+1<len(pv):hints[rt(q+bytes(pv[:j]))]=pv[j]
        return q,hints
def constrain(src):
    q,hints=forcedkeys()
    for k,b in hints.items():
        if b in src.get(k,{}):src[k]={b:src[k][b]}
    return q
def run():
    f=begin()
    labels=['retry','safety','spread','breadth','pool0','pool1','pool2']
    for extra in ('pool3','pool4'):
        if (D67/extra/'summary.json').exists():labels.append(extra)
    src=recover(f,labels);q=constrain(src)
    for j in range(4):
        name='anchor'+str(j);guard()
        with engine() as u:
            w=Solver(f,u,src);w.load(labels)
            units=w.expand(q)
            f.trees.update(u.memo)
            if not units:
                c=u.issue(q,u.lookup(q))
                atomic(D67/'anchor-verified.json',c)
                print('FOUND',seq(q),c['nodes'],flush=True);break
            pathset=[v for k,v in units.items() if len(v)<34 and not tactic.exclude(v) and w.visits[k]<2]
            pathset=sorted(pathset,key=lambda p:(w.visits[rt(p)],len(p),p))[:45]
            print('LOCK',j,len(units),len(pathset),flush=True)
            for p in pathset[:7]:print('ASK',seq(p),flush=True)
            atomic(D67/(name+'-targets.json'),dict(target=q.hex(),units=[r.hex() for r in units.values()],chosen=[r.hex() for r in pathset]))
        if not pathset:break
        runbatch(f,name,pathset,14,8)
        labels.append(name)
        src=actions(labels);constrain(src)
        with engine() as u:
            w=Solver(f,u,src);left=w.expand(q)
            if not left:
                c=u.issue(q,u.lookup(q))
                atomic(D67/'anchor-verified.json',c)
                print('FOUND',seq(q),c['nodes'],flush=True);break
    atomic(D67/'anchor-info.json',dict(labels=labels,closed=(D67/'anchor-verified.json').exists()))
    print('END ANCHOR',flush=True)
if __name__=='__main__':run()
