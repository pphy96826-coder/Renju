from probe import *
from itertools import combinations
base=pos('H8 E11 I7')
H=cell('H7')
def reflect(i):return i%15*15+i//15
def action(a,b,c):return base+bytes([a,b,c])
def pick(item):
    a,b,c=item
    p=action(a,b,c)
    t,used=raw(p,17,58000,9)
    if not t:
        t,v=raw(p,19,260000,12)
        used+=v
    return [a,b,c,t,used]
def measure(n):
    free=list(bits(ALL&~mask(base+bytes([H]))))
    jobs=[(a,H,b) for a,b in combinations(free,2)]
    start=time.monotonic();out=[];live=Counter()
    with mp.get_context('fork').Pool(n)as pool:
        for r in pool.imap_unordered(pick,jobs,chunksize=4):
            out.append(r)
            live.update(ticks=r[-1],yes=int(bool(r[3])))
            if len(out)%3000==0:print('matrix',len(out),dict(live),time.monotonic()-start,flush=True)
    print('matrix',len(out),dict(live),time.monotonic()-start)
    write(OUT/'matrix.json.gz',out)
if __name__=='__main__':measure(int(sys.argv[1]))
