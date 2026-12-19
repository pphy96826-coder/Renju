"""Paired H9/I8 off-centre policy trials. A displaced reflection NEVER
identifies game states. Every exported source and successful target goes
through the unchanged standalone replay program.
SPDX-License-Identifier: GPL-3.0-only
"""
import time, struct, sys, subprocess, argparse, os, json, gzip, tempfile
from collections import defaultdict, Counter
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from defense import Replay, Worker, accept, parsed, encode, raw, header, atomic, digest, need, cell
from join33 import terminal_payload
from queue33 import rows
ROOT=parsed("H8 H9 I9 I8 G10")
MAGIC=struct.pack('=Q',0x4833354d49523031)

def reflect(p):
    if not 0<=p<210 or p%15==0:return None
    return (p%15-1)*15+p//15+1

def twin(q):
    need(q[:5]==ROOT,'unexpected root')
    z=tuple(map(reflect,q[5:]))
    return None if None in z else ROOT+z

def targets(src,kind='gap'):
    pending={}
    for r in rows(src/'jobs.jsonl'):
        q=parsed(r['head'])
        if len(q)!=7 or q[:5]!=ROOT:continue
        need(q not in pending and r['branch']==q[-1],'duplicate job or bad split')
        pending[q]=r
    groups=defaultdict(list)
    for q,j in pending.items():
        z=twin(q)
        if not z or z==q or z not in pending or j['result']!='CANDIDATE':continue
        dest=pending[z]
        if kind=='gap' and dest['result']!='LIMIT':continue
        if kind=='both' and dest['result']!='CANDIDATE':continue
        need(j['limit']==dest['limit'],'unequal original budget')
        groups[q[:-1]].append((q,z))
    return groups

def sources(src,t,kind):
    plan=targets(src,kind)
    output=[]
    for r in rows(src/'roots.jsonl'):
        q=parsed(r['head'])
        if q not in plan:continue
        with gzip.open(src/'partial'/r['partial'],'rb')as f:
            meta=json.loads(f.readline())
            need(tuple(meta['q'])==q and meta['through']==t,'invalid fragment')
            body=f.read()
        for s,z in plan.pop(q):
            b=s[-1]
            pos,n=meta['parts'][str(b)]
            chunk=body[pos:pos+n]
            need(len(chunk)==n and n>0 and chunk[0]<225,'malformed reply')
            chunk=terminal_payload(q,t,b,chunk)
            data=raw(t,s+(chunk[0],),chunk[1:])
            output.append((s,z,data))
    need(not plan,'unfinished inputs')
    return sorted(output,key=lambda u:(len(u[2]),u[1]))

def export(data,path,exe='build/export_offset',*,top=False,permutation=None,extra_turns=0):
    before=time.monotonic()
    env=dict(os.environ,MIRROR_EXPORT=str(path))
    env.pop("MIRROR_TOP",None)
    env.pop("MIRROR_PERMUTATION",None)
    env.pop("H35_HINT_EXTRA_TURNS",None)
    if extra_turns:
        tag,t,_,_=header(data)
        need(type(extra_turns) is int and 1<=extra_turns<=4 and t+2*extra_turns<=35,
             'unsupported horizon for move hints')
        env["H35_HINT_EXTRA_TURNS"]=str(extra_turns)
    if permutation is not None:
        need(sorted(permutation)==list(range(225)),'bad strategy permutation')
        proposal=path.with_suffix('.coords')
        need(path!=proposal,'name collision')
        proposal.write_bytes(bytes(permutation))
        env['MIRROR_PERMUTATION']=str(proposal)
    if top:env["MIRROR_TOP"]="1"
    proc=subprocess.run([str(exe)],input=data,capture_output=True,env=env)
    need(proc.returncode==0 and proc.stdout.startswith(b'PASS '),'source export failed '+proc.stderr[-180:].decode())
    tag,kept,clipped,omitted=proc.stderr.split()
    need(tag==b'MIRROR' and path.stat().st_size==8+int(kept)*9,'incomplete export')
    return dict(kept=int(kept),clipped=int(clipped),omitted=int(omitted),export_seconds=round(time.monotonic()-before,7))

def batch(item,shard,t,width,cap,flags,out,arms,*,projection=None):
    with tempfile.TemporaryDirectory(prefix='h35-offset-')as tmp, Replay()as check:
        path=Path(tmp)/'policy'
        report=Path(tmp)/'report'
        config=dict(flags,FRESH=1,PERSIST=0,MIRROR_POLICY=path,MIRROR_REPORT=report)
        with Worker(t,cap,width,'build/mirror',config)as solver:
            for idx,(s,z,data)in shard:
                before=time.monotonic()
                check.check(data,s,t)
                info=dict(source=encode(s),target=encode(z),source_sha=digest(data),
                          source_replay_seconds=round(time.monotonic()-before,7))
                perm=projection(s,z) if projection is not None else None
                if perm is not None:info.update(projection=digest(bytes(perm)))
                info.update(export(data,path,top=bool(flags.get("MIRROR_TOP")),permutation=perm))
                policy=path.read_bytes()
                need(policy[:8]==MAGIC,'bad header')
                for arm in (arms if idx%2==0 else arms[::-1]):
                    path.write_bytes(dict(control=MAGIC,first=policy[:17],mirror=policy)[arm])
                    report.unlink(missing_ok=True)
                    rec,doc=solver.search(z)
                    q,h,v=map(int,report.read_text().split())
                    need(arm!='control' or (q,h,v)==(0,0,0),'policy leak')
                    rec.update(arm=arm,paired=idx,lookups=q,mirror_hits=h,virtual_hits=v,**info)
                    accept(rec,doc,check,z,out/'proofs')
                    item(rec)

