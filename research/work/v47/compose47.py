"""Exact-policy composition verified on new white domain and unchanged exact-path children."""
from stream47 import *
SEALS=HOME47/'receipts';SEALS.mkdir(exist_ok=True)
def fetch47(q):
    t=load47(q);f=path47(q)
    if not t and len(q)==8 and q[7] not in absent():
        t=readproof(q[7]);f=PROOFS/(str(q[7])+'.json')
    if not t and piece_path(q).exists():
        u=read_piece(q);save47(q,u,'transposition fully replayed');t=load47(q)
    if not t:return
    if not f.exists():f=piece_path(q)
    z=read(f);require(z['path']==seq(q),'wrong path')
    h,n=virtual(q,t)
    require(h==z['digest'] and n==z.get('nodes',z.get('n')),'wrong proof')
    return t,dict(digest=h,nodes=n,path=seq(q),ref=str(f.relative_to(HOME47.parent)))
def join47(r,label,row):
    a=moves(row['after']);q=a[:-1];tic=time.monotonic()
    if path47(q).exists():
        print('KNOWN',label,read(path47(q))['nodes']);return True
    missing=[];parts={};data={}
    if q==ANCHOR:
        require(a==P7 and not row['groups'] and root(r)==set(row['points']),'parent domain')
        missing=[w for w in absent() if not path47(a+bytes([w])).exists()]
    else:
        missing=missing47(row)
    if missing:
        print('OPEN',label,len(missing),seq(bytes(missing[:14])));return False
    for w in sorted(row['points']):
        u,z=fetch47(a+bytes([w]))
        parts[str(w)]=u;data[str(w)]=z
    t=dict(black=a[-1],groups=row['groups'],subs=parts)
    leaves=0 if q==ANCHOR else verify_root(r,a,t)
    require(len(parts)+leaves==225-len(a),'missing white')
    t=json.loads(js(t));h,n=virtual(q,t)
    require(n==1+leaves+sum(j['nodes'] for j in data.values()),'nodes')
    f=path47(q);src=read(OUT/'scan.json')['judge']
    test=dict(label=label,after=seq(a),digest=h,nodes=n,inputs=data,fresh=leaves,judge=src,cap=35,nopass=True,
              seconds=time.monotonic()-tic,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    with (LIB/'write.lock').open('a') as guard:
        fcntl.flock(guard,fcntl.LOCK_EX)
        require(go() and not f.exists(),'run changed')
        dg=pack(t,f.with_suffix('.json.gz'))
        atomic(SEALS/(h+'.json'),test)
        atomic(f,dict(path=seq(q),key=board(q).hex(),nodes=n,digest=h,sha256=dg,cap=35,via='compose '+label,first=co(a[-1]),original=src))
    print('OK',label,n,leaves,round(test['seconds'],3),h)
    return True
def series():
    spine=read(OUT/'spine.json')['sites']
    yield 'c6',getmap('c6')
    yield 'left',mainrow('left')
    yield 'h12',read(OUT/'map-altH12F11.json')
    for k in ('b6','d6','c6r','d7r','g10','j8','k7','f12r','g11','i8'):
        if keypath(k).exists():yield k,getmap(k)
    yield 'right',mainrow('right')
    yield 'f6',read(OUT/'map-g6alt.json')
    for row in reversed(spine[:4]):yield 'sp'+str(row['black']),row
    yield 'parent',dict(after=seq(P7),points=sorted(set(range(225))-set(P7)),groups=[])
def compose():
    ready();guard=read(HOME47/'stream.json')
    require(guard['passed'] and guard['source']==sha((HOME47/'src/stream47.py').read_bytes()).hex(),'selftest')
    require(sha(Path('course-proof').read_bytes()).hex()==read(OUT/'scan.json')['judge'],'judge')
    r=Referee()
    try:
        for k,z in series():join47(r,k,z)
    finally:r.close()
if __name__=='__main__':
    with (HOME47/'compose.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        compose()


