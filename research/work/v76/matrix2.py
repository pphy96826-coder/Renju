from triangle import *
def candidates():
    d=read(OUT/'matrix.json.gz')
    g={a for i,b,k,t,s in d if not t for a in (i,k)}|{H}
    return sorted({min(a,reflect(a)) for a in g if reflect(a)in g})
def run(n):
    free=list(bits(ALL&~mask(base)))
    jobs=set()
    for a in candidates():
        for b in pos('G7 I9 J8 H6 J7 I6 G8 H9 G9 J6'):
            if b==a:continue
            for c in free:
                if c==a or c==b:continue
                j=(min(a,c),b,max(a,c))
                jobs.add(j)
    start=time.monotonic();out=[];live=Counter()
    with mp.get_context('fork').Pool(n)as pool:
        for r in pool.imap_unordered(pick,sorted(jobs),chunksize=4):
            out.append(r)
            live.update(ticks=r[-1],yes=int(bool(r[3])))
            if len(out)%5000==0:print('alternative',len(out),dict(live),time.monotonic()-start,flush=True)
    print('alternative',len(out),dict(live),time.monotonic()-start)
    write(OUT/'matrix2.json.gz',out)
if __name__=='__main__':run(int(sys.argv[1]))
