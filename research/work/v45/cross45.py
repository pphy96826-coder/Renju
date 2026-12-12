"""Use Black H6 to test the transposition W10 x, B11 H6, W12 H7
versus W10 H7, B11 H6, W12 x. All legal actions are rechecked in the new order."""
from copy45 import *
from mend45 import Project
LEFT=PRE+moves('H7 H6')
CROSS=SHELF/'cross'
def keep(w,t,src):
    q=LEFT+bytes([w])
    t=json.loads(js(t));doc=compile_doc(q,t);n=cl.verify(doc,True)
    record=dict(w=w,move=co(w),path=seq(q),nodes=n,via=src,verified=True,digest=sha(cl.js(doc)).hex(),sha256=pack(t,CROSS/(str(w)+'.json.gz')))
    atomic(CROSS/(str(w)+'.json'),record)
    return n
def generator(w):
    if not running():return
    q=LEFT+bytes([w]);start=time.monotonic();fails=collections.Counter()
    if w in by:
        require(board(PRE+bytes([w])+moves('H6 H7'))==board(q),'board mismatch')
        return keep(w,by[w],'same board')
    for src,t in templates:
        if not running() or time.monotonic()-start>6:break
        try:
            x=fit(q,t)
            return keep(w,x,'point '+co(src))
        except ValueError as e:fails[str(e)]+=1
    C.init()
    try:
        s=Project();s.limit=time.monotonic()+5
        for src,t in templates:
            if not running() or time.monotonic()>=s.limit:break
            x=s.attempt(q,t)
            if not x:continue
            try:return keep(w,x,'patch '+co(src))
            except ValueError as e:fails[str(e)]+=1
        atomic(CROSS/'open'/(str(w)+'.json'),dict(w=w,move=co(w),errors=dict(fails),work=dict(s.stats)))
        return 0
    finally:C.judge.close()
def checksite():
    r=Referee()
    try:
        q=LEFT[:-1];b=LEFT[-1]
        require(q[-1] in domain(r) and V.in_area(b,q),'wrong path')
        pins=V.proof_pins(True);require(not pins.get(board(q)) or pins[board(q)][0]==b,'wrong move')
        require(set(check_action(r,q,b))==set(range(226))-set(LEFT),'all replies')
    finally:r.close()
if __name__=='__main__':
    checksite()
    by={};templates=[];sizes=set()
    for f in sorted(HOUSE.glob('*.json')):
        d=read(f);w=d['w']
        if d['first']!='H6':continue
        t=load(w);x=t['subs'].get('127')
        if not x:continue
        by[w]=x
        if d['nodes'] not in sizes:sizes.add(d['nodes']);templates.append((w,x))
    templates.sort(key=lambda y:count(y[1]))
    (CROSS/'open').mkdir(parents=True,exist_ok=False)
    jobs=sorted(set(range(225))-set(LEFT),key=lambda w:(w in by,V.rate(w,LEFT)),reverse=True)
    print('CROSS',seq(LEFT),len(by),len(templates),flush=True)
    start=time.monotonic();solved=total=0
    with mp.get_context('fork').Pool(4,maxtasksperchild=30) as pool:
        for i,n in enumerate(pool.imap_unordered(generator,jobs,chunksize=1),1):
            if not n and not running():break
            solved+=int(bool(n));total+=n or 0
            if not i%15 or i==214:print('SCOPE',i,solved,total,round(time.monotonic()-start,2),flush=True)
    print('END',solved,total)
