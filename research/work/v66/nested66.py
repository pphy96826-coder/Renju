"""Continue the highest-floor Black 3, plus the best shadow choice on the locked low-floor route. Never certify the shadow route."""
from maximin66 import *
def generate(h):
    p=bytes.fromhex(h)
    with tempfile.TemporaryDirectory(dir=HOME66) as td:
        u=Local8(td);u.counts=Counter()
        try:
            seen=set();opts=[]
            require(board(p) not in u.pins,'unexpected additional lock')
            for j in range(3):
                try:rows=measure(u,p,2800,5,list(seen))
                except (RuntimeError,TimeoutError,BrokenPipeError):
                    u.close();u=Local8(td);u.counts=Counter();continue
                for z in rows:
                    b=z['move']
                    if b in seen:continue
                    seen.add(b);rr=check_action(u.r,p,b)
                    if not rr:continue
                    ws=u.rank8(p,b)
                    if len(ws)!=8:continue
                    require(len(set(ws))==8 and set(ws)<=set(rr) and all(V.in_area(v,p+bytes([b])) for v in ws),'bad replies')
                    opts.append(dict(b=b,ws=ws,shadow=False,probe=z))
                    if len(opts)==4:break
                if len(opts)==4:break
            require(len(opts)==4,'need four valid candidates '+h)
            return dict(p=h,old=opts[0]['b'],pinned=False,pending=8,options=opts)
        finally:u.close()
def run():
    init66();doc=read(HOME66/'maximin.json')
    rows=[r for r in doc['rows'] if len(r['p'])==4]
    target=min([r for r in rows if not r['pinned']],key=lambda r:order(r['options'][0]))
    tests=[target]+[r for r in rows if r['options'][0]['shadow']]
    require(len(tests)==2 and len(rows)==7,'wrong parent selection')
    branches=[]
    for r in tests:
        o=r['options'][0]
        a=bytes.fromhex(r['p'])+bytes([o['b']])
        branches.append(dict(a=a.hex(),shadow=o['shadow'],ws=o['ws'],floor=o['floor']))
        print('ROUTE',seq(a),o['shadow'],seq(o['ws']),flush=True)
    loc=HOME66/'nested-choices.json'
    if not loc.exists():
        tasks=[r['a']+bytes([v]).hex() for r in branches for v in r['ws']]
        with mp.get_context('fork').Pool(6) as pool:group=pool.map(generate,tasks,chunksize=1)
        atomic(loc,group)
    group=read(loc);result=score66(group,2100,10)
    for j,b in enumerate(branches):
        sub=group[8*j:8*j+8]
        require([bytes.fromhex(g['p'])[-1] for g in sub]==b['ws'] and all(g['p'].startswith(b['a']) for g in sub),'lost white 4')
        floors=[g['options'][0]['floor'] for g in sub]
        b.update(floors=floors,b5=[g['best'] for g in sub],bound=min(floors))
        print('BRANCH',seq(bytes.fromhex(b['a'])),b['shadow'],b['bound'],seq(b['b5']),flush=True)
    result['parents']=branches;check66();atomic(HOME66/'nested.json',result)
    print('END NESTED',flush=True)
if __name__=='__main__':run()
