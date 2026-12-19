"""Follow still-open Black book routes by one real Black turn.
This queues candidates only. No statistical label can certify a branch.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
import sys,argparse,json,time
from concurrent.futures import ProcessPoolExecutor,as_completed
from collections import Counter
from book_attack import Book,one
from defense import need,parsed,encode,atomic
from queue33 import rows
from harvest import legal
from attack_graph import key

def targets(book,inputs,more,until):
    wins=set()
    for path in [*inputs,*more]:
        for r in rows(path/'trials.jsonl'):
            q=parsed(r['head'])
            for b in r['branches']:
                if b.get('key')and len(q)+1+b['length']<=until:wins.add(key(q+parsed(b['white'])))
    done={key(parsed(r['head']))for path in more for r in rows(path/'trials.jsonl')}
    tasks={};counts=Counter()
    for path in inputs:
        for r in rows(path/'cost.jsonl'):
            q=parsed(r['head'])
            for w,n,why,i,cost in r['entries']:
                h=q+parsed(w)
                if key(h) in wins or not i or not legal(h):continue
                need(book.path(h)==i,'wrong book route')
                b,d,_,_=book.node(i);new=h+(b,);sig=key(new)
                if not legal(new) or len(new)>=until or sig in done or sig in tasks:continue
                tasks[sig]=(n>until,n,len(new),new);counts[why]+=1
    return [a[-1]for a in sorted(tasks.values())],dict(counts)

def init(engine,index):
    global api,book
    sys.path.insert(0,str(engine.resolve()))
    from kill import api
    api._library()
    book=Book(index)
def compute(q,t,maxwork,dest):
    return one(book,q,t,api,maxwork,dest)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path);p.add_argument('inputs',type=Path,nargs='+')
    p.add_argument('--also',type=Path,nargs='*',default=[])
    p.add_argument('--end',type=int,choices=(29,31,33),default=31)
    p.add_argument('--select',type=int,choices=(29,31,33),help='select misses at this shorter horizon')
    p.add_argument('--engine',type=Path,default=Path('build/upper/v75'))
    p.add_argument('--index',type=Path,default=Path('build/upper-index.bin'))
    p.add_argument('--maxwork',type=int,default=620000)
    p.add_argument('--take',type=int);p.add_argument('--jobs',type=int,default=10)
    a=p.parse_args()
    start=time.monotonic();book=Book(a.index)
    need(not a.select or a.select<=a.end,'selection beyond horizon')
    todo,stats=targets(book,a.inputs,a.also,a.select or a.end)
    print('proposals',len(todo),stats,flush=True)
    todo=todo[:a.take]
    a.out.mkdir(exist_ok=False,parents=True)
    atomic(a.out/'queued.txt',''.join(encode(h)+'\n'for h in todo).encode())
    n=0;cnt=Counter()
    with ProcessPoolExecutor(max_workers=a.jobs,initializer=init,initargs=(a.engine,a.index))as pool, \
         (a.out/'trials.jsonl').open('x')as log,(a.out/'cost.jsonl').open('x')as costs:
        # Bound submissions and result payloads on older Python process pools.
        for start_at in range(0,len(todo),128):
            batch=todo[start_at:start_at+128]
            work=[pool.submit(compute,q,a.end,a.maxwork,a.out)for q in batch]
            for future in as_completed(work):
                r,s=future.result();n+=1;cnt.update(s['totals']);cnt['full']+=int(r['full'])
                for f,v in ((log,r),(costs,s)):print(json.dumps(v,separators=(',',':')),file=f,flush=True)
                print(n,len(todo),r['head'],r['refuted'],r['tested'],round(time.monotonic()-start,2),flush=True)
    atomic(a.out/'summary.json',json.dumps(dict(count=n,totals=cnt,seconds=time.monotonic()-start)).encode())
    print('done',n,cnt,flush=True)
