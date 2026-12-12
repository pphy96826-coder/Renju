"""Incremental planner. Search only the live cut and cache completed searches."""
from advance import *
from agenda import execute
from explore import scorejob
from release import build
def refresh(g):
    g.good.clear()
    for k,opts in sorted(g.options.items(),key=lambda x:-len(x[0])):
        for a,tag in opts.items():
            ws=g.gaps.get(a)
            if ws is None:
                m=reply_mask(a)
                if m is None:continue
                ws=bits(m)
            # Evidence is append-only. A covered edge never reopens.
            gap=[w for w in ws if not g.proof(a+bytes([w]))]
            g.gaps[a]=gap
            if not gap and k not in g.good:g.good[k]=(a,None,tag)
    g.left={p:[w for w in ws if not g.proof(p+bytes([w]))]for p,ws in g.left.items()}
    g.left={p:v for p,v in g.left.items()if v}
def choose(g,qs,n,pool,name):
    opts=defaultdict(list);jobs=[];seen=set()
    for q in qs:
        for b in gate(q,6)[:7]:
            a=q+bytes([b])
            if a in g.gaps or reply_mask(a)is None:continue
            jobs.append(a)
    for a,z,c in pool.imap_unordered(scorejob,jobs):
        opts[a[:-1]].append((sum(not w[1]for w in z),len(z),c,a))
    # A poor short probe is a ranking hint only, never a proven refutation.
    acts=[min(opts[q])[-1]for q in qs if opts[q]]
    needq={}
    for a in acts:
        g.opt(a,'opts'+name)
        for w in bits(reply_mask(a)):
            child=a+bytes([w]);k=canon(child)[0]
            if k not in g.trials and not g.proof(child):needq.setdefault(k,child)
    rows=list(pool.imap_unordered(do,needq.values(),chunksize=3))
    dump(OUT/('wave'+name+'.json.gz'),rows);dump(OUT/('opts'+name+'.json.gz'),[a.hex()for a in acts])
    for h,t,c in rows:g.add(bytes.fromhex(h),t,'wave'+name)
    print('EXPAND',name,len(jobs),len(acts),len(rows),sum(bool(r[1])for r in rows),flush=True)
def run(n,cycles):
    started=time.monotonic()
    with mp.get_context('fork').Pool(n)as pool:
        g=load()
        def mark(tag):
            refresh(g);g.report(tag)
            d=report(tag)
            print('PROGRESS',tag,sum(len(d['left'].get(p.hex(),[]))for p in ROOTS.values()),len(d['frontier']),round(time.monotonic()-started,1),flush=True)
            return d
        base=0
        while (OUT/('patchz'+str(base)+'.json.gz')).exists():base+=1
        doc=mark(('start' if base else 's')+str(8+2*base))
        before={p+bytes([w]) for p in ROOTS.values()for w in g.left.get(p,[])}
        done={canon(bytes.fromhex(h))[0] for path in OUT.glob('patch*.json.gz')for h,t,*_ in read(path)}
        for i in range(base,base+cycles):
            tag='z'+str(i)
            qs=[q for q in queue(doc,9) if canon(q)[0] not in done]
            candidates={canon(q)[0]:q for q in qs}
            out=list(execute(pool,n,dependencies(doc),candidates,boost))
            print('REPAIR',tag,len(qs),sum(bool(r[1])for r in out),flush=True)
            dump(OUT/('patch'+tag+'.json.gz'),out)
            for h,t,*_ in out:
                q=bytes.fromhex(h);g.add(q,t,'patch'+tag);done.add(canon(q)[0])
            doc=mark('s'+str(9+2*i))
            qs=select(doc,[],14)[:250]
            if not qs:break
            choose(g,qs,n,pool,tag)
            doc=mark('s'+str(10+2*i))
    build(g,'proof77' if not base else 'proof-next'+str(base),before if base else None)
if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]))
