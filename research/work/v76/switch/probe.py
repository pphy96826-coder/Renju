from options import *
def probe(task):
    j,p,b,limit,budget=task
    a=p[:-1]+bytes([b])
    w=next(z for z in (224,210,0,14,212,13) if z not in a)
    match=search(a+bytes([w]),limit,budget)
    return j,b,w,match
def probes(n,limit,budget,output):
    tasks=[]
    f=frontier()
    for j,(p,m) in f.items():
        if len(p)>11 or len(p)<5:continue
        opts=list(options(p[:-1]))
        alts=list(dict.fromkeys([p[-1],*opts[:10]]))
        for b in alts:tasks.append((j,p,b,limit,budget))
    result=[]
    with mp.get_context('fork').Pool(n)as pool:
        for j,b,w,match in pool.imap(probe,tasks):
            result.append([j,b,w,match])
            print(j,cells(b),match.get("d",0),match["stats"]["ticks"],flush=True)
    write(ROOT/output,result)
if __name__=='__main__':probes(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
