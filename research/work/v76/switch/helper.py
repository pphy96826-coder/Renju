import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/'v75'))
from reach import *
from sweep import PINS,bind
from kill.api import search,verify
import multiprocessing as mp,time
from collections import Counter
def frontier():
    out={}
    for j,(h,m,d) in read(OUT/'frontier.json.gz')['nodes'].items():
        p=bytes.fromhex(h)
        if m!='0' and p[1]==64:out[int(j)]=(p,int(m,16))
    need(len(out)==54 and sum(t[1].bit_count() for t in out.values())==3103,'bad E11')
    return out
def pre(task):
    j,p,n=task
    a=p[:-1]
    return j,search(a,19,n,PINS.get(colored(a),-1))
def early(n,budget,path):
    f=frontier()
    result=[]
    with mp.get_context('fork').Pool(n) as pool:
        for j,r in pool.imap_unordered(pre,[(j,p,budget)for j,(p,m)in f.items()]):
            result.append([j,r]);p,m=f[j]
            print(j,seq(p),r['status'],cells(r['b'])if 'b'in r else '-',r.get('d'),r['stats']['ticks'],flush=True)
    write(ROOT/path,result)
if __name__=='__main__':early(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
