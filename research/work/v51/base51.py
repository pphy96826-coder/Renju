"""Reconstruct v50 from sealed ranks and checked proof graphs. Schedule whole sibling sets."""
from pathlib import Path
import sys,os
HOME51=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME51.parent/'solver-v50'/'src'))
from combine50 import *
import seed50,solve50,guide50,waves50
from transfer50 import Library,rankpath
from focus50 import DeepChoices
from collections import Counter,defaultdict
R3=U/'release3'
SNAP='0ad8b4996ef298bac956131b1e738c5ea12838eedf93f19f897d71e269b502d4'
DB=HOME51/'order.sqlite'
def live():
    return seed50.safe() and not (HOME51/'STOP').exists()
def guard():
    checks()
    require(live() and sha((R3/'delta.json').read_bytes()).hex()==SNAP and sha((R3/'frontier.json').read_bytes()).hex()=='91f44aa35ff4eeaa0e5e57cee837fc6dbe6ec2dedc4f932d5a9577ba1f0703f3','bad predecessor')
def initdb():
    guard()
    with (HOME51/'init.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if not DB.exists():
            tmp=DB.with_suffix('.new')
            with sqlite3.connect((U/'order.sqlite').as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(tmp) as dst:src.backup(dst)
            src.close();dst.close();tmp.replace(DB)
    seed50.NEWDB=DB;solve50.safe=live
def restore():
    initdb()
    f=prior();setup(f)
    d=read(R3/'delta.json');docs,_=validate_stage(f,d['stages']);merge(f,docs)
    initial=dict(f.trees);allowed=set(map(rt,f.frontier()))
    load50(f,d['inputs']);solutions={k:f.trees[k] for k in allowed if k in f.trees}
    f.trees=initial;f.trees.update(solutions);f.propagate()
    require(report8(f)['rows']==read(R3/'pressure.json')['rows'] and len(f.maximal)==d['roots'],'v50 drift')
    require([p.hex() for p in f.frontier()]==read(R3/'frontier.json')['paths'],'frontier drift')
    print('RESTORED',len(f.ready),len(f.gaps),len(f.frontier()),flush=True)
    return f
def impacts(f):
    dep=defaultdict(set);groups=defaultdict(list);order=read(J8/'scope.json')['order']
    for k,ws in f.gaps.items():
        a=f.paths[k]+bytes([f.actions[k]])
        for w in ws:dep[rt(a+bytes([w]))].add(k)
    for q in f.frontier():groups[rt(q[:-1])].append(q)
    def closure(keys):
        stack=list(keys);missing={};done=set()
        while stack:
            j=stack.pop()
            for k in dep[j]:
                n=missing.get(k,len(f.gaps[k]))-1;missing[k]=n
                if n==0:
                    require(k not in done,'cycle');done.add(k);stack.append(k)
        return done
    table=[]
    for k,qs in groups.items():
        q=qs[0];ws=f.rank[k][:8];qs.sort(key=lambda a:ws.index(a[-1]))
        gains=closure(map(rt,qs));bonds=sum(len(dep[rt(p)]) for p in qs)
        row=dict(paths=[p.hex() for p in qs],indices=[ws.index(p[-1]) for p in qs],single=[len(closure([rt(p)])) for p in qs],gain=len(gains),links=bonds,
             earliest=min([len(f.paths[x]) for x in gains] or [len(q)]),depth=len(q),prefix=rankpath(q,f.rank,order,rt)[:-1])
        table.append(row)
    require(sum(len(x['paths']) for x in table)==len(f.frontier()),'dropped board')
    return table
def order51(f):
    ranks=impacts(f);prior={rt(bytes.fromhex(h)) for h in read(U/'regular/plan.json')['tasks']}
    for d in ranks:
        n=len(d['paths']);m=d['depth']
        # Completing all missing siblings can close multiple generations. A single
        # unresolved sibling never gives an ancestor a solved status.
        d['retry']=sum(rt(bytes.fromhex(x)) in prior for x in d['paths'])
        expected={6:.025,8:.15,10:.29,12:.45,14:.60,16:.73,18:.82}.get(m,.9)
        d['value']=round((d['gain']*expected**n+.2*sum(d['single'])*expected+.065*d['links']*expected)/n,5)
    ranks.sort(key=lambda d:(-d['value'],-d['depth'],d['prefix'],d['paths']))
    plan=dict(profile=ident8(),base=SNAP,groups=ranks)
    atomic(HOME51/'impact.json',plan)
    print('PLAN',len(ranks),Counter(x['gain'] for x in ranks),flush=True)
if __name__=='__main__':order51(restore())

