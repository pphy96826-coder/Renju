"""Paired fresh tactical test on the frozen 3103 replies. No reused nodes."""
from base76 import *
from speed import fast
def task(item):
    j,w,order=item
    p=E[j][0]+bytes([w]);results=[None,None]
    for op in (order,1-order):
        r=fast.search(p,17,180000,strategy=9) if op else search(p,17,180000)
        need('ticks' in r['stats'],'budget failure')
        results[op]=[r.get('d',0),r['stats']['ticks'],r['stats']['us']]
    return [j,w,*results]
def bench(n):
    start=time.monotonic()
    jobs=[(j,w,i%2)for i,(j,w) in enumerate(holes())]
    with mp.get_context('fork').Pool(n)as pool:
        data=list(pool.imap_unordered(task,jobs))
    summary={}
    for i,name in ((2,'prior'),(3,'fast')):
        summary[name]=dict(wins=sum(bool(z[i][0])for z in data),ticks=sum(z[i][1]for z in data),engine_us=sum(z[i][2]for z in data))
    summary['both']=sum(bool(a[0] and b[0])for j,w,a,b in data)
    summary['wall']=round(time.monotonic()-start,3)
    print(summary)
    write(OUT/'bench.json.gz',dict(rows=sorted(data),summary=summary))
if __name__=='__main__':bench(int(sys.argv[1]))
