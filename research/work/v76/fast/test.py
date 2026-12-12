from __init__ import *
import csv,time,multiprocessing as mp
def point(x):return 15*(15-int(x[1:]))+ord(x[0])-65
def work(t):
    j,w,p=t
    ti=time.monotonic()
    r=search(p,limit,budget,-1,st)
    return (j,w,r['status'],r.get('d',0),r['stats']['ticks'],r['stats']['us'],round(time.monotonic()-ti,3),len(r.get('token',{}).get('nodes',[])))
if __name__=='__main__':
    limit,budget,st,per,threads=map(int,sys.argv[1:])
    r=[x for x in csv.reader((HERE.parents[2]/'outputs/Remaining-v75.csv').open(encoding='utf-8-sig')) if x[1]=='E11']
    tasks=[]
    for x in r:
        ws=(' '.join(x[k] for k in (11,10,9))).split()
        for key in ws[:per]:
            tasks.append((int(x[0]),key,bytes.fromhex(x[-1])+bytes([point(key)])))
    with mp.get_context('fork').Pool(threads) as pool:
        for z in pool.imap_unordered(work,tasks):print(*z,flush=True)
