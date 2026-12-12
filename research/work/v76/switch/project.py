"""Project every promising root action across the actual White replies."""
from cover import *
def test(job):
    j,w,b,budget,attempts=job
    q=E[j][0]+bytes([w,b])
    left=ALL&~mask(q)
    tokens=[];stats=Counter();failed=set()
    for stage in range(attempts):
        if not left:break
        if not stage:z=224
        else:
            moves=[v for v in bits(left) if v not in failed]
            if not moves:break
            z=min(moves,key=lambda v:abs(v%15-7)+abs(v//15-7))
        a=q+bytes([z]);need(z not in q,'occupied')
        r=fast.search(a,19,budget,strategy=11)
        stats.update(ticks=r['stats']['ticks'],calls=1)
        if not r.get('token'):
            failed.add(z)
            if not stage:break
            continue
        t=r['token'];ms=[]
        for v in bits(left):
            p=q+bytes([v])
            try:verify(p,bind(p,t),19)
            except ValueError:continue
            ms.append(v);left^=1<<v
        tokens.append([t,ms])
        if not stage:stats['first']=left.bit_count()
    stats.update(remaining=left.bit_count())
    return [j,w,b,tokens,format(left,'x'),dict(stats)]

def run(n,k,budget,attempts,out):
    jobs=[]
    for j,w,q,opts in tasks():
        if j in (39066,39080,39097,39065,37934,38238,39084,39095,39144,37922,37923):
            jobs.extend((j,w,b,budget,attempts) for b in opts[:k])
    jobs.sort(key=lambda t:(t[0]in (39084,39095,39144,37922,37923),t[0]<39000))
    result=[]
    with mp.get_context('fork').Pool(n)as pool:
        for item in pool.imap_unordered(test,jobs):
            result.append(item)
            j,w,b,t,h,s=item
            print(j,cells(w),cells(b),s.get('first','-'),s['remaining'],s.get('ticks'),seq(list(bits(int(h,16)))[:5]),flush=True)
    write(ROOT/out,result)
if __name__=='__main__':run(*map(int,sys.argv[1:5]),sys.argv[5])
