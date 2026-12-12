from base76 import *
import fast
def act(x):
    j,w,l,b,s=x
    p=E[j][0]+bytes([w])
    r=fast.search(p,l,b,strategy=s)
    return j,w,r.get('token'),r['stats']
def stage(n,jobs,name):
    start=time.monotonic();stats=Counter();out=[]
    with mp.get_context('fork').Pool(n)as pool:
        for j,w,t,s in pool.imap_unordered(act,jobs):
            stats.update(wins=int(bool(t)),ticks=s['ticks'],cut=int(s.get('cutoff',0)))
            out.append((j,w,t,s))
            if len(out)%400==0:print('partial',len(out),dict(stats),time.monotonic()-start,flush=True)
    print(name,len(out),dict(stats),time.monotonic()-start,flush=True)
    write(OUT/(name+'.json.gz'),out)
def known(names):
    return {(j,w)for name in names for j,w,t,s in read(OUT/(name+'.json.gz'))if t}
if __name__=='__main__':
    n=int(sys.argv[1])
    stage(n,[(j,w,17,180000,9) for j,w in holes()],'speed')
    done=known(['trial','wave','speed'])
    stage(n,[(j,w,19,1200000,13) for j,w in holes() if (j,w)not in done],'last')
