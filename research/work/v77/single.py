from smart import *
def tryone(job):
    q,b,s,cap=job
    t,z=raw(q,19,cap,s,b)
    if t and guard(q,t):
        verify(q,token(q,t),19,must(q))
        return q.hex(),t,z['ticks'],b
    return q.hex(),None,z['ticks'],b
def run_single(n):
    doc=report('s18');d=dependencies(doc);before=set(d)
    tips={canon(bytes.fromhex(h))[0]:bytes.fromhex(h)for h in doc['frontier']}
    cohort={next(iter(v)) for q,v in d.items() if len(v)==1}
    jobs=[(tips[k],b,42,3600000) for k in cohort for b in gate(tips[k],12)[:12]]
    winners={};cost=0
    with mp.get_context('fork').Pool(n)as pool:
        for h,t,c,b in pool.imap_unordered(tryone,jobs):
            cost+=c
            if t and (h not in winners or t[-1][1]<winners[h][1][-1][1]):winners[h]=[h,t,c]
    print('Singles',len(cohort),len(jobs),len(winners),cost,[(seq(bytes.fromhex(h)),cell(t[-1][0])) for h,t,c in winners.values()],flush=True)
    if not winners:return
    dump(OUT/'patchsingle.json.gz',list(winners.values()))
    g=load();g.report('s19')
    build(g,'extra-single',before)
if __name__=='__main__':run_single(int(sys.argv[1]))
