from pathlib import Path
import sys,json,hashlib,os,time,multiprocessing as mp
from collections import defaultdict,Counter
HERE=Path(__file__).resolve().parent
V=HERE.parent/'v75'
sys.path.insert(0,str(V))
from reach import read,write,seq,cells,bits,mask,ALL,colored,need,area,SOURCE,ART
from kill.api import search,verify
from sweep import bind
OUT=HERE/'results'
def cell(s):return (15-int(s[1:]))*15+ord(s[0])-65
def pos(s):return bytes(cell(n)for n in s.split())
def local():
    d=read(V/'results/frontier.json.gz')
    need(d['source']==SOURCE,'bad base')
    return {int(j):(bytes.fromhex(p),int(m,16)) for j,(p,m,t)in d['nodes'].items() if int(m,16)and bytes.fromhex(p)[1]==cell('E11')}
E=local()
need(len(E)==54 and sum(m.bit_count()for p,m in E.values())==3103,'baseline')
def holes():return [(j,w)for j,(p,m)in E.items()for w in bits(m)]
def task(x):
    j,w,limit,budget,lock=x
    q=E[j][0]+bytes([w])
    r=search(q,limit,budget,lock)
    need(not r['stats'].get('resource_error'),'solver failure')
    return [j,w,r.get('token'),r['stats']]
def trial(n):
    jobs=[]
    for j,(p,m)in E.items():
        ws=list(bits(m))
        if len(ws)>20:
            ws=[ws[0],ws[len(ws)//2],ws[-1],ws[len(ws)//3]]
        jobs.extend((j,w,15,3000000,-1)for w in ws)
    start=time.monotonic()
    with mp.get_context('fork').Pool(n)as pool:
        results=[]
        for r in pool.imap_unordered(task,jobs):
            results.append(r)
            if r[2]:print(r[:2],r[2]['d'],cells(r[2]['b']),r[3]['ticks'],flush=True)
    print('sample',len(results),sum(bool(r[2])for r in results),time.monotonic()-start)
    write(OUT/'trial.json.gz',results)
if __name__=='__main__':trial(int(sys.argv[1]))
