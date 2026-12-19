"""Search for shorter wins only where the original strategy missed the deadline.
A skipped, unsupported or failed trial never eliminates any White move.
SPDX-License-Identifier: GPL-3.0-only
"""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse,json,time
from attack_check import init,test
from attack_graph import key
from defense import need,parsed,encode,atomic
from harvest import legal
from queue33 import rows
from check import cell

def choose(roots,t,starts=(),skip=()):
    seen=set(skip);pending=[];stats=Counter()
    for folder in roots:
        for item in rows(folder/'cost.jsonl'):
            q=parsed(item['head'])
            if starts and not any(q[:len(r)]==r for r in starts):continue
            for m,end,why,*_ in item['entries']:
                if end<=t and why=='replayed':continue
                w,=parsed(m);h=q+(w,);addr=key(h)
                if addr in seen or len(h)>=t or not legal(h):continue
                seen.add(addr);pending.append((q,w));stats[len(h),end]+=1
    return pending,stats

def run(a):
    before=time.monotonic()
    start=[parsed(h) for h in a.anchor]
    skip={key(parsed(r['head']+' '+u['white']))for f in a.skip for r in rows(f/'trials.jsonl')
          for u in r['branches']if u.get('key')and len(r['head'].split())+1+u['length']<=a.end}
    pending,stats=choose(a.inputs,a.end,start,skip)
    need(pending and a.budget>0,'no outstanding trials')
    print('selected',len(pending),dict(stats),flush=True)
    a.out.mkdir(exist_ok=False,parents=True)
    alljobs=[(q,w,a.end,a.budget,a.out)for q,w in pending]
    data=defaultdict(list);passed=Counter();results=Counter()
    with ProcessPoolExecutor(max_workers=a.jobs,initializer=init,initargs=(a.engine,))as workers:
        for at in range(0,len(alljobs),256):
            batch=alljobs[at:at+256]
            for job,result in zip(batch,workers.map(test,batch)):
                q,w=job[:2];x,b,d,tag=result
                need(w==x,'wrong White reply')
                results['WIN' if tag else b]+=1
                if tag:passed[len(q)+1+d]+=1
                data[q].append(dict(white=cell(w),black=b,length=d,key=tag))
            print('tried',sum(results.values()),'wins',results['WIN'],round(time.monotonic()-before,2),flush=True)
    evidence=[]
    for q,entries in data.items():
        won=sum(bool(r['key']) for r in entries)
        row=dict(head=encode(q),through=a.end,branches=entries,tested=len(entries),refuted=won,
                 full=won==225-len(q),open=[r['white']for r in entries if not r['key']])
        evidence.append(json.dumps(row,separators=(',',':'))+'\n')
    atomic(a.out/'trials.jsonl',''.join(evidence).encode())
    report=dict(through=a.end,results=results,winning_plies=passed,work=a.budget,elapsed=round(time.monotonic()-before,3))
    atomic(a.out/'summary.json',json.dumps(report).encode())
    print('done',report,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path);p.add_argument('inputs',nargs='+',type=Path)
    p.add_argument('--anchor',action='append',default=[])
    p.add_argument('--skip',nargs='*',type=Path,default=[])
    p.add_argument('--engine',type=Path,default=Path('build/upper/v75'))
    p.add_argument('--jobs',type=int,default=8);p.add_argument('--end',type=int,choices=[31,33],default=31)
    p.add_argument('--budget',type=int,default=230000)
    run(p.parse_args())
