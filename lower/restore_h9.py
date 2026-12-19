"""Extract only the H9/33 certificates needed for the open Black thirds.
Recheck all retained fragments. Neither scores nor stale snapshot counts are proof.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse,json,gzip,subprocess
from pathlib import Path
from collections import defaultdict,Counter
from defense import Replay,need,parsed,encode,atomic,header,digest,cell,accept
from queue33 import rows,ident
from cascade33 import mappings,match
from share_moves import ordered_even
from harvest import legal
from focus_h9 import OPEN

def wishes(doc):
    q=[parsed(a['head'])for a in doc['roots']]
    q+=list(map(parsed,('H8 H9 I9 G7','H8 H9 I9 J10')))
    need(len(q)==len(set(q))and {cell(z[2])for z in q}==OPEN and
        all(z[:2]==(112,97) and len(z)==4 and legal(z)for z in q),'unexpected root set')
    keys=defaultdict(list)
    for z in q:
        for p in range(225):
            if p not in z:keys[ident(z+(p,))].append(z+(p,))
    return q,keys

def choose(d,keys):
    views=mappings(q[0] for q in keys.values())
    plans={}
    for path in sorted((d/'cache33').glob('*.zst.jsonl')):
        for r in rows(path):
            if r['through']!=33:continue
            h=parsed(r['head']+' '+r['reply'])
            if len(h)!=6 or h[:2]!=(112,97):raise ValueError('bad index')
            for q,w in match(views,h):
                k=ident(q)
                need(k in keys,'wrong target')
                t=(r['length'],int(h[:-1]!=q),path.name,r['index'],r['sha256'],q+(w,))
                if k not in plans or t<plans[k]:plans[k]=t
    return plans

def run(d,out,plan_only=False):
    from archive import stream
    from mixed import MAGIC
    from pool33 import MAGIC as POOL
    parents,keys=wishes(json.loads((d/'h9-by-third.json').read_bytes()))
    found=choose(d,keys)
    by_file=defaultdict(lambda:defaultdict(list))
    for k,item in found.items():
        n,remapped,name,i,sha,h=item
        by_file[name][i].append((n,sha,h))
    done=set(found)
    for p in ('h9others1','h9others2'):
        for r in rows(d/p/'trials.jsonl'):
            if r.get('through')==33 and r['result']=='SAFE' and r['verified_nodes']>0:
                done.add(ident(parsed(r['head'])))
    debt={encode(q):[cell(p)for p in range(225)if p not in q and ident(q+(p,))not in done]for q in parents}
    print('planned entries',len(found),'raw MiB',sum(a[0]for a in found.values())//1048576,flush=True)
    for p,v in debt.items():print(p,len(v),' '.join(v[:8]),flush=True)
    if plan_only:return
    (out/'proofs').mkdir(parents=True,exist_ok=False)
    atomic(out/'planned.json',json.dumps(debt,indent=1).encode())
    complete=0;stats=Counter()
    with Replay()as judge,(out/'trials.jsonl').open('x',buffering=1)as log:
        for name,parts in by_file.items():
            path=Path('release')/name.removesuffix('.jsonl')
            with subprocess.Popen(['zstd','-qdc','--',str(path)],stdout=subprocess.PIPE)as proc:
                inp=proc.stdout
                sig=inp.readline(80)
                need(sig==MAGIC or sig.startswith(POOL),'bad magic')
                count=118*221 if sig==MAGIC else int(sig[len(POOL):])
                for i in range(count):
                    n,sha=inp.readline(128).split();n=int(n)
                    if i not in parts:
                        for _ in stream(inp,n):pass
                        continue
                    data=inp.read(n)
                    need(len(data)==n and digest(data)==sha.decode(),'bad source')
                    v,t,head,_=header(data)
                    need(v==b'H35c' and t==33 and len(head)==6 and head[:2]==(112,97) and legal(head),'not usable')
                    for length,entry,h in parts[i]:
                        need(length==n and entry==sha.decode()and legal(h),'mismatched entry')
                        buf=ordered_even(data,h,33)
                        r=dict(head=encode(h[:-1]),through=33,reply=cell(h[-1]),body_bytes=len(header(buf)[3]),
                               sha256=digest(buf),origin=encode(head),source_sha256=entry,member=i)
                        accept(r,buf,judge,h[:-1],out/'proofs')
                        need(r['result']=='SAFE' and r['verified_nodes']>0,'replay failed')
                        print(json.dumps(r),file=log)
                        complete+=1;stats['nodes']+=r['verified_nodes'];stats['permuted']+=h!=head
                        if complete%200==0:print('verified',complete,flush=True)
                need(not inp.read(1)and proc.wait()==0,'trailing bytes')
    need(complete==len(found),'incomplete restore')
    atomic(out/'summary.json',json.dumps(dict(verified=complete,**stats)).encode())
    print('PASS',complete,dict(stats),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--plan-only',action='store_true')
    a=p.parse_args()
    run(Path('build/short33'),a.out,a.plan_only)
