from cover import *
from base76 import pos
def solve(t):
    j,path,budget=t
    a=pos(path)
    p=E[j][0]+a
    for limit,s in ((19,13),(15,15),(19,17)):
        z=fast.search(p,limit,budget,strategy=s)
        if z.get("token"):
            return j,path,z
        if not z['stats']['cutoff']:break
    return j,path,z
def run(n,budget,out):
    tasks=[(39066,x,budget)for x in ('D9 H9 H10','D9 H6 H5','G6 H6 H5','I4 H6 H5','I4 G7 F7','I4 H9 H10')]
    data=[]
    with mp.get_context('fork').Pool(n)as pool:
        for j,path,z in pool.imap_unordered(solve,tasks):
            print(j,path,z.get('d'),cells(z['b'])if z.get('token')else '-',z['stats']['ticks'],flush=True)
            data.append([j,path,z])
    write(ROOT/out,data)
if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
