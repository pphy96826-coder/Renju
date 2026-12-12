from smart import *
def target(n):
    doc=report('s21');before=set(dependencies(doc))
    with mp.get_context('fork').Pool(n)as pool:
        g=load();allqs=set()
        for i in range(3):
            tag='g11r'+str(i)
            dep=dependencies(doc)
            wanted=set().union(*(v for q,v in dep.items() if group(q)=='G11' or len(v)==1))
            tips={canon(bytes.fromhex(h))[0]:bytes.fromhex(h)for h in doc['frontier']if canon(bytes.fromhex(h))[0]in wanted}
            qs=[q for k,q in tips.items()if k not in allqs and len(q)<24]
            if not qs or len(qs)>48:break
            acts=[];jobs={}
            for q in qs:
                allqs.add(canon(q)[0])
                for b in gate(q,10)[:10]:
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
            refresh(g);g.report('gp')
            doc=report('gp')
            if not g.left.get(ROOTS['G11']) and not any(len(v)==1 for v in dependencies(doc).values()):break
    g.report('s22');build(g,'extra-g11',before)
if __name__=='__main__':target(int(sys.argv[1]))
