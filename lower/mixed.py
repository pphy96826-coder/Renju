"""A fully replayable lower bound with a separate verified horizon per B5.
No alias or machine-local evidence reference is stored. Each member starts with its
actual moves, including the four moves of its chosen parent. No move filter.
SPDX-License-Identifier: GPL-3.0-only
"""
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from contextlib import ExitStack
from collections import Counter,defaultdict
from pathlib import Path
import argparse,sys,time,os,io,json,threading,subprocess,gzip,tempfile,hashlib,re
from archive import stream,member
from defense import header,encode,parsed,Replay,atomic,need,digest
from share_moves import transfer
from cover import combine
from queue33 import rows,ident,proofrows,allroots
from check import cell

MAGIC=b'H35-MIXED-1\n'
LEVELS=(27,29,31,33)
def options(d):
    roots=defaultdict(list)
    for q in allroots(d):roots[q[2]].append(q)
    watch=d/'watch-roots.txt'
    for line in watch.read_text().splitlines() if watch.exists()else []:
        if not line.strip():continue
        q=parsed(line);need(q[2]in roots and len(q)==4 and q[:2]==parsed('H8 H9'),'invalid branch')
        if q not in roots[q[2]]:roots[q[2]].append(q)
    return roots
def plan(d,t,supplement=()):
    import retired
    blocked=retired.read(d)
    need(t in LEVELS,'bad target')
    sources={}
    for level in LEVELS:
        if level<t:continue
        if level==27:
            paths=[d/'recovered'/'pool',d/'target27',d/'close7a',d/'close7a2',d/'close7b',d/'close7b2']
            it=proofrows(d,27,[p for p in paths if(p/'trials.jsonl').exists()])
        else:
            it=proofrows(d/('recovered' if level==33 else 'tier%d'%level),level)
        for q,r in it:
            k=ident(q)
            if k not in sources or sources[k]['body_bytes']>r['body_bytes']:sources[k]=r
    # A completed forest may still be queued for a second catalogue replay.
    # Only use the final, bound 5-move members. The full independent verification
    # of every archived entry is mandatory irrespective of its provenance.
    if supplement:
        for q,r in proofrows(d,t,supplement):
            need(r.get('verified_nodes',0)>0 and not r.get('failures'),'unfinished supplemental branch')
            sources.setdefault(ident(q),r)
    chosen=[];by=Counter();size=0;missing={};ready=0;empty=0
    for b,choices in sorted(options(d).items()):
        def score(q):
            missing=0;bytes_=0
            for x in range(225):
                if x in q:continue
                v=sources.get(ident(q+(x,)))
                if v is None:missing+=1
                else:bytes_+=v['body_bytes']
            return missing,bytes_
        parent=min(retired.remaining(choices,t,blocked),key=score)
        cnt=0
        for x in range(225):
            if x in parent:continue
            h=parent+(x,);k=ident(h);r=sources.get(k)
            if r is None:missing[k]=h;cnt+=1;continue
            chosen.append((h,r));by[r['through']]+=1;size+=r['body_bytes']
        if cnt==0:ready+=1
        empty+=cnt
    report=dict(target=t,prepared=ready,count=len(chosen),by_level=dict(by),bytes=size,
                gaps=len(missing),missing_slots=empty)
    return chosen,sorted(missing.values()),report

def check_coverage(histories,t):
    """Independent of plan(), D4 index keys and every previous run."""
    parent={};children=defaultdict(set);by=Counter()
    for h,end in histories:
        need(end in LEVELS and end>=t and len(h)==6 and len(set(h))==6 and h[:2]==parsed('H8 H9'),'wrong horizon or opening')
        b=h[2];q=h[:4]
        need(parent.setdefault(b,q)==q,'conflicting White fourth')
        need(h[4] not in children[b],'repeated Black fifth')
        children[b].add(h[4]);by[end]+=1
    for b,q in parent.items():
        need(children[b]==set(range(225))-set(q),'missing Black fifth')
    answers=combine([dict(history=encode(q),end=t)for q in parent.values()],'H9',t)
    need(len(answers)==223 and sum(by.values())==118*221,'insufficient strategies')
    return by
