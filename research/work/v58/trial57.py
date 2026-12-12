"""Standalone, all-empty White no-pass test. Run --judge from puyue-i7-stage."""
import sys, json, hashlib, time, argparse, gzip, collections
from pathlib import Path
D=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def points(m):
    need(0<=m<1<<225,'mask bounds')
    while m:
        yield (m&-m).bit_length()-1
        m&=m-1
def bits(seq):return sum(1<<w for w in set(seq))
def prefix(p,r):
    need(p[0]==112 and len(p)%2==0 and len(p)==len(set(p)) and max(p)<225,'prefix')
    if not r:return
    need(V.valid(p) and not V.extends_white_five(p),'bad prefix')
    for j in range(2,len(p),2):
        q,b,w=p[:j],p[j],p[j+1];pin=pins.get(board(q))
        need((not pin or pin[0]==b) and V.in_area(b,q) and w in (check_action(r,q,b) or []),'invalid prefix')
def encode(row,mode,r):
    # Same regular skeleton and same candidate lists for both arms. The masks
    # only propose witnesses. An entire completed tree is rejudged from scratch.
    counts=collections.Counter();missing=[]
    def go(p,t):
        b=t['b'];a=p+bytes([b]);domain=((1<<225)-1)^bits(a)
        need(len(a)<=33 and len(set(a))==len(a) and 0<=b<225,'attack')
        if r:
            pin=pins.get(board(p));ws=check_action(r,p,b)
            need((not pin or pin[0]==b) and V.in_area(b,p) and ws and len(ws)==226-len(a)
                and set(ws)==set(range(226))-set(a),'action/domain')
            counts['outside']+=sum(not V.in_area(w,a) for w in points(domain))
        counts['white']+=domain.bit_count();counts['branches']+=1
        left=domain;groups=collections.defaultdict(int);subs={};pool=[]
        for line,h in t['groups']:
            mask=int(h,16);need(mask and not mask&~left,'overlap')
            left^=mask;pool.append(line)
            if mode=='mask':groups[tuple(line)]|=mask
        for w in list(points(left)):
            child=t['kids'].get(str(w),{})
            if 'kids' in child:
                subs[str(w)]=go(a+bytes([w]),child);left^=1<<w
        need(left==int(t['residual'],16),'residual')
        todo=left if mode=='mask' else domain^bits(map(int,subs))
        for w in points(todo):
            q=a+bytes([w]);line=None
            if r:
                candidates=[u for u in pool if not set(u)&set(q)]
                if candidates:
                    ans=r.ask(q,lines=candidates,search=False);counts['point_queries']+=1
                    need('error' not in ans,'referee');line=ans.get('vcf')
                    need(not line or line in candidates,'unexpected line')
                if not line:
                    ans=r.ask(q,lines=[],search=True);counts['native_queries']+=1
                    need('error' not in ans,'native');line=ans.get('vcf')
            if line:groups[tuple(line)]|=1<<w
            else:missing.append(q.hex())
        counts['groups']+=len(groups)
        return dict(black=b,groups=[[list(t),hex(m)] for t,m in sorted(groups.items())],subs=subs)
    t=go(bytes(row['p']),row['tree'])
    return t,counts,missing

def expand(p,t):
    nodes=[]
    def go(p,n):
        i=len(nodes);nodes.append(None)
        b=n['black'];a=p+bytes([b]);kids={}
        for w,c in n['subs'].items():kids[w]=go(a+bytes([int(w)]),c)
        for line,h in n['groups']:
            for w in points(int(h,16)):
                need(str(w) not in kids,'overlap')
                kids[str(w)]=len(nodes);nodes.append(dict(vcf=line))
        need(set(kids)==set(map(str,set(range(225))-set(a))),'missing White')
        nodes[i]=dict(black=b,white=kids)
        return i
    go(p,t)
    return dict(path=list(p),cap=35,nodes=nodes)

def run(i,row,mode):
    start=time.monotonic();r=Referee() if args.judge else None
    try:
        p=bytes(row['p']);prefix(p,r);tree,c,gaps=encode(row,mode,r)
    finally:
        if r:r.close()
    t=time.monotonic()
    out=dict(id=i,mode=mode,kind=row['kind'],path=row['path'],counts=c,gaps=gaps,verified=False)
    if not gaps:
        doc=expand(p,tree)
        need(cl.verify(doc,args.judge)==len(doc['nodes']),'verification size')
        raw=cl.js(doc);compact=cl.js(dict(path=list(p),cap=35,tree=tree))
        out.update(verified=args.judge,nodes=len(doc['nodes']),expanded_bytes=len(raw),
                   compact_bytes=len(compact),digest=hashlib.sha256(raw).hexdigest())
        if args.judge:(dest/(str(i)+'-'+mode+'.json.gz')).write_bytes(gzip.compress(compact,mtime=0))
    out.update(build_s=round(t-start,5),verify_s=round(time.monotonic()-t,5))
    print(json.dumps(out,separators=(',',':')),flush=True)
    return out

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--judge',action='store_true')
    ap.add_argument('--paired',action='store_true');ap.add_argument('--limit',type=int,default=12)
    ap.add_argument('--dest',type=Path);args=ap.parse_args()
    source=D/'sample57.json';data=json.loads(source.read_bytes())
    if args.judge:
        sys.path.insert(0,str(Path.cwd()))
        import source_h8_rapfi_width_v21 as V
        from stage import Referee,check_action,board
        from source_h8_width_guard_v24 import scoped_room
        pins=V.proof_pins(True);home=V.W
        need(sha(Path(V.__file__))==data['driver'] and sha(Path('course-proof'))==data['referee'],'driver')
        need(sha(home/'solver-v56/result/delta.json')==data['base'],'wrong snapshot')
        dest=args.dest or D/'trial-out';dest.mkdir(exist_ok=False)
    else:
        need(not args.paired,'--paired needs original referee')
        home=D.parent/'bundle56/base'
    sys.path.insert(0,str(home/'graph-v43/src'))
    import closure43 as cl
    need(sha(Path(cl.__file__))==data['closure'],'verifier')
    results=[]
    for i,row in enumerate(data['sample'][:args.limit]):
        order=['point','mask'][::(-1 if i%2 else 1)] if args.paired else ['mask']
        for mode in order:
            if args.judge:need(scoped_room() and not (home/'solver-v57/STOP').exists(),'STOP')
            results.append(run(i,row,mode))
            if args.judge:
                (dest/'results.json').write_bytes(cl.js(dict(sample=sha(source),base=data['base'],rows=results)))

