from smart import *
def focus(n):
    doc=report('s19');dep=dependencies(doc);before=set(dep)
    cohort=set.union(*(ks for q,ks in dep.items()if len(ks)==1 or group(q)=='H11'))
    tips={canon(bytes.fromhex(h))[0]:bytes.fromhex(h)for h in doc['frontier']}
    qs=[tips[k]for k in sorted(cohort)]
    seen={bytes.fromhex(h)for h in read(OUT/'attempts.idx.gz')}
    for p in groupfile():
        if 'wavez' in p.name or 'patch' in p.name:
            for h,t,*_ in read(p):seen.add(canon(bytes.fromhex(h))[0])
    targets={};opts=[]
    for q in qs:
        for b in gate(q,14)[:14]:
            a=q+bytes([b]);m=reply_mask(a)
            if m is None:continue
            opts.append(a)
            for w in bits(m):
                v=a+bytes([w]);k=canon(v)[0]
                if k not in seen:targets.setdefault(k,v)
    print('target',len(qs),len(opts),len(targets),flush=True)
    with mp.get_context('fork').Pool(n)as pool:
        rows=list(pool.imap_unordered(do,targets.values(),chunksize=4))
        dump(OUT/'wavefocus.json.gz',rows);dump(OUT/'optsfocus.json.gz',[a.hex()for a in opts])
        print('success',sum(bool(r[1])for r in rows),flush=True)
        g=load()
        by=defaultdict(dict)
        for a in opts:
            v=g.gaps.get(a)
            if not v or len(v)>8 or g.proof(a[:-1]):continue
            for w in v:
                child=a+bytes([w]);by[a][canon(child)[0]]=child
        cand={k:v for jobs in by.values()for k,v in jobs.items()}
        rows=list(execute(pool,n,{a:set(v)for a,v in by.items()},cand,boost))
        dump(OUT/'patchfocus.json.gz',rows)
        for h,t,*_ in rows:g.add(bytes.fromhex(h),t,'patchfocus')
        print('focus',len(rows),sum(bool(r[1])for r in rows),flush=True)
        refresh(g);g.report('s20')
    build(g,'extra-focus',before)
if __name__=='__main__':focus(int(sys.argv[1]))
