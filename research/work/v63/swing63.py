"""Calibrate full-board Black evaluations and recheck sharp drops before trying a different move."""
from base63 import *
import math,re
from chain63 import P
DELTA=.20
def rate(raw):
    if raw is None:return None
    s=str(raw)
    if re.fullmatch(r'\+M(?:\d+|\*)',s):return 1.0
    if re.fullmatch(r'-M(?:\d+|\*)',s):return 0.0
    if not re.fullmatch(r'[+-]?\d+',s):return None
    return 1/(1+math.exp(-int(s)/200.0))
def drop(x,y):
    if not x or not y or x['rate'] is None or y['rate'] is None:return None
    return round(x['rate']-y['rate'],8)
def trigger(x,y):
    d=drop(x,y)
    return d is not None and d>=DELTA
def measure(u,p,ms,k=1,exclude=()):
    require(not len(p)%2 and live63(),'nonblack or stop')
    now=time.monotonic()
    rows,tape=u.native.step(p,ms,k,excluded=exclude)
    elapsed=round(time.monotonic()-now,4)
    out=[]
    for z in rows:
        require(z['move'] not in exclude and z['move'] not in p and V.in_area(z['move'],p),'wrong allowed')
        out.append(dict(move=z['move'],eval=z.get('eval'),depth=z.get('depth'),sel=z.get('sel'),
                   pv=z.get('pv',[]),rate=rate(z.get('eval')),ms=ms,seconds=elapsed))
    return out
def one(u,r):
    p=bytes.fromhex(r['p']);b=r['b'];w=r['w'];q=p+bytes([b,w])
    require(forest.rank[rt(q[:-1])][:8][r['rank']-1]==w and len(p)%2==0,'bad pairing')
    snap=dict(r)
    def query(a,ms):return next(iter(measure(u,a,ms)),None)
    # Both ends have Black to move. Ignore unknown or unavailable scores.
    x=query(p,850);y=query(q,850)
    snap.update(before=x,after=y,delta=drop(x,y),alert=trigger(x,y),confirmed=False,alternatives=[])
    if snap['alert']:
        x2=query(p,2100);y2=query(q,2100)
        snap.update(pre2=x2,post2=y2,delta2=drop(x2,y2),confirmed=trigger(x2,y2))
        if snap['confirmed']:
            force=defense.block(p)
            if board(p) in u.pins or force==b:
                snap['reason']='forced-or-fixed'
            else:
                opts=measure(u,p,2400,k=3,exclude=[b])
                snap['reason']='excluded'
                for option in opts:
                    c=option['move']
                    d=step(u,p,c)
                    if not d:option['state']='unsuitable'
                    elif d.get('terminal'):option['state']='terminal'
                    else:
                        option.update(ws=d['ws'],miss=d['miss'],state='tested')
                        if defense.refutes(p,c,d['ws']) is not None:option['state']='counter'
                snap['alternatives']=opts
    return snap
def batch(rows):
    result=[]
    with tempfile.TemporaryDirectory(dir=HOME63) as td:
        u=Local8(td);u.counts=Counter()
        try:
            for r in rows:
                doc=one(u,r);result.append(doc)
                print('EVAL',r['p'],doc['delta'],doc['confirmed'],len(doc['alternatives']),flush=True)
                atomic(HOME63/'reviews'/(r['p']+'.json'),doc)
        finally:u.close()
    return result
def inputs(f):
    groups={};load=Counter();roots=set(f.frontier())
    for h,qs in read(HOME62/'joint.json')['todo'].items():
        source=bytes.fromhex(h)
        for v in qs:
            t=bytes.fromhex(v)
            if not t.startswith(source):continue
            for i in range(len(source),min(len(t),29),2):
                p=t[:i];b,w=t[i:i+2];a=p+bytes([b]);ws=f.rank.get(rt(a),[])[:8]
                if w not in ws:continue
                k=rt(p)
                groups.setdefault(k,{}).setdefault((b,w),[p,ws.index(w)+1,h])
                load[k,b,w]+=1
    rows=[]
    for k,v in groups.items():
        b,w=min(v,key=lambda z:(-load[k,z[0],z[1]],v[z][1],z))
        p,i,h=v[b,w]
        if p not in roots and not P.startswith(p) and load[k,b,w]<8:continue
        rows.append(dict(p=p.hex(),b=b,w=w,rank=i,root=h,pressure=load[k,b,w]))
    rows.sort(key=lambda r:(not P.startswith(bytes.fromhex(r['p'])),r['p']!=r['root'],-r['pressure'],r['p']))
    return rows[:154]
def run():
    global forest
    f=init63();forest=f;use(f,SEARCH);supplements(f)
    tasks=inputs(f);(HOME63/'reviews').mkdir(exist_ok=True)
    spec=dict(base=HASH62,profile=ident8(),delta=DELTA,scale=200,engine=sha((V.BINDIR/'pbrain-rapfi').read_bytes()).hex(),model=sha((V.BINDIR/'model210901.bin').read_bytes()).hex(),rows=tasks)
    require(spec['model']=='2fa08cb15cf240d9533548c3e011b03d46809f6858362e97ee873d0632aa2015','different model')
    atomic(HOME63/'review-plan.json',spec)
    pending=[x for x in tasks if not (HOME63/'reviews'/(x['p']+'.json')).exists()]
    print('PLAN',len(tasks),len(pending),flush=True)
    t=time.monotonic()
    if pending:
        with mp.get_context('fork').Pool(12) as pool:pool.map(batch,[pending[i:i+3] for i in range(0,len(pending),3)],chunksize=1)
    allrows=[read(HOME63/'reviews'/(x['p']+'.json')) for x in tasks]
    atomic(HOME63/'review.json',dict(base=HASH62,profile=ident8(),rows=allrows))
    print('END REVIEW',len(allrows),sum(r['alert'] for r in allrows),sum(r['confirmed'] for r in allrows),round(time.monotonic()-t,3),flush=True)
if __name__=='__main__':run()
