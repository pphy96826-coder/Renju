"""Replay a single strong local proposal per target. This is a retrospective cost comparison only."""
from trial52 import *
def eligible(q,d):
    return len(q)>=8 and d['contacts']>=4 and d['force']>=11 and d['common']>=6
def choose(lib,p):
    hints=lib.propose(p,1)
    return hints if hints and eligible(p,explain(hints[0])) else []
def run():
    tests52();f=restore52()
    trial51.Book=Lines;trial51.record=explain
    lib=trial51.book=buildbook(f);avoids=defaultdict(set)
    for name in ['transforms','local-windows']:
        for h,opts in read(HOME51/(name+'.json'))['candidates'].items():
            avoids[bytes.fromhex(h)].update(x['move'] for x in opts)
    data=read(HOME52/'cross.json')
    for h in data['parents']:
        p=bytes.fromhex(h);avoids[p].add(f.actions[rt(p)])
    lib.ignored=avoids;todo=[]
    trial51.options={}
    for h,prior in data['candidates'].items():
        q=bytes.fromhex(h)
        if len(q)<8:continue
        selected=choose(lib,q)
        require(json.loads(js([explain(x) for x in selected]))==(prior[:1] if prior and eligible(q,prior[0]) else []),'different proposals')
        if not selected:continue
        todo.append(q);trial51.options[rt(q)]=selected
    solve50.Adaptive=Cross
    todo.sort(key=lambda p:(-len(p),p));name=str(HOME52/'selective')
    work(f,name,todo,{},2.6,800,5)
    for x in pack(name):
        if x['closed']:print('DIRECT',seq(bytes.fromhex(x['path'])),x['witness']['kind'],flush=True)
    print('END SELECTIVE',flush=True)
if __name__=='__main__':run()

