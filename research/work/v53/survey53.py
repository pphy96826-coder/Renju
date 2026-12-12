"""Keep competing Black-5 attacks distinct, with an independently replayed certificate per White-6 reply."""
from base53 import *
from shape50 import straight
from pilot50 import step
from affine51 import D4,delta,forward,backward
from collections import defaultdict
def options53(f):
    universe=[p for k,p in f.paths.items() if len(p)==4]
    proposals=defaultdict(dict)
    for p in universe:
        if rt(p) not in f.gaps:continue
        selected=f.actions[rt(p)]
        def add(b,origin):
            if b is None or b in p or not V.in_area(b,p):return
            proposals[p].setdefault(b,origin)
        add(selected,dict(mode='current'))
        for b in straight(p):add(b,dict(mode='line'))
        for i,r in enumerate(D4):
            for q in universe:
                if p==q:continue
                for a in q[::2]:
                    tr=(i,*delta(a,r[p[0]]))
                    if {forward(v,tr) for v in p[::2]}!=set(q[::2]) or {forward(v,tr) for v in p[1::2]}!=set(q[1::2]):continue
                    b=backward(f.actions[rt(q)],tr)
                    add(b,dict(mode='aligned',reference=q.hex(),transform=tr,source=f.actions[rt(q)]))
    return [(p,b,tip) for p in sorted(proposals) for b,tip in proposals[p].items()]
def preview(tasks):
    guard53();rows=[]
    with tempfile.TemporaryDirectory(dir=HOME53) as td:
        u=Local8(td);u.counts=Counter()
        try:
            for q,b,tip in tasks:
                act=step(u,q,b)
                if not act or len(act['ws'])!=8:continue
                a=q+bytes([b]);certs=[u.issue(a+bytes([w]),u.lookup(a+bytes([w]))) for w in act['ws'] if w not in act['miss']]
                blob=gzip.compress(js(certs).encode(),compresslevel=5,mtime=0)
                name='preview/'+sha(blob).hex()+'.json.gz'
                (HOME53/name).write_bytes(blob)
                rows.append(dict(p=list(q),b=b,ws=act['ws'],solved=[w for w in act['ws'] if w not in act['miss']],file=name,origin=tip))
            print('PREVIEW',len(rows),sum(len(x['solved']) for x in rows),flush=True)
        finally:u.close()
    return rows
def survey():
    f=warm53(False);items=options53(f)
    print('SURVEY',len(items),Counter(t['mode'] for _,_,t in items),flush=True)
    (HOME53/'preview').mkdir(exist_ok=True)
    with mp.get_context('fork').Pool(4,maxtasksperchild=4) as pool:
        rows=[r for batch in pool.map(preview,[items[i:i+6] for i in range(0,len(items),6)],chunksize=1) for r in batch]
    atomic(HOME53/'preview.json',dict(profile=ident8(),base=HASH52,rows=rows))
    frontier=set(map(rt,f.frontier()))
    for x in rows:
        if x['origin']['mode']=='current':
            p=bytes(x['p'])+bytes([x['b']])
            for w in x['solved']:
                if rt(p+bytes([w])) in frontier:print('EXACT',seq(p+bytes([w])),flush=True)
    print('END SURVEY',len(rows),Counter((x['origin']['mode'],len(x['solved'])) for x in rows),flush=True)
if __name__=='__main__':survey()

