from smart import *
def target(n):
    doc=report('s20');before={q for q in dependencies(doc) if group(q)=='H11'}
    with mp.get_context('fork').Pool(n)as pool:
        g=load();allqs=set()
        for i in range(5):
            tag='h11r'+str(i)
            dep=dependencies(doc)
            tips={canon(bytes.fromhex(h))[0]:bytes.fromhex(h)for h in doc['frontier']if group(bytes.fromhex(h))=='H11'}
            qs=[q for k,q in tips.items()if k not in allqs and len(q)<24]
            if not qs or len(qs)>32:break
            acts=[];jobs={}
            for q in qs:
                allqs.add(canon(q)[0])
                for b in gate(q,18)[:18]:
                    a=q+bytes([b]);m=reply_mask(a)
                    if m is None or a in g.gaps:continue
                    acts.append(a);g.opt(a,'opts'+tag)
                    for w in bits(m):
                        v=a+bytes([w]);k=canon(v)[0]
                        if k not in g.trials and not g.proof(v):jobs.setdefault(k,v)
            print('round',i,len(qs),len(acts),len(jobs),flush=True)
            rows=list(pool.imap_unordered(do,jobs.values(),chunksize=4))
            for h,t,c in rows:g.add(bytes.fromhex(h),t,'wave'+tag)
            dump(OUT/('wave'+tag+'.json.gz'),rows);dump(OUT/('opts'+tag+'.json.gz'),[a.hex()for a in acts])
            refresh(g);cand={};by={}
            for a in acts:
                if g.proof(a[:-1]) or len(g.gaps[a])>6:continue
                by[a]=set()
                for w in g.gaps[a]:
                    v=a+bytes([w]);k=canon(v)[0];cand[k]=v;by[a].add(k)
            rows=list(execute(pool,n,by,cand,boost))
            for h,t,*_ in rows:g.add(bytes.fromhex(h),t,'patch'+tag)
            dump(OUT/('patch'+tag+'.json.gz'),rows)
            refresh(g);g.report('current11')
            doc=report('current11')
            if not g.left.get(ROOTS['H11']):break
    g.report('s21');build(g,'extra-h11',before)
if __name__=='__main__':target(int(sys.argv[1]))
