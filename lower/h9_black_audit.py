"""Independent all-white-reply attack audit. Ranking never closes a child.
SPDX-License-Identifier: GPL-3.0-only
"""
import sys,gzip,json,time,os
from pathlib import Path as P
from concurrent.futures import ProcessPoolExecutor
from defense import parsed,encode,need,digest,atomic
from check import cell
from kill import api
from attack_proof import tag,SCHEMA,replay
from harvest import legal

folder=P("build/h9-attack-audit")
def dest(h):
    return folder/(bytes(h).hex()+'.gz')
def dump(h,row):
    atomic(dest(h),gzip.compress(json.dumps(row,separators=(',',':')).encode(),compresslevel=1,mtime=0))
def solve(params):
    h,cap,force=params
    if dest(h).is_file():return 1
    if not legal(h):return -1
    try:r=api.search(bytes(h),min(19,33-len(h)),cap,force)
    except ValueError as e:
        if 'out-of-area' not in str(e):raise
        return 0
    if r['status']!='WIN':return 0
    dump(h,dict(head=encode(h),black=r['b'],token=r['token']))
    return 1
def children(q):
    return [q+(w,)for w in range(225)if w not in q]
def loadtree(h):
    d=json.loads(gzip.decompress(dest(h).read_bytes()))
    need(d['head']==encode(h),'wrong source')
    nodes={tag(h):d}
    if 'token' not in d:
        for x in children(h+(d['black'],)):nodes.update(loadtree(x))
    return nodes
def export(q):
    h=q[:-1]
    node=dict(head=encode(h),black=q[-1])
    nodes={tag(h):node}
    for x in children(q):nodes.update(loadtree(x))
    obj=dict(format=SCHEMA,targets=[encode(h)],nodes=nodes)
    raw=gzip.compress(json.dumps(obj,sort_keys=True,separators=(',',':')).encode(),mtime=0)
    proof=replay(json.loads(gzip.decompress(raw)),33,P('build/upper/v75'),[h])
    d=folder/bytes(q).hex()
    atomic(d/'proof.json.gz',raw)
    atomic(d/'target.txt',(encode(h)+'\n').encode())
    if not dest(h).exists():dump(h,node)
    print('PASS',encode(q),digest(raw),proof,flush=True)
def run(source,cap,jobs):
    folder.mkdir(exist_ok=True)
    qs=[parsed(q)for q in P(source).read_text().splitlines()if q.strip()]
    need(qs and all(q[:2]==(112,97)and len(q)%2 and len(q)<=31 and legal(q)for q in qs),'invalid attack')
    todo={h:None for q in qs for h in children(q) if not dest(h).exists()}
    now=time.monotonic()
    if todo:
        with ProcessPoolExecutor(max_workers=min(jobs,len(todo)))as pool:
            result=list(pool.map(solve,((z,cap,-1)for z in todo)))
            print(len(result),'queries',sum(x==1 for x in result),'wins',round(time.monotonic()-now,2),'seconds',flush=True)
    for q in sorted(qs,key=len,reverse=True):
        pending=[cell(h[-1])for h in children(q) if not dest(h).exists()]
        atomic(folder/(bytes(q).hex()+'.open'),(' '.join(pending)+'\n').encode())
        print(encode(q),len(pending),pending[:18],flush=True)
        if not pending:export(q)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
