"""15 vs 19 plies with equal per-call budget, same replies, order and batch size."""
from sweep import *
from functools import partial
import sweep

def run_pair(n):
    f=Origin();sweep.F=f
    trials=read(OUT/'deep.json.gz')
    need(trials['limit']==19 and trials['budget']==180000 and trials['source']==SOURCE,'control settings')
    jobs=[(j,f.parents[f.order[j]],ws,15,trials['budget']) for j,ws,*_ in trials['results']]
    jobs.sort(key=lambda t:-len(t[2]))
    start=time.monotonic();total=Counter();pids=set();out=[]
    with mp.get_context('fork').Pool(n)as pool:
        for r in pool.imap_unordered(try_chunk,jobs,chunksize=1):
            total.update(r[4]);pids.add(r[-1]);out.append(r)
            total.update(answered=len(r[3]),requested=len(r[1]))
            if len(out)%500==0:
                print('PAIR',len(out),round(time.monotonic()-start,2),dict(total),flush=True)
                need(shutil.disk_usage(HERE).free>1024**3,'disk')
        elapsed=round(time.monotonic()-start,3)
        print('REPLAY',elapsed,dict(total),flush=True)
        doc=dict(source=SOURCE,limit=15,budget=trials['budget'],results=sorted(out,key=lambda x:(x[0],x[1])),workers=len(pids),seconds=elapsed,counts=total)
        write(OUT/'paired.json.gz',doc)
        for j,wins in pool.imap_unordered(partial(sweep.check_task,limit=15),out,chunksize=1):pass
    print('VERIFIED',contrast(doc,trials))
def contrast(a,b):
    def claims(d):
        return {(j,w)for j,ws,c,answers,stats,pid in d['results']for w,i in answers}
    x,y=claims(a),claims(b)
    return dict(only15=len(x-y),only19=len(y-x),both=len(x&y),union=len(x|y))
if __name__=='__main__':run_pair(int(sys.argv[1]))
