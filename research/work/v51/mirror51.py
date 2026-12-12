"""Reflection across H9-I8, a partial isometry on the 15x15 board. Always verify on the destination."""
from seal51 import *
from transfer50 import move
H9=moves('H8 H9 I9')
def mirror(v):
    if type(v)!=int or not 0<=v<225:return None
    y,x=divmod(v,15)
    return 15*(x-1)+y+1 if x>=1 and y<=13 else None
def mirrored(p):
    if not p.startswith(H9):return
    coords=[mirror(b) for b in p[3:]]
    if None in coords:return
    return H9+bytes(coords)
def base_result():
    guard();f=fast51();meta=read(HOME51/'result/delta.json')
    require(meta['previous']==SNAP and meta['missing']==775 and meta['open']==250,'unexpected v51')
    apply(f,meta['labels'])
    for src in meta['stage']:promote(f,src)
    require(report8(f)['rows']==read(HOME51/'result/pressure.json')['rows'],'v51 drift')
    extra=cover_actual(f)
    require(extra==read(HOME51/'result/coverage.json'),'scope moved')
    return f
def collect(f):
    # Reindex every node in the verified forest, including interior non-parent positions.
    lookup={};lineage={};roots={};opened=defaultdict(list)
    def visit(q,t,p):
        k=rt(q)
        if k in lookup:return
        lookup[k]=t;lineage[k]=q
        if t[0]=='g':
            for w,c in t[3].items():visit(q+bytes([t[1],w]),c,p)
    for k in f.maximal:
        p=f.paths[k]
        if p.startswith(H9):visit(p,f.ready[k],p)
    for p,t in boundary(f).values():
        if p.startswith(H9):visit(p,t,p)
    for k,v in f.gaps.items():
        p=f.paths[k]
        if not p.startswith(H9):continue
        b=f.actions[k];a=p+bytes([b]);ws=f.rank[rt(a)][:8]
        children={w:rt(a+bytes([w])) for w in ws}
        opened[k]=(b,ws,children);lineage[k]=p
    return lookup,opened,lineage
def scan(f,save=True):
    trees,openings,ancestry=collect(f)
    origin=read(HOME51/'result/pressure.json')['rows'][0]
    allowed=f.rank[rt(H9)][:8];obs=[];summary=Counter()
    for w in allowed:
        a=H9+bytes([w]);b=mirrored(a)
        require(b and mirrored(b)==a and b[-1] in allowed,'not paired')
        src=openings[rt(b)];target=openings[rt(a)]
        mapped=mirror(src[0]);obs.append(dict(w=w,donor=b[-1],b=target[0],proposal=mapped,
            same=mapped==target[0],target=target[1],source=src[1],project=[mirror(t) for t in src[1]]))
        print('PAIR',co(w),'from',co(b[-1]),'want',co(target[0]),'offer',co(mapped),flush=True)
    def classify(p):
        b=mirrored(p)
        if not b:return 'edge'
        if b==p or rt(b)==rt(p):return 'fixed'
        k=rt(b)
        if k in trees:return 'proven'
        if k in openings:return 'partial'
        return 'none'
    dist=Counter()
    for p in f.frontier():
        if p.startswith(H9):summary[classify(p)]+=1;dist[co(p[3]),classify(p)]+=1
    extras=Counter(classify(f.paths[k]) for k in f.gaps if f.paths[k].startswith(H9))
    print('VERIFIED',len(trees),'FRONTIER',summary,'OPEN',extras,'SOURCE',dist,flush=True)
    if save:atomic(HOME51/'local-axis.json',dict(profile=ident8(),base=sha((HOME51/'result/delta.json').read_bytes()).hex(),pairs=obs,frontier=summary,gaps=extras))
    return trees,openings,ancestry
if __name__=='__main__':scan(base_result())
