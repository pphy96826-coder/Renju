"""Rescue an odd target from a solved explicit child of a different commitment.
Condition on the position after the new White reply. The old and new Black
move order may differ. Never infer anything from an absent candidate.
SPDX-License-Identifier: GPL-3.0-only
"""
from collections import defaultdict,Counter
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import argparse,gzip,json,subprocess,time
from queue33 import rows,proofrows
from defense import header,digest,raw,accept,parsed,encode,Replay,atomic,need
from join33 import img
from share_moves import ordered_even
from check import cell,symmetry
from harvest import legal
from forest import decoded

def query(targets):
    """Index compatible Black prefixes. Record each orientation independently."""
    idx=defaultdict(list)
    for h in set(targets):
        need(len(h)%2 and len(h)>=7 and legal(h),'target is not a real white decision')
        for i in range(8):
            q=img(h,i);b=frozenset(q[::2]);w=frozenset(q[1::2])
            for x in q[2::2]:idx[b-{x}].append((x,w,h,i))
    return idx
def eligible(idx,h):
    w0=frozenset(h[1::2])
    for x,w,target,i in idx.get(frozenset(h[::2]),()):
        if x in w0 or len(w0-w)>1:continue
        yield x,w,target,i

def extract(d,exe='build/replay'):
    v,t,h,payload=header(d)
    need(v==b'H35c','unexpected proof version')
    if payload[:1]==b'\xfa':
        need(len(payload)>2 and payload[1]<8,'bad orientation')
        h=img(h,payload[1]);payload=payload[2:]
        d=raw(t,h,payload)
    k=(t-len(h)-1)//2
    proc=subprocess.run([str(exe),'--export',str(k),'225'],input=d,capture_output=True)
    need(proc.returncode==0,'source replay failed '+proc.stderr.decode()[:200])
    first,*lines=proc.stdout.decode().splitlines()
    need(first.startswith('PASS ')and first.split()[6:]==d.split(b'\n')[0].decode().split(),'wrong export')
    for line in lines:
        label,*info=line.split()
        if label!='SAMPLE':continue
        all_,cost,start,stop,*q=map(int,info)
        need(all_<=225 and tuple(q[:-2])==h and 0<=start<=stop<=len(payload),'bad extracted child')
        yield tuple(q),payload[start:stop]

def options(src,idx,t,track):
    """Match full colour sets after White. Do not manufacture legal histories."""
    for h,body in src:
        if h[-1]>=225 or h[-2]>=225:continue
        for x,w,target,i in eligible(idx,h[:-2]):
            if x!=h[-2]:continue
            after=frozenset(h[1::2]);diff=after-w
            if len(diff)!=1 or not w<=after:continue
            move=next(j for j in range(225)if symmetry(j,i)in diff)
            z=target+(move,)
            if move in target or not legal(z):continue
            data=ordered_even(raw(t,h,body),z,t)
            track['matches']+=1
            yield z,h,data

def fragments(d,t,idx):
    for p in sorted(d.glob('p%d*'%t)):
        if not (p/'summary.json').is_file():continue
        for r in rows(p/'roots.jsonl'):
            if r['through']!=t or 'partial'not in r:continue
            h=parsed(r['head']);bs={x for x,*_ in eligible(idx,h)}
            if not bs:continue
            with gzip.open(p/'partial'/r['partial'],'rb')as f:
                meta=json.loads(f.readline());origin=f.tell()
                need(tuple(meta['q'])==h and meta['through']==t,'bad fragment source')
                for b,o,n in sorted(((int(b),o,n) for b,(o,n)in meta['parts'].items()if int(b)in bs),key=lambda v:v[1]):
                    f.seek(origin+o);chunk=f.read(n)
                    need(len(chunk)==n and n>0,'truncated fragment')
                    if chunk[0]>=225:continue
                    yield h+(b,chunk[0]),chunk[1:]

def run(d,t,targets,out,jobs,include=True):
    start=time.monotonic();idx=query(targets)
    stats=Counter(requested=len(set(targets)));found={};records={}
    out.mkdir(exist_ok=False,parents=True)
    def accumulate(src):
        for z,h,buf in options(src,idx,t,stats):
            q=z[:-1]
            if q not in found or len(found[q][1])>len(buf):
                found[q]=h,buf
    accumulate(fragments(d,t,idx))
    print('matched explicit parts',len(found),flush=True)
    if include:
        store=d/('recovered'if t==33 else 'tier%d'%t)
        for h,r in proofrows(store,t):
            if r['reply']=='-':continue
            z=h+parsed(r['reply'])
            if any(eligible(idx,z)):records[r['sha256']]=r
        stats['filtered']=len(records)
        print('compatible parents',len(records),flush=True)
        def visit(r):return list(extract(decoded(r)))
        with ThreadPoolExecutor(max_workers=jobs)as pool:
            tasks={pool.submit(visit,r)for r in records.values()}
            while tasks:
                task=next(as_completed(tasks));tasks.remove(task)
                accumulate(task.result())
    with Replay()as check,(out/'trials.jsonl').open('x')as f:
        for q,(origin,buf)in sorted(found.items()):
            _,_,z,body=header(buf)
            r=dict(head=encode(q),reply=cell(z[-1]),origin=encode(origin),through=t,sha256=digest(buf),body_bytes=len(body),visits=0)
            accept(r,buf,check,q,out/'proofs')
            need(r['result']=='SAFE','replay failed')
            print(json.dumps(r),file=f,flush=True)
            stats['verified']+=1;stats['nodes']+=r['verified_nodes']
            print('matched',r['head'],r['reply'],'from',r['origin'],flush=True)
    stats['seconds']=round(time.monotonic()-start,3)
    atomic(out/'summary.json',json.dumps(stats).encode())
    print(dict(stats),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('base',type=Path)
    p.add_argument('through',type=int,choices=(29,31,33));p.add_argument('out',type=Path)
    p.add_argument('heads',nargs='+',type=Path);p.add_argument('--jobs',type=int,default=5)
    p.add_argument('--parts-only',action='store_true')
    a=p.parse_args()
    target={parsed(h)for f in a.heads for h in f.read_text().splitlines()if h}
    need(all(a.through-len(h)>=8 for h in target),'too close to leaf to transport')
    run(a.base,a.through,target,a.out,a.jobs,not a.parts_only)
