from priority import *
def solve_one(q):
    cost=0
    for b in pos('F6 F9'):
        if b in q:continue
        t,z=raw(q,19,2400000,42,b)
        cost+=z['ticks']
        if t and guard(q,t):
            verify(q,token(q,t),19);return [q.hex(),t,cost]
    return [q.hex(),None,cost]
if __name__=='__main__':
    d=report('s4');p=pos('H8 G9 G7 I9 F7');jobs=[p+bytes([w])for w in d['left'][p.hex()]]
    with mp.get_context('fork').Pool(min(64,len(jobs)))as pool:out=list(pool.imap_unordered(solve_one,jobs))
    print('G9',len(jobs),sum(bool(z[1])for z in out))
    dump(OUT/'patch-f6.json.gz',out)