def metrics(log):
    byarm=defaultdict(dict)
    for r in rows(log):
        byarm[r['arm']][r['head']]=r
    if not byarm:return {}
    common=set.intersection(*(set(a)for a in byarm.values()))
    ok=lambda r:r['result'] in ('SAFE','WHITE_WIN')
    summary=dict(pairs=len(common),arms={})
    good={}
    for arm,data in sorted(byarm.items()):
        sample=[data[h]for h in common]
        good[arm]={r['head']for r in sample if ok(r)}
        result={f:round(sum(r[f]for r in sample),6) for f in ('visits','cpu','mirror_hits','virtual_hits','export_seconds','source_replay_seconds')}
        result.update(checked=len(good[arm]),by_reply=Counter(h.split()[5]for h in good[arm]))
        summary['arms'][arm]=result
    if 'mirror'in byarm and 'control'in byarm:
        delta=good['mirror']-good['control']
        lost=good['control']-good['mirror']
        summary.update(added=sorted(delta),lost=sorted(lost))
    return summary

def main():
    import threading
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--jobs',type=int,default=8)
    p.add_argument('--kind',choices=['gap','both'],default='gap')
    p.add_argument('--limit',type=int)
    p.add_argument('--take',type=int)
    p.add_argument('--split-sources',type=Path,help="measure every source-covered subproblem in an offset split")
    p.add_argument('--retry',type=Path,help="only the mirror arm's open targets")
    p.add_argument('--top',action='store_true')
    p.add_argument('--fast',action='store_true')
    p.add_argument('--slice',type=int)
    p.add_argument('--arms',nargs='+',choices=['control','first','mirror'],default=['control','mirror'])
    a=p.parse_args()
    cfg=json.loads((a.src/'settings.json').read_text())
    t=cfg['through']
    cap=a.limit or cfg['limit_per_piece']
    need(0<a.jobs<=128 and 0<cap<=10**10 and len(set(a.arms))==len(a.arms),'options')
    flags=cfg["flags"]
    if a.top:flags["MIRROR_TOP"]=1
    if a.fast:flags["MIRROR_FAST"]=1
    if a.slice is not None:flags["SLICE"]=a.slice
    for k in ['SURVIVORS','BANK','ADVICE','LOSSES']:
        if k in flags:need(Path(flags[k]).is_file(),'unavailable '+k)
    a.out.mkdir()
    (a.out/'proofs').mkdir()
    begin=time.monotonic()
    if a.split_sources:
        from offset_split import pairs
        need(a.kind=='gap','use default selector with split inputs')
        tasks=pairs(a.src,a.split_sources,t)
    else:tasks=sources(a.src,t,a.kind)
    if a.retry:
        unfinished={r['target']:r['source_sha']for r in rows(a.retry/'trials.jsonl')if r.get('arm')=='mirror'and r['result']in ('LIMIT','UNKNOWN') and r['through']==t}
        tasks=[(s,z,data)for s,z,data in tasks if unfinished.get(encode(z))==digest(data)]
        need(len(tasks)==len(unfinished),'different retry source')
    tasks=tasks[:a.take]
    need(bool(tasks),'no matching pairs')
    j=min(len(tasks),a.jobs)
    manifest=dict(through=t,limit=cap,jobs=j,arms=a.arms,kind=a.kind,width=cfg['width'],
                  top=a.top,fast=a.fast,slice=flags.get('SLICE'),pairs=len(tasks),by_reply=Counter(cell(z[5])for s,z,d in tasks),
                  inputs=digest((a.src/'jobs.jsonl').read_bytes()),
                  binaries={k:digest(Path('build',k).read_bytes())for k in ('mirror','export_offset','replay')})
    if a.split_sources:
        manifest.update(kind='covered',split_sources=digest((a.split_sources/'report.json').read_bytes()))
    atomic(a.out/'settings.json' ,json.dumps(manifest,indent=1).encode())
    print('pairs',len(tasks),'bytes',sum(len(d)for s,z,d in tasks),manifest['by_reply'],flush=True)
    lock=threading.Lock()
    count=Counter()
    log=a.out/'trials.jsonl'
    with log.open('w')as stream:
        def item(r):
            with lock:
                stream.write(json.dumps(r)+'\n')
                stream.flush()
                count['all']+=1
                if r['result']in ('SAFE','WHITE_WIN'):count[r['arm']]+=1
                if count['all']%10==0:print('checked',dict(count),'s',round(time.monotonic()-begin,2),flush=True)
        with ThreadPoolExecutor(j)as pool:
            futures=[pool.submit(batch,item,list(enumerate(tasks))[i::j],t,cfg['width'],cap,flags,a.out,a.arms)for i in range(j)]
            for f in as_completed(futures):f.result()
    summary=metrics(log)
    need(len(tasks)==summary['pairs'] and count['all']==len(tasks)*len(a.arms),'incomplete experiment')
    summary.update(seconds=round(time.monotonic()-begin,3))
    atomic(a.out/'summary.json',json.dumps(summary,indent=1).encode())
    print(summary,flush=True)
if __name__=='__main__':main()