def pack(chosen,dest,t,level):
    need(len(chosen)==118*221,'missing Black decision slots')
    need(not dest.exists()and 1<=level<=19,'bad destination or level')
    start=time.monotonic()
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False)as tmp:
        path=Path(tmp.name)
        try:
            with subprocess.Popen(['zstd','-q','-T4','-'+str(level),'-c'],stdin=subprocess.PIPE,stdout=tmp)as z:
                z.stdin.write(MAGIC)
                for n,(q,r)in enumerate(chosen,1):
                    d=gzip.decompress(Path(r['certificate']).read_bytes())
                    v,end,h,_=header(d)
                    need(v==b'H35c'and t<=end==r['through']and h[:-1]==parsed(r['head'])and
                         r['sha256']==digest(d)and r['verified_nodes']>0,'corrupt source')
                    actual=transfer(d,q,end)
                    z.stdin.write(('%d %s\n'%(len(actual),digest(actual))).encode())
                    z.stdin.write(actual)
                    if n%2500==0:print('wrote',n,round(time.monotonic()-start,2),flush=True)
                z.stdin.close();need(z.wait()==0,'compression failed')
            tmp.flush();os.fsync(tmp.fileno())
            os.link(path,dest)
        finally:path.unlink(missing_ok=True)
    print('compressed',dest.stat().st_size,flush=True)

def descriptor(f,t):
    line=f.readline(100)
    need(re.fullmatch(rb'[1-9][0-9]{0,17} [0-9a-f]{64}\n',line),'invalid member descriptor')
    size,sha=line.split();n=int(size);pre=f.readline(512)
    need(pre.endswith(b'\n')and len(pre)<=n,'truncated prefix')
    version,end,q,_=header(pre)
    need(version==b'H35c'and len(q)==6 and q[:2]==parsed('H8 H9')and end in LEVELS and end>=t,'invalid certificate or insufficient horizon')
    return n,sha,pre,end,q
def verify(src,t,jobs,exe='build/replay',report=None):
    """Read and replay all 26,078 children and then check all parent obligations."""
    need(t in LEVELS and 1<=jobs<=128,'bad depth or parallelism')
    started=time.monotonic();tls=threading.local();lock=threading.Lock()
    pending=set();records=[]
    with ExitStack()as sessions,subprocess.Popen(['zstd','-qd','-c','--',str(src)],stdout=subprocess.PIPE)as z:
        f=z.stdout;need(f.readline(40)==MAGIC,'bad mixed archive')
        def one(tmp,desc):
            with tmp:
                if not hasattr(tls,'engine'):
                    with lock:tls.engine=sessions.enter_context(Replay(exe))
                return member(tmp,tls.engine,desc)
        def collect(done):
            for task in done:
                records.append(task.result())
                if len(records)%2500==0:print('verified',len(records),round(time.monotonic()-started,2),flush=True)
        with ThreadPoolExecutor(max_workers=jobs)as pool:
            for _ in range(118*221):
                if len(pending)>=jobs*2:
                    done,pending=wait(pending,return_when=FIRST_COMPLETED);collect(done)
                desc=descriptor(f,t)
                tmp=tempfile.SpooledTemporaryFile(max_size=1<<20)
                try:
                    for block in stream(f,desc[0]-len(desc[2])):tmp.write(block)
                    tmp.seek(0);pending.add(pool.submit(one,tmp,desc))
                except BaseException:tmp.close();raise
            collect(pending)
        need(not f.read(1)and z.wait()==0,'unexpected trailing data or invalid zstd')
    by=check_coverage(((parsed(r['history']),r['end'])for r in records),t)
    result=dict(result='PASS',through=t,white='H9',black_thirds=223,parts=118,covered=len(records),by_level=dict(by),
                nodes=sum(r['nodes']for r in records),raw=sum(r['raw']for r in records),
                archive=src.stat().st_size,jobs=jobs,seconds=round(time.monotonic()-started,4))
    if report:atomic(report,(json.dumps(result,indent=1)+'\n').encode())
    print(json.dumps(result),flush=True);return result
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path);p.add_argument('through',type=int,choices=LEVELS)
    p.add_argument('--pack',type=Path);p.add_argument('--plan-only',action='store_true')
    p.add_argument('--checker',default='build/replay');p.add_argument('--jobs',type=int,default=6)
    p.add_argument('--report',type=Path);p.add_argument('--level',type=int,default=8)
    p.add_argument('--supplement',nargs='+',type=Path,default=[])
    a=p.parse_args()
    need(not a.supplement or a.pack,'use supplement with pack')
    if a.pack:
        items,gaps,summary=plan(a.pack,a.through,a.supplement)
        print(json.dumps(summary),flush=True)
        if a.plan_only:return
        need(not gaps and not a.archive.exists(),'proof incomplete or destination exists')
        with tempfile.TemporaryDirectory(dir=a.archive.parent)as tmp:
            path=Path(tmp)/'mixed.zst'
            pack(items,path,a.through,a.level)
            verify(path,a.through,a.jobs,a.checker,a.report)
            os.link(path,a.archive)
    else:
        need(not a.plan_only,'--plan-only requires --pack')
        verify(a.archive,a.through,a.jobs,a.checker,a.report)
if __name__=='__main__':main()
