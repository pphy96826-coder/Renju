"""Join only complete sets of B5 branches. Every completed root is independently replayed."""
import argparse,gzip,json,sys,tempfile,shutil,time,os
from collections import Counter
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from defense import encode,parsed,need,header,digest,Replay,raw,atomic
from check import symmetry,cell
from queue33 import rows,proofrows,allroots,ident
from split import Assembly
from functools import lru_cache
def img(q,t):
    return tuple(symmetry(x,t) for x in q)
def colored(q):return frozenset(q[::2]),frozenset(q[1::2])
def rebind(q,s):
    """Permute legal move order or transform the entire board, never a local patch."""
    return next(t for t in range(8) if colored(img(q,t))==colored(s))
def attach(q,a,through):
    path=Path(a['certificate'])
    d=gzip.decompress(path.read_bytes())
    need(digest(d)==a['sha256'],'modified child')
    version,end,source,body=header(d)
    need(end==through and version==b'H35c' and len(source)==len(q)+1 and len(q)==5 and source[:-1]==parsed(a['head']),'wrong child')
    t=rebind(q,source[:-1])
    w=next(w for w in range(225)if symmetry(w,t)==source[-1])
    need(w not in q,'occupied response')
    if body[:1]==b'\xfa':
        extra=body[1];need(extra<8,'bad map')
        t=next(u for u in range(8)if symmetry(1,u)==symmetry(symmetry(1,t),extra))
        body=body[2:]
    if t and body:body=bytes([250,t])+body
    return bytes([w])+body
def terminal_payload(q,t,b,chunk):
    # Old provisional partials can contain a marker on an empty reply.
    # Do not change the source file. Reconstruct the shorter child only
    # when the independent checker accepts it with no payload at all.
    if b<0 or len(chunk)!=3 or chunk[0]>=225 or chunk[1]!=250 or chunk[2]>=8:
        return chunk
    h=q+(b,chunk[0])
    with Replay(cross=True)as verifier:
        verifier.check(raw(t,h,b''),h,t)
    return chunk[:1]

def read_partial(p,root):
    with gzip.open(p,'rb')as f:
        x=json.loads(f.readline())
        need(tuple(x['q'])==root.q and x['through']==root.end,'wrong saved partial')
        root.todo=tuple(x['todo'])
        root.parts={int(i):(a,n)for i,(a,n)in x['parts'].items()}
        need(-1 in root.parts,'no plan')
        shutil.copyfileobj(f,root.spool,1<<18);root.total=root.spool.tell()
        need(sum(v[1]for v in root.parts.values())==root.total,'partial size mismatch')
        for i,(start,size) in list(root.parts.items()):
            if i<0 or size!=3:continue
            root.spool.seek(start)
            old=root.spool.read(size)
            need(len(old)==size,'truncated saved response')
            new=terminal_payload(root.q,root.end,i,old)
            if len(new)!=size:
                root.parts[i]=(start,len(new));root.total-=size-len(new)
        root.spool.seek(0,2)
        return [b for b in root.todo if b not in root.parts]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('d',type=Path)
    parser.add_argument('t',type=int)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--roots',type=Path)
    parser.add_argument('--jobs',type=int,default=6)
    parser.add_argument('--checker',default='build/replay')
    parser.add_argument('--only-report',action='store_true')
    parser.add_argument('--extra',type=Path,nargs='*',default=[])
    parser.add_argument('--pool-from',nargs='+',type=Path,help='explicit replay inputs, excluding every later experiment')
    a=parser.parse_args();d=a.d;t=a.t
    roots=[parsed(x)for x in a.roots.read_text().splitlines()] if a.roots else allroots(d)
    need(len(set(roots))==len(roots)and all(len(q)==4 and q[:2]==parsed('H8 H9') for q in roots),'wrong roots')
    a.out.mkdir(parents=True,exist_ok=True)
    pool={}
    for q,r in proofrows(d,t,a.pool_from):
        k=ident(q)
        if k not in pool or r['body_bytes']<pool[k]['body_bytes']:pool[k]=r
    completed={};partials={}
    for f in [d/('t%d'%t)/'roots.jsonl',*(p/'roots.jsonl'for p in a.extra),a.out/'roots.jsonl']:
        for r in rows(f):
            if r['through']!=t:continue
            q=parsed(r['head'])
            if r['result']=='SAFE':
                p=Path(r['certificate']);need(p.is_file(),'missing earlier evidence')
                completed[q]=r
            elif 'partial'in r:partials[q]=(f.parent/'partial'/r['partial'],tuple(x['black']for x in r['failures']))
    def needs(q):
        return partials[q][1] if q in partials else (b for b in range(225)if b not in q)
    def todo(q):return [q+(b,)for b in needs(q) if ident(q+(b,))not in pool]
    def finish(q):
        root=Assembly(q,t,1<<20)
        root.spool=tempfile.SpooledTemporaryFile(max_size=root.threshold)
        swaps=0
        try:
            if q in partials:
                missing=read_partial(partials[q][0],root)
                need(set(missing)==set(partials[q][1]),'saved gap list mismatch')
            else:
                root.todo=tuple(needs(q));missing=root.todo;root.store(-1,b'\xff')
            for b in missing:
                h=q+(b,)
                rec=pool[ident(h)]
                if parsed(rec['head'])!=h:swaps+=1
                root.store(b,attach(h,rec,t))
            with Replay(a.checker)as replay:r=root.finalize(replay,a.out/'proofs')
            r.update(reassembled=len(missing),moved=swaps)
            return r
        finally:root.close()
    eligible=[];gaps=[];counts=Counter()
    for q in roots:
        if q in completed:continue
        missing=todo(q)
        if not missing:eligible.append(q)
        gaps.extend(missing)
        if missing:counts[encode(q)]=len(missing)
    if eligible and not a.only_report:
        with ThreadPoolExecutor(max_workers=a.jobs)as executor,(a.out/'roots.jsonl').open('a')as report:
            for r in executor.map(finish,eligible):
                need(r['result']=='SAFE','replay failed')
                completed[parsed(r['head'])]=r
                print(json.dumps(r),file=report,flush=True)
                print('PASS',r['head'],r['reassembled'],r['moved'],r['verified_nodes'],flush=True)
    unique={}
    for q in gaps:unique.setdefault(ident(q),encode(q))
    atomic(a.out/'gaps.txt',''.join(x+'\n'for x in unique.values()).encode())
    good=[q for q in roots if q in completed]
    summary=dict(through=t,requested=len(roots),replayed=len(good),legal_thirds=sum(1 if q[2]%15==7 else 2 for q in good),
        eligible=len(eligible),gaps=len(gaps),unique=len(unique),active=len(counts),indexed=len(pool),by_parent=counts)
    atomic(a.out/'summary.json',(json.dumps(summary,indent=1)+'\n').encode())
    print({k:v for k,v in summary.items()if k!='by_parent'})
if __name__=='__main__':main()
