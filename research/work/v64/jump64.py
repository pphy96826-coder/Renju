"""On a confirmed counter, go directly to an editable Black move within plies 1..10. No middle-game substitution."""
from pathlib import Path
import sys
HOME64=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME64.parent/'solver-v63'/'src'))
from reload63 import *
from risk63 import *
from collections import Counter,defaultdict
import risk63,base63
HASH63='d30be2d1f27cd091998d9ea662368380d284df838ecc492d11b0e83959b37291'
S63=HOME63/'result'
STORE64=HOME64/'jump.sqlite'
def live64():return live63() and not (HOME64/'STOP').exists()
def locked64():
    locked63()
    require(live64() and read(HOME63/'current.json')==read(HOME63/'sealed-result.json') and sha((S63/'delta.json').read_bytes()).hex()==HASH63==read(HOME63/'current.json')['sha256'],'v63 changed')
def load64(search=True):
    locked64()
    if not (HOME64/'cache.json').exists():
        f=resume63()
        f.propagate()
        data=pickle.dumps({k:getattr(f,k) for k in ('paths','actions','source','ordered','rank','trees')},5)
        (HOME64/'cache.dat').write_bytes(data);atomic(HOME64/'cache.json',dict(base=HASH63,profile=ident8(),digest=sha(data).hex()))
    else:
        prefer();data=(HOME64/'cache.dat').read_bytes()
        require(read(HOME64/'cache.json')==dict(base=HASH63,profile=ident8(),digest=sha(data).hex()),'cache')
        f=Forest.__new__(Forest);f.__dict__.update(Safe(io.BytesIO(data)).load());repair8.forest=f;repair8.profile=bytes.fromhex(ident8());f.propagate()
    x=cover_actual(f);y=read(S63/'coverage.json');a=obligations(f);b=read(S63/'edges.json')['open'];c=[p.hex() for p in f.frontier()];d=read(S63/'frontier.json')['paths']
    print('VERIFY',x==y,a==b,c==d,len(a),len(c),S63,flush=True)
    
    require(x==y and a==b and c==d,'base')
    require(not f.bypassed and len(f.gaps)==63 and len(f.ready)==39810 and len(f.frontier())==113,'wrong state')
    if not search:return f
    if not STORE64.exists():copy_db(SEARCH,STORE64)
    use(f,STORE64);supplements(f);solve50.safe=live64;repair51.HOME51=HOME64
    return f
def anchors(u,path):
    # First Black stone H8 stays fixed. Index 8 precedes Black 9. Never try 11 or later.
    skip=[]
    for index in (8,6,4,2):
        if index>=len(path):continue
        p=path[:index];b=path[index]
        if board(p) in u.pins:why='fixed'
        elif defense.block(p) is not None:why='forced'
        elif u.lookup(p):why='complete'
        else:
            yield p,b,list(skip)
            why='next-earlier'
        skip.append([index+1,b,why])
def current(u,f):
    todo=read(HOME63/'joint.json')['todo'];active={t[:18] for v in todo.values() for t in v}
    # Only unresolved roots or lines whose first nine moves remain active.
    cases=[]
    for r in read(HOME63/'review.json')['rows']:
        if r['confirmed'] and r['root'] in todo and len(r['p'])>=20:
            cases.append(('swing',bytes.fromhex(r['p'])+bytes([r['b'],r['w']])))
    exact=read(HOME63/'stress.json')['h9']['hit']
    if exact['a'][:18] in active:cases.append(('forced-defense',bytes.fromhex(exact['a'])+bytes([exact['w']])))
    q=bytes.fromhex('70527e628e72824232909eae9c8d8c9d7c9f81bd')
    require(q.hex() in todo[q[:14].hex()],'wrong line')
    require(defense.block(q)==204,'J2 expected')
    q+=bytes([204,173])
    require(defense.exclude(q) and defense.block(q[:18])==129,'forced sequence')
    require(all(f.rank[rt(q[:i])][0]==q[i] for i in (17,19,21)),'threat rank')
    cases.append(('double-threat',q))
    for hit in read(HOME63/'active.json')['cuts']:
        if hit['a'][:18] not in active:continue
        a=bytes.fromhex(hit['a']);p=a[:-1]
        z=counter63.cut(p,a[-1],f.rank[rt(a)][:8],lambda q,c:f.rank.get(rt(q+bytes([c])),[])[:8])
        if not z:continue
        cases.append((hit['kind'],a+bytes([hit['w']])))
    return cases
def collect(u,f):
    groups={};skipped=Counter()
    for why,path in current(u,f):
        if path[:2].hex() not in ROOTS or not all(path[i] in f.rank.get(rt(path[:i]),[])[:8] for i in range(3,len(path),2)):
            skipped['missing_order']+=1;continue
        a=next(anchors(u,path),None)
        if not a:skipped['fixed']+=1;continue
        p,b,omit=a;k=rt(p)
        g=groups.setdefault(k,dict(p=p.hex(),exclude=[],cases=[]))
        if b not in g['exclude']:g['exclude'].append(b)
        g['cases'].append(dict(line=path.hex(),why=why,skipped=omit))
    print('EARLY',len(groups),sum(len(g['cases']) for g in groups.values()),skipped,flush=True)
    return list(groups.values())
def alternate(u,g):
    p=bytes.fromhex(g['p'])
    options=measure(u,p,3600,4,g['exclude'])
    if p.hex()=='70527e628e72' and 110 not in g['exclude'] and all(o['move']!=110 for o in options):
        options.append(dict(move=110,source='sibling F8'))
    for r in options:
        b=r['move'];d=step(u,p,b)
        if not d or d.get('terminal'):r['state']='not-ranked';continue
        r.update(state='tested',ws=d['ws'],miss=d['miss'])
        if defense.refutes(p,b,d['ws']) is not None:r['state']='refuted'
    return dict(**g,options=options)
def task(g):
    with tempfile.TemporaryDirectory(dir=HOME64) as td:
        u=Local8(td);u.counts=Counter()
        try:
            doc=alternate(u,g)
            print('JUMP',len(g['p'])//2+1,seq(bytes.fromhex(g['p'])),seq(g['exclude']),[(seq([x['move']]),x['state'],len(x.get('miss',[]))) for x in doc['options']],flush=True)
            return doc
        finally:u.close()
def batch():
    f=load64()
    with tempfile.TemporaryDirectory(dir=HOME64) as td:
        u=Local8(td);u.counts=Counter()
        try:groups=collect(u,f)
        finally:u.close()
    require(groups,'no early counter')
    with mp.get_context('fork').Pool(min(len(groups),10)) as pool:rows=pool.map(task,groups,chunksize=1)
    locked64();atomic(HOME64/'jumps.json',dict(base=HASH63,profile=ident8(),rows=rows))
    print('CHECKED',len(rows),flush=True)
if __name__=='__main__':batch()




