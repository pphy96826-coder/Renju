"""Independent full replay. One parent policy, verified by the original dual referee on all leaves.
Partition only at explicit nodes. Every split node is checked afresh, including its complete white set."""
from compose47 import *
CHECK=HOME47/'dual'
def prefix(r,p,t):
    a=p+bytes([t['black']]);pins=V.proof_pins(True)
    if p==ANCHOR:
        require(a==P7 and not t['groups'] and set(map(int,t['subs']))==root(r),'first split')
        return 1
    require(legal47(p,r,pins),'unreachable split')
    b=a[-1];pin=pins.get(board(p))
    require((not pin or pin[0]==b) and V.in_area(b,p),'bad black')
    legal=check_action(r,p,b);require(legal and set(legal)==set(range(226))-set(a),'white')
    covered=set(map(int,t['subs']));rows=[]
    for line,h in t['groups']:
        for w in points(int(h,16)):
            q=a+bytes([w])
            require(w not in covered and C.admissible(q,line,pins),'duplicate or inadmissible')
            covered.add(w);rows.append((q,dict(lines=[line])))
    require(covered==set(legal)-{225},'coverage')
    if rows:
        for ans,(q,kw) in zip(V.ask_many(r,rows),rows,strict=True):
            l=kw['lines'][0]
            require(ans.get('vcf')==l and V.vcf_within(r,q,l,35),'split leaf')
    return 1+len(rows)
def check_chunk(i):
    q,t,n,split,sha0=work[i];target=CHECK/(q.hex()+'.json')
    if target.exists():
        v=read(target);require(v['digest']==sha0 and v['n']==n and v['parent']==root_hash and v['ref']==judge,'old chunk')
        return n
    if not go():return 0
    start=time.monotonic()
    if split:
        r=Referee()
        try:v=prefix(r,q,t)
        finally:r.close()
    else:v=cl.verify(compile_doc(q,t),True)
    require(v==n,'node count')
    atomic(target,dict(parent=root_hash,ref=judge,p=seq(q),digest=sha0,n=v,seconds=round(time.monotonic()-start,4),split=split))
    return n
def plan(t,base=ANCHOR,limit=16500):
    pieces=[];sizes={}
    def calc(x):
        n=1
        if 'subs' in x:
            n+=sum(calc(v) for v in x['subs'].values())+sum(int(m,16).bit_count() for l,m in x['groups'])
        sizes[id(x)]=n;return n
    total=calc(t)
    def visit(p,x):
        n=sizes[id(x)];split=n>limit
        if split:
            n=1+sum(int(h,16).bit_count() for line,h in x['groups'])
            for w,u in x['subs'].items():visit(p+bytes([x['black'],int(w)]),u)
        pieces.append((p,x,n,split,sha(cl.js(x)).hex()))
    visit(base,t)
    require(total==sum(z[2] for z in pieces) and len(set(z[0] for z in pieces))==len(pieces),'partition')
    return sorted(pieces,key=lambda z:-z[2])
def run():
    global work,judge,root_hash
    ready();CHECK.mkdir(exist_ok=True)
    start=time.monotonic()
    z=read(path47(ANCHOR));judge=z['original'];root_hash=z['digest']
    require(sha(Path('course-proof').read_bytes()).hex()==judge and z['cap']==35 and z['path']==seq(ANCHOR),'identity')
    t=load47(ANCHOR);work=plan(t)
    require(sum(x[2] for x in work)==z['nodes'],'size')
    print('START',len(work),sum(x[3] for x in work),z['nodes'],root_hash,flush=True)
    total=0
    with mp.get_context('fork').Pool(int(sys.argv[1]),maxtasksperchild=120) as pool:
        for j,n in enumerate(pool.imap_unordered(check_chunk,range(len(work)),chunksize=1),1):
            total+=n
            if j%35==0 or j==len(work):
                print('VERIFIED',j,total,round(time.monotonic()-start,1),flush=True)
    require(total==z['nodes'] and go(),'incomplete')
    require(virtual(ANCHOR,t)==(root_hash,total),'digest')
    report=dict(root=seq(ANCHOR),after=seq(P7),judge=judge,cap=35,nopass=True,sha256=z['sha256'],digest=root_hash,nodes=total,
        chunks=len(work),split=sum(v[3] for v in work),time=time.monotonic()-start,workers=int(sys.argv[1]),white=len(t['subs']),source=sha(Path(__file__).read_bytes()).hex(),
        manifest={q.hex():sha((CHECK/(q.hex()+'.json')).read_bytes()).hex() for q,_,_,_,_ in work},passed=True)
    atomic(HOME47/'verified.json',report)
    print('PASS',total,report['time'],flush=True)
if __name__=='__main__':
    with (HOME47/'dual.lock').open('a') as guard:
        fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB);run()
