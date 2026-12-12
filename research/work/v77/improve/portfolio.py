from improve.diag import *
from improve.run import inputs
BASES=[bytes(map(pt,s.split()))[:-1] for s in S]
HINTS={BASES[0]:('G11','F10'),BASES[1]:('I10','K9'),BASES[2]:('I8','J8')}
def priority(q): return [pt(k) for k in HINTS.get(q[:-1],())]
def portfolio(job):
    q,cap=job;first=priority(q)
    used=0
    for b in first:
        t,s=raw(q,19,cap,8,b)
        used+=s['ticks']
        if t:return q.hex(),t,used,s
    return q.hex(),None,used,{}
def bench_raw(q):
    h,t,used,s=portfolio((q,760000))
    return BASES.index(q[:-1]),cell(q[-1]),cell(t[-1][0])if t else '?',used,s.get('reused',0),h,t
if __name__=='__main__':
    data=inputs('G9')+inputs('H9');rows=[];n=int(sys.argv[1])
    sets=[sorted(q for q in data if q[:-1]==p)for p in BASES]
    sample=[z[i*len(z)//n] for i in range(n)for z in sets]
    with mp.get_context('fork').Pool(4)as pool:
        for r in pool.imap_unordered(bench_raw,sample):rows.append(r);print(*r[:5],flush=True)
    dump(BASE/'portfolio.json.gz',rows)
