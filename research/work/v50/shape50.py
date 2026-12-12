"""Enumerate open-three alignment candidates for Black 5. No move is a proof without exact White replay."""
from and50 import *
def straight(p):
    black=set(p[::2]);b0=p[0];cand=set()
    for dx,dy in ((1,0),(0,1),(1,1),(1,-1)):
        ray=[b0+i*(15*dy+dx) for i in range(-5,6)]
        for size in [3,4]:
            for j in range(1,len(ray)-size):
                core=set(ray[j:j+size]);ends={ray[j-1],ray[j+size]}
                if not black<=core or (ends|core)&set(p[1::2]):continue
                for b in core-black:
                    if size==4 and not {ray[j],ray[j+size-1]}<=black|{b}:continue
                    cand.add(b)
    return sorted(cand)
def inspect4(p):
    require(safe(),'stopped')
    with tempfile.TemporaryDirectory(dir=U) as td:
        u=Local8(td);u.counts=Counter()
        try:
            choices=[]
            for b in straight(p):
                z=step(u,p,b)
                if z:
                    z['candidates']={}
                    choices.append(z)
            return dict(p=p.hex(),options=choices)
        finally:u.close()
def score6(p):
    with tempfile.TemporaryDirectory(dir=U) as td:
        u=Local8(td);u.counts=Counter()
        try:
            rows=query(u,p,1750)
            return dict(path=p.hex(),rows=rows)
        finally:u.close()
def main():
    f=faster();tasks=[]
    for r in read(J8/'top.json')['roots']:
        p=bytes.fromhex(r['p'])+bytes([r['b']])
        for w in r['ord']:
            q=p+bytes([w])
            if q==PATH[:4] or q in set(x[:4] for x in targets() if co(x[1])=='F10'):continue
            tasks.append(q)
    with mp.get_context('fork').Pool(10,maxtasksperchild=10) as pool:
        docs=read(U/'shape4.json') if (U/'shape4.json').exists() else pool.map(inspect4,tasks,chunksize=1)
        atomic(U/'shape4.json',docs)
        acts=[act for r in docs for act in r['options']]
        print('SHAPES',len(acts),Counter(len(x['miss']) for x in acts),flush=True)
        pending={}
        for d in acts:
            if len(d['miss'])<=2:
                a=bytes.fromhex(d['p'])+bytes([d['b']])
                for w in d['miss']:
                    q=a+bytes([w]);pending[rt(q)]=q
        print('TEST',len(pending),flush=True)
        checks={}
        for i,row in enumerate(pool.imap_unordered(score6,list(pending.values()),chunksize=1)):
            checks[rt(bytes.fromhex(row['path']))]=row
            if i%30==29:print('SCORED',i+1,flush=True)
    atomic(U/'shape6.json',list(checks.values()))
    ranked=[]
    for d in acts:
        if len(d['miss'])>2:continue
        a=bytes.fromhex(d['p'])+bytes([d['b']]);scores=[]
        for w in d['miss']:
            rows=checks[rt(a+bytes([w]))]['rows']
            scores.append(min([score(x) for x in rows] or [999]))
        ranked.append(dict(prefix=a.hex(),miss=d['miss'],score=scores,cost=max(scores or [0])))
    ranked.sort(key=lambda x:(x['cost'],sum(x['score'])))
    atomic(U/'ranked4.json',ranked)
    for d in ranked[:15]:print('OPENING',seq(bytes.fromhex(d['prefix'])),seq(d['miss']),d['score'],flush=True)
if __name__=='__main__':main()

