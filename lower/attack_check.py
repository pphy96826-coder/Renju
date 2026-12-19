"""Try verified v75 attacks against each candidate White reply to an odd prefix.
UNKNOWN and unsupported prefixes never count as refutations. Applies only to this exact history.
SPDX-License-Identifier: GPL-3.0-only
"""
import sys,json,time,gzip,argparse,collections,hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from defense import need,parsed,atomic,encode,point,digest
from check import cell
from harvest import legal
def init(path):
    sys.path.insert(0,str(path.resolve()))
    from kill import api
    api._library()
def test(item):
    from kill import api
    q,w,t,budget,dest=item
    pos=bytes(q)+bytes([w])
    tag=digest(bytes([t])+pos)
    path=dest/'proofs'/(tag+'.json.gz')
    bound=min(19,t-len(pos))
    if path.is_file():
        token=json.loads(gzip.decompress(path.read_bytes()))
        result=api.verify(pos,token,bound)
        return w,cell(result['b']),result['d'],tag
    try:result=api.search(pos,bound,budget)
    except ValueError as e:
        if 'out-of-area' in str(e):return w,'UNSUPPORTED',0,None
        raise
    if result['status']!='WIN':return w,'UNKNOWN',0,None
    need(result['d']<=bound,'over budget')
    atomic(path,gzip.compress(json.dumps(result['token'],separators=(',',':')).encode(),mtime=0))
    return w,cell(result['b']),result['d'],tag
def run(a):
    data=[parsed(l)for l in a.inputs.read_text().splitlines()if l]
    need(all(len(q)%2 and legal(q) and 1<=a.end-len(q)-1 for q in data),'bad history or horizon')
    a.out.mkdir(exist_ok=True,parents=True)
    start=time.time();summary=[]
    with ProcessPoolExecutor(max_workers=a.jobs,initializer=init,initargs=(a.engine,))as p:
        for q in data:
            white=[w for w in range(225) if w not in q]
            if a.try_only:white=[w for w in parsed(a.try_only) if w not in q]
            answers=list(p.map(test,[(q,w,a.end,a.budget,a.out)for w in white]))
            unknown=[cell(w)for w,b,d,k in answers if not k]
            result=dict(head=encode(q),through=a.end,tested=len(white),refuted=len(white)-len(unknown),
                        open=unknown,full=len(white)==225-len(q) and not unknown and len(set(white))==len(white),
                        branches=[dict(white=cell(w),black=b,length=d,key=k)for w,b,d,k in answers])
            summary.append(result)
            print(encode(q),result['refuted'],len(white),unknown[:12],round(time.time()-start,2),flush=True)
            atomic(a.out/'trials.jsonl',''.join(json.dumps(r,separators=(',',':'))+'\n'for r in summary).encode())
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('inputs',type=Path);p.add_argument('end',type=int,choices=(29,31,33))
    p.add_argument('out',type=Path);p.add_argument('--jobs',type=int,default=10)
    p.add_argument('--budget',type=int,default=30000);p.add_argument('--try-only',default='')
    p.add_argument('--engine',type=Path,default=Path('build/upper/v75'))
    run(p.parse_args())
