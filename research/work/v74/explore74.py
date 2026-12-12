"""Compare new opening candidates outside the four previously examined moves.
Only report complete 8-reply scores. No score can close an action.
"""
from drive74 import *
from project74 import init_projector
import project74
X=D74/'opening-extra';cap=2100
def propose(entry):
    p,old=entry;u=project74.verifier
    rows=measure(u,p,5400,k=5,exclude=old)
    opts=[]
    for r in rows:
        b=r['move']
        if b in old or b in p or not V.in_area(b,p) or board(p) in u.pins:continue
        if not check_action(u.r,p,b):continue
        ws=u.rank8(p,b)
        if len(ws)!=8:continue
        opts.append(dict(b=b,ws=ws,probe=r))
        if len(opts)==4:break
    print('NEW',seq(p),len(opts),flush=True)
    return dict(p=p.hex(),options=opts)
def grade(q):
    path=X/(q.hex()+'.json')
    if path.exists():return read(path)
    rows=measure(project74.verifier,q,cap)
    if not rows or rows[0]['rate'] is None:return
    result=dict(q=q.hex(),value=rows[0])
    atomic(path,result);return result
def launch():
    f,qs=baseline();X.mkdir(exist_ok=True)
    chosen=read(max(D74.glob('q0??.json')))['left']
    pins=V.proof_pins(True);cases=[];floors={}
    for r in read(HOME66/'maximin.json')['rows']:
        p=bytes.fromhex(r['p'])
        if len(p)!=4 or board(p) in pins or not chosen.get(r['p']):continue
        cases.append((p,[z['b'] for z in r['options']]))
        floors[r['p']]=max(z['floor'] for z in r['options'] if not z['shadow'])
    spec=X/'new.json'
    if spec.exists():data=read(spec)
    else:
        with mp.get_context('fork').Pool(min(10,len(cases)),initializer=init_projector) as pool:
            data=pool.map(propose,cases)
        atomic(spec,data)
    paths=set()
    for r in data:
        for item in r['options']:
            a=bytes.fromhex(r['p'])+bytes([item['b']])
            for w in item['ws']:paths.add(a+bytes([w]))
    print('GRADING',len(paths),flush=True)
    with mp.get_context('fork').Pool(16,initializer=init_projector) as pool:
        values={v['q']:v for v in pool.imap_unordered(grade,sorted(paths)) if v}
    for r in data:
        for item in r['options']:
            a=bytes.fromhex(r['p'])+bytes([item['b']])
            after=[values.get((a+bytes([w])).hex()) for w in item['ws']]
            if not all(after):continue
            scores=[v['value']['rate'] for v in after]
            item.update(after=after,shadow=False,floor=min(scores),mean=sum(scores)/8,length=sum(score(v['value']) for v in after)/8)
        complete=[item for item in r['options'] if 'floor' in item]
        r['options']=sorted(complete,key=lambda z:(-z['floor'],z['length']))
        print('SCORED',r['p'],floors.get(r['p']),[(x['b'],x['floor']) for x in r['options']],flush=True)
    atomic(X/'complete.json',dict(profile=ident8(),ms=cap,rows=data))
if __name__=='__main__':launch()
