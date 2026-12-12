"""Parallel scan and independent pointwise replay of all post-Black parent boards."""
from mass import *
import multiprocessing as mp,sys,time,os,argparse
F=None
def generate(j):
    h=F.order[j];p=F.parents[h];pool=F.pool(h)
    return j,cover(p,pool)
def check(row):
    j,x=row;h=F.order[j]
    return verify(F.parents[h],F.pool(h),x).bit_count()
def scan(n,checkonly=False):
    global F
    F=Origin();start=time.monotonic()
    file=OUT/'vcf.json.gz'
    if checkonly:
        data=read(file);need(data['source']==SOURCE,'wrong source');groups=data['groups']
    total=len(F.order)
    with mp.get_context('fork').Pool(n) as pool:
        if not checkonly:
            groups=[None]*total
            for j,x in pool.imap_unordered(generate,range(total),chunksize=30):
                groups[j]=x
            print('grouping',n,total,round(time.monotonic()-start,3),flush=True)
            data=dict(source=SOURCE,groups=groups)
        need(len(groups)==total,'wrong length')
        mid=time.monotonic()
        nr=sum(pool.imap_unordered(check,enumerate(groups),chunksize=20))
        summary=dict(parents=total,workers=n,covered=nr,replay_s=round(time.monotonic()-mid,3),
           set_transfer=sum(m.bit_count()for row in groups for i,d,m in row[0]),
           sets=sum(len(row[0])for row in groups),interval_s=round(time.monotonic()-start,3))
    if not checkonly:write(file,data)
    print(summary,flush=True);write(OUT/('rechecked.json' if checkonly else 'scan.json'),summary)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('-j',type=int,default=4)
    parser.add_argument('--verify',action='store_true')
    a=parser.parse_args()
    scan(a.j,a.verify)
