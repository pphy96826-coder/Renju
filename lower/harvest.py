"""Replay accepted certificates before drawing immutable samples.
Keep actual, legal, non-terminal prefix states. Synthetic Black moves and
branches inside an orientation adapter are not used as training examples.
No search. Positions grouped by source third and sample class.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse, hashlib, json, subprocess, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from check import cell, need, unpack
from reference import judge,OK,FIVE_AT

def legal(q):
    b=w=0
    if not q or q[0]!=112:return False
    for i,x in enumerate(q):
        if x<0 or x>=225 or (b|w)&(1<<x):return False
        if i%2:
            w|=1<<x
            if any(w&s==s for s,_ in FIVE_AT[x]):return False
        else:
            if judge(b,w,x)[0]!=OK:return False
            b|=1<<x
    return True
def read(job):
    folder,row,k,size,exe=job
    f=folder/row['file'];d=unpack(f)
    need(hashlib.sha256(d).hexdigest()==row['sha256'],'not the archived certificate')
    t=time.monotonic()
    run=subprocess.run([str(exe),'--export',str(k),str(size)],input=d,capture_output=True)
    need(run.returncode==0,run.stderr.decode())
    head,*data=run.stdout.decode().splitlines()
    p=head.split();need(p[0]=='PASS' and p[6:]==d.split(b'\n',1)[0].decode().split(),'header mismatch')
    need(list(map(int,p[1:6]))==[row[x]for x in ('nodes','explicit','grouped','white','foul')],'replay count mismatch')
    got=[];count=0;bad=0
    for r in data:
        kind,*r=r.split()
        count,cost,start,stop,*q=map(int,r)
        need(int(p[7])-2*k+1==len(q) and 0<=start<=stop<=row['raw'],'bad slice')
        if not legal(q):
            bad+=1;continue
        got.append(dict(file=row['file'],group=kind,work=cost,start=start,stop=stop,
                        through=row['end'],head=' '.join(map(cell,q))))
    return (row['file'],count,bad,got,row['nodes'],round(time.monotonic()-t,3))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--folder',type=Path,default=Path('cert/H9-25'))
    ap.add_argument('--report',type=Path,default=Path('logs/H9-25.json'))
    ap.add_argument('--output',type=Path,default=Path('logs/tail-index.jsonl'))
    ap.add_argument('--count',type=int,default=16)
    ap.add_argument('--remaining',type=int,default=5)
    ap.add_argument('--jobs',type=int,default=3)
    ap.add_argument('--exe',default='build/replay')
    args=ap.parse_args()
    t=time.monotonic()
    rows=json.loads(args.report.read_text())['parts']
    total=seen=bad=nodes=0
    with ProcessPoolExecutor(max_workers=args.jobs)as pool, args.output.open('w')as out:
        for i,(f,n,b,points,r,cpu)in enumerate(pool.map(read,[(args.folder,s,args.remaining,args.count,args.exe)for s in rows]),1):
            for p in points:out.write(json.dumps(p,sort_keys=True)+'\n')
            seen+=n;total+=len(points);bad+=b;nodes+=r
            if i%15==0:print('checked',i,'nodes',nodes,'candidates',seen,'saved',total,flush=True)
    print(json.dumps(dict(parts=len(rows),candidates=seen,points=total,discarded=bad,nodes=nodes,
        elapsed=round(time.monotonic()-t,3),remaining=args.remaining,per_group=args.count)))
if __name__=='__main__':main()
