from options import *
sys.path.insert(0,str(ROOT.parent))
from speed import known,holes,E
import fast
def tasks():
    done=known(['trial','wave','speed','last'])
    for j,w in holes():
        if (j,w) in done or len(E[j][0])<7:continue
        q=E[j][0]+bytes([w])
        opts=options(q)
        yield j,w,q,list(opts)
def worker(z):
    j,w,q,b,limit,budget,s=z
    r=fast.search(q,limit,budget,locked=b,strategy=s)
    return j,w,b,r.get('token'),r['stats']
def run(n,k,budget,s,out):
    jobs=[]
    for j,w,q,opts in tasks():
        print(j,cells(w),len(opts),seq(opts[:k]),flush=True)
        for b in opts[:k]:jobs.append((j,w,q,b,19,budget,s))
    with mp.get_context('fork').Pool(n)as pool:
        answers=[]
        for result in pool.imap_unordered(worker,jobs):
            answers.append(result)
            j,w,b,t,st=result
            if t:print('WIN',j,cells(w),cells(b),t['d'],st['ticks'],flush=True)
    write(ROOT/out,answers)
if __name__=='__main__':run(*map(int,sys.argv[1:5]),sys.argv[5])
