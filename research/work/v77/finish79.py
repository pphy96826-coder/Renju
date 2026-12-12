from stage79 import *
FINAL=DATA/"checked79"
from long78.split import subgraph
from bridge27 import Plus
from sym.symmetry import REPS
class Source79(tr.Source):
    def __init__(self):
        self.exact={};self.assist={};self.options=defaultdict(dict);self.previous={};self.tags={}
    def add(self,q,t,tag):
        if not t:return
        def visit(a,i):
            k=key(a)
            if k in self.exact or k in self.previous:return
            b,d,f,*tail=t[i]
            if d<=19:
                self.exact[k]=(tag,t if i==len(t)-1 else subgraph(t,i));return
            require(f>=0 or f==-3,'long leaf')
            self.exact[k]=(tag,b)
            if f>=0:visit(a+bytes([b,f]),tail[0])
            else:
                overrides=dict(zip(tail[1::2],tail[2::2]))
                for w in range(225):
                    if w not in a and w!=b:visit(a+bytes([b,w]),overrides.get(w,tail[0]))
        visit(q,len(t)-1)
    def candidates(self,q):
        k=key(q)
        if k in self.previous:
            yield self.previous[k];return
        if k in self.exact:yield self.exact[k]
        if len(q)==4:
            for b,tag in self.options[k].items():yield tag,b
        if len(q)==6:
            a=key(q[:4]),q[4]
            if a in self.assist:
                gd,ex=self.assist[a]
                t=ex.get(q[-1],gd)
                if t and t[-1][1]<=19:yield 'probe-target',t
        yield from base.candidates(q)
    def neighbours(self,q,limit):
        if len(q)==6 and (key(q[:4]),q[4]) in self.assist and key(q)not in remaining:
            return
        yield from base.neighbours(q,limit)
def one(w):
    src=Source79()
    stem='H8-'+w+'-I7'
    orig=json.loads(gzip.decompress((OUT79/(stem+'.proof.json.gz')).read_bytes()))
    for h,t,tag in orig['proofs']:
        a=bytes.fromhex(h);k=key(a if t else a[:-1]);src.previous[k]=tag,t or a[-1]
    x=pt(w)
    for h,book in slices.items():
        if bytes.fromhex(h)[1]!=x:continue
        for ky,(move,srcw,kk)in book.items():
            src.previous.setdefault(bytes.fromhex(ky),('d4-'+srcw+'-'+str(kk),move))
    for h,t,tag in extra:
        q=bytes.fromhex(h)
        if x in q[1::2]:src.add(q,t,tag)
    for h,z in probes.items():
        a=bytes.fromhex(h)
        if x not in a[1::2]or z['misses']>5:continue
        q=a[:-1];k=key(q)
        src.options[k][a[-1]]=tags.get((k,a[-1]),'probe-alternative')
        src.assist[k,a[-1]]=z['guide'],dict(z['exceptions'])
        for v,t in z['exceptions']:
            if t and t[-1][1]>19:src.add(a+bytes([v]),t,'probe-extended')
    p=tr.opening(x)
    r=tr.apply(src,p,[v for v in range(225)if v not in p],FINAL,1,8)
    require(all(not c['absolute_bound']or r['routes'][s]['absolute_bound']for s,c in old[w].items()),'regression')
    for h in slices:
        q=bytes.fromhex(h)
        if q[1]==x:require(r['routes'][name(q[3])]['absolute_bound'],'unused compatible strategy '+h)
    return w,r['verified'],r['unresolved'],r['seconds']
def run():
    global probes,base,extra,remaining,old,tags,slices
    old=profiles(OUT79);remaining={key(g) for gs in unresolved().values()for g in gs}
    base=tr.Source();probes=fetch('probes')
    extra=[(h,t,'repair19')for h,t in fetch('extra').items()]+[(h,t,'repair25')for h,t in fetch('hard').items()]+[(h,t,'scout25')for h,(t,l)in fetch('scouts').items()]
    extra=[(h,t,'bonus') for h,t in fetch('bonus').items()]+extra
    slices={}
    for path in WORK.glob('d4-*.json.gz'):slices.update(json.loads(gzip.decompress(path.read_bytes())))
    require(len(slices)==16,'incomplete slices')
    tags={}
    if (DATA/'ranks79.json').exists():
        choices=readfile(DATA/'ranks79.json')
        b5=readfile(DATA/'b5index.json')
        for q in unresolved():
            for entry in choices[name(q[1])]:
                k=entry['k'];v=tr.INV[k][q[3]];s=next(p for p in ROOTS if name(p[1])==entry['src'])
                h=(s+bytes([v])).hex()
                if h in b5:tags.setdefault((key(q),tr.D4[k][b5[h]]),'trial-'+entry['src']+'-d4-'+str(k))
        order={k:i for i,k in enumerate(dict.fromkeys(tags))}
        def priority(h):
            a=bytes.fromhex(h)
            return order.get((key(a[:-1]),a[-1]),1000000)
        probes=dict(sorted(probes.items(),key=lambda x:priority(x[0])))
    print('ready',len(extra),len(tags),flush=True)
    FINAL.mkdir(exist_ok=True)
    done={}
    with mp.get_context('fork').Pool(27)as pool:
        for root,n,g,s in pool.imap_unordered(one,old):
            done[root]=dict(verified=n,pending=g,seconds=s)
            closed=sum(z['verified']==222 for z in done.values());count=sum(z['verified']for z in done.values())
            tr.write(FINAL/'summary.json',dict(source=snapshot()[0],total=27,reviewed=len(done),roots=done,closed_roots=closed,verified=count,target=5994,untested=222*(27-len(done)),unresolved=len(done)*222-count,complete=closed==27 and count==5994))
            print(root,n,g,s,flush=True)
if __name__=='__main__':run()
