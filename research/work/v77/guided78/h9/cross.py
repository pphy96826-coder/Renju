from transplant import *
def load_snapshot(name=None):
    if not name:name=sorted(OUT.glob('coh*.json.gz'))[-1].name.split('.')[0]
    d=report(name);print('snapshot',name)
    return {bytes.fromhex(h):v for h,v in d['gaps'].items()}
def compare(name=None):
    g=load_snapshot(name);ix=defaultdict(list)
    for a,v in g.items():ix[colored(a[:-1]),a[-1]].append(a)
    sources=set()
    for root in ['I8 G10 H10','I8 G10 G9']:
        p=start(root);print('ROOT',root)
        for a,v in sorted(g.items(),key=lambda x:(len(x[0]),len(x[1]),x[0])):
            if not a.startswith(p)or len(v)>8 or len(a)>23:continue
            s=mkey(a)
            if s is None:continue
            u=[(len(g[o]),o) for o in ix.get((colored(s[:-1]),s[-1]),[])if len(g[o])<30]
            if not u:continue
            _,o=min(u)
            won=[w for w in v if reflect(w)>=0 and reflect(w)not in g[o]]
            if len(a)<=9 or won:
                print(seq(a[5:]),seq(v[:7]),'<-',seq(o[5:]),seq(g[o][:6]),'recover',seq(won),flush=True)
                for w in won:sources.add(o+bytes([reflect(w)]))
    return sources
if __name__=='__main__':
    s=compare(sys.argv[1]if len(sys.argv)>1 else None)
    print('request',len(s))
    for a in sorted(s,key=lambda p:(len(p),p))[:12]:print(seq(a))
