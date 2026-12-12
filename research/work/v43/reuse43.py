"""Project local non-pass strategies onto the active ranked prefix. Never alter a live rank file."""
from jobs import *
import closure43 as A,gzip
def project(s,g,p,i=0):
    nodes=g['nodes'];memo={}
    def take(q,j):
        z=nodes[j]
        if j in memo:
            require(memo[j][0]==board(q),'transposition')
            return memo[j][1]
        if 'white' not in z:return V.from_json(dict(nodes=[z]))
        b=z['black'];a=q+bytes([b]);white=z['white']
        require(set(white)==set(map(str,set(range(225))-set(a))),'nonpass gap')
        legal=[w for w in range(225) if w not in a and V.in_area(w,a)]
        old=s.frozen.get(board(a).hex(),[])[:]
        order=s.get_rank(a,legal)
        if not order or len(order)!=min(s.width,len(legal)):return
        require(order[:min(len(old),len(order))]==old[:len(order)],'frozen rank changed')
        sub={}
        for w in order:
            child=take(a+bytes([w]),white[str(w)])
            if not child:return
            sub[w]=child
        t=('g',b,tuple(order),sub)
        memo[j]=(board(q),t)
        return t
    t=take(p,i)
    if t:
        z=V.plan_json(p,t)
        verify(s.r,p,z,s.width,s.frozen,s.h,s.max_ply)
        return z

def run(publish):
    m=read(V.RUN/'manifest.json')
    require(m['width']==4 and m['max_ply']==35 and m['phases']['2']['complete'],'phase changed')
    note=read(Y/'repair.json');raw=(Y/'repair.json.gz').read_bytes()
    require(sha(raw).hex()==note['archive'] and note['snapshot']==read(Y/'closure.json')['snapshot'],'repair digest')
    docs=json.loads(gzip.decompress(raw))
    require(len(docs)==note['stats'].get('resolved',0),'count')
    qmap=collections.defaultdict(list);stat=collections.Counter();saved=[]
    for w in [2,4]:
        docs.append(json.loads(gzip.decompress((Y/('nopass-from-'+str(w)+'.json.gz')).read_bytes())))
    for g in docs:
        require(g['cap']==35,'wrong cap')
        stat['all_replayed']+=A.verify(g,True)
        q=bytes(g['path']);i=0
        if 'added_white' in g:
            root=g['nodes'][0];w=g['added_white']
            q+=bytes([root['black'],w]);i=root['white'][str(w)]
        if not V.valid(q) or q[:2].hex() not in ROOTS:
            stat['outside_ranked_path']+=1;continue
        qmap[q[:2]].append((q,g,i))
    db=Graph(4,35)
    try:
        for root,items in qmap.items():
            with sandbox(root,35,100) as s:
                original={k:v[:] for k,v in s.frozen.items()}
                for q,g,i in items:
                    require(room(),'STOP or disk')
                    if not reachable(q,s.r,s.h):stat['unreachable']+=1;continue
                    z=project(s,g,q,i)
                    if not z:stat['rank_pending']+=1;continue
                    stat['rank_verified']+=1
                    if db.options(q,1):stat['known']+=1;continue
                    if publish:
                        h=db.put(s.r,q,z,s.frozen,'all-replies-projected')
                        verify(s.r,q,db.unpack(h,q),4,s.frozen,s.h,35)
                        stat['added']+=1
                        saved.append(dict(path=seq(q),digest=h.hex(),graph=z,ranks=required(V,z)))
                require(all(s.frozen.get(k,[])[:len(v)]==v for k,v in original.items()),'prefix')
        result=dict(snapshot=note['snapshot'],stats=dict(stat),published=saved,mode='publish' if publish else 'check')
        atomic(Y/('reuse43.json' if publish else 'project43-check.json'),result)
        print(result['mode'],dict(stat),flush=True)
    finally:db.close()
if __name__=='__main__':
    with (Y/'project43.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run('--publish' in sys.argv)
