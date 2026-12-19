"""Reconstruct the archived H9 branches from real, verifiable witnesses.
The old dashboard selects candidate moves only. The 8 active roots retain
their own queue. This inventory never accepts a score, path or old log as proof.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse, collections, gzip, hashlib, json, os, shutil, time
from pathlib import Path as P
from concurrent.futures import ThreadPoolExecutor
from defense import Replay,header,encode,parsed,cell,atomic,need,digest
from queue33 import ident,rows
from harvest import legal
from cascade33 import mappings,match
from focus_h9 import OPEN
from h9_fold_stream import fold_checked
from cover import combine

D=P('build/short33')
BASE=P('whole33')
NAMES=('H9-B29.h35.zst','H9-verified-children-01.zst')
def save(f,r):
    atomic(f,(json.dumps(r,separators=(',',':'))+'\n').encode())
def load(f):return json.loads(f.read_bytes())
def fifths(q):return [q+(i,) for i in range(225)if i not in q]
def keyset(parents):
    return {ident(q):q for p in parents for q in fifths(p)}
def checkparents(parents):
    allmoves=combine([{'history':encode(q),'end':33}for q in parents],'H9',33)
    need(len(parents)==118 and len(allmoves)==223 and all(legal(q)for q in parents),'invalid partition')
def stage():
    from h9_inventory import proof_sources
    source=load(P('live/current.json'))
    choices=collections.defaultdict(set)
    for q in load(D/'cache33/plan.json'):
        h=parsed(q);choices[h[2]].add(h)
    for b,w,*_ in source['roots']:
        q=parsed('H8 H9 '+b+' '+w);choices[q[2]].add(q)
    fixed={h[2]:h for h in map(parsed,('H8 H9 '+b+' '+w for b,w,*_ in source['roots']if b in OPEN))}
    fixed[parsed('I9')[0]]=parsed('H8 H9 I9 G7')
    other=[q for b,variants in choices.items()if b not in fixed for q in variants]
    need(all(len(q)==4 and q[:2]==(112,97) and legal(q)for q in other),'old root invalid')
    allkeys=keyset(other)
    index=mappings(allkeys.values())
    best={};probes=[];localfiles={}
    def offer(h,sha,cost,origin):
        for q,w in match(index,h):
            k=ident(q)
            score=(cost,h!=q+(w,),sha)
            if k not in best or score<best[k][0]:
                best[k]=(score,encode(q+(w,)),encode(h),origin)
    for name in NAMES:
        for r in rows(D/'cache33'/(name+'.jsonl')):
            if r['through']==33:
                h=parsed(r['head']+' '+r['reply'])
                offer(h,r['sha256'],r['length'],name)
    for h,(_,_,path,sha) in proof_sources():
        if len(h)==6:
            localfiles[sha]=path
            offer(h,sha,10**13+path.stat().st_size,'local')
    def score(p):
        c=[best.get(ident(q))for q in fifths(p)]
        return sum(e is None for e in c),sum(e[0][0]for e in c if e),p
    rest=[min(choices[b],key=score) for b in sorted(choices)if b not in fixed]
    checkparents(rest+list(fixed.values()))
    want=keyset(rest);known=[];missing=[];to_copy=set()
    for k,q in sorted(want.items(),key=lambda r:r[1]):
        if k not in best:missing.append(q);continue
        (cost,_,sha),actual,src,origin=best[k]
        known.append([sha,actual,src,origin])
        if origin=='local':to_copy.add(str(localfiles[sha]))
    openids=set(map(ident,map(parsed,(D/'fight141.txt').read_text().splitlines())))
    share=[q for q in missing if ident(q)in openids]
    additional=[q for q in missing if ident(q)not in openids]
    plan=dict(roots=list(map(encode,rest)),active=list(map(encode,fixed.values())),known=known,
              reuse=list(map(encode,share)),recover=list(map(encode,additional)))
    save(D/'archive110.json',plan)
    atomic(D/'archive110.txt',''.join(encode(q)+'\n'for q in additional).encode())
    atomic(D/'archive110files.txt',''.join(p+'\n'for p in sorted(to_copy)).encode())
    print('other roots',len(rest),'ready for replay',sum(score(p)[0]==0 for p in rest),
          'sources',len(known),'local',len(to_copy),'shared pending',len(share),'recover',len(additional),flush=True)
def plan():
    a=load(BASE/'archive110.json')
    rest=list(map(parsed,a['roots']));fixed=list(map(parsed,a['active']))
    checkparents(rest+fixed)
    need({cell(q[2])for q in fixed}==OPEN and len(rest)==110,'bad role split')
    return a,rest,fixed
def space():
    root=os.environ.get('H9_HOST_VOLUME', '.')
    need(shutil.disk_usage(root).free>100*1024**3,'space below reserve')
def stock():
    from compression import zstd
    a,_,_=plan()
    area=BASE/'stock';area.mkdir(exist_ok=True)
    for name in NAMES:
        wanted={sha:parsed(src)for sha,_,src,origin in a['known']if origin==name}
        missing={sha for sha in wanted if not(area/(sha+'.bin.gz')).is_file()}
        print(name,'needed',len(wanted),'absent',len(missing),flush=True)
        if not missing:continue
        space()
        with zstd.open(BASE/'archives'/name,'rb')as inp:
            sig=inp.readline(80)
            if sig==b'H35-MIXED-1\n':n=118*221
            else:
                need(sig.startswith(b'H35-B5-POOL-1 '),'archive header mismatch')
                n=int(sig.split()[1]);need(0<n<1000000,'invalid archive count')
            for i in range(n):
                size,sha=inp.readline(128).split();sha=sha.decode();size=int(size)
                need(0<size<10**12 and len(sha)==64,'member framing')
                if i%2000==0:
                    space();print(i,len(missing),flush=True)
                out=area/(sha+'.bin.gz')
                raw=inp.readline(512)
                need(raw.endswith(b'\n')and len(raw)<=size,'bad member length')
                write=sha in missing
                if write:
                    need(header(raw)[:3]==(b'H35c',33,wanted[sha]),'wrong archive prefix')
                    tmp=out.with_suffix('.incoming')
                    z=gzip.GzipFile(filename=str(tmp),mode='wb',compresslevel=1,mtime=0)
                    z.write(raw)
                h=hashlib.sha256(raw)
                remain=size-len(raw)
                try:
                    while remain:
                        data=inp.read(min(524288,remain))
                        need(data,'unexpected EOF')
                        remain-=len(data);h.update(data)
                        if write:z.write(data)
                finally:
                    if write:z.close()
                need(h.hexdigest()==sha,'archive hash mismatch')
                if write:
                    tmp.replace(out);missing.remove(sha)
            need(not missing and inp.read(1)==b'','incomplete or trailing archived witnesses')
    print('archive bytes staged, pending parent replay',flush=True)
def paths():
    paths=[D,BASE/'build/short33']
    for root in paths:
        for p in root.glob('*/proofs/*.bin.gz'):
            yield p
    yield from (BASE/'stock').glob('*.bin.gz')
def available(a,rest):
    loc={path.name[:64]:path for path in paths()}
    have={};lengths={};absent=collections.Counter()
    for sha,actual,source,origin in a['known']:
        if sha not in loc:
            absent[origin]+=1
            continue
        h=parsed(actual);src=parsed(source)
        have[ident(h[:-1])]=(None,h,(None,src,loc[sha],sha))
    unresolved={k:h for k,h in keyset(rest).items()if k not in have}
    if unresolved:
        byblack=mappings(unresolved.values())
        trials=list(D.glob('h9_checked_*/trials.jsonl'))+[BASE/'recovery/confirmed.jsonl',BASE/'late/checked/confirmed.jsonl']
        for file in trials:
            for r in rows(file):
                if r.get('result')!='SAFE' or r.get('through')!=33 or r.get('verified_nodes',0)<1:continue
                h=parsed(r['head'])
                if len(h)==5:h+=parsed(r['reply'])
                if len(h)!=6:continue
                sha=r['sha256'];path=file.parent/'proofs'/(sha+'.bin.gz')
                if not path.is_file():continue
                for q,w in match(byblack,h):
                    have.setdefault(ident(q),(None,q+(w,),(None,h,path,sha)))
    for o,c in absent.items():print('missing source',o,c,flush=True)
    return have,lengths
def cid(q):return BASE/'parents'/(cell(q[2])+'.json')
def seal(jobs,probe=False):
    a,rest,_=plan()
    have,lengths=available(a,rest)
    ready=[];missing={};olds=0;branches={}
    for p in rest:
        if cid(p).is_file():
            r=load(cid(p));need(r.get('result')=='SAFE' and r['head']==encode(p)and P(r['certificate']).is_file(),'broken record')
            olds+=1;continue
        gap=[q for q in fifths(p)if ident(q)not in have]
        if not gap:ready.append(p)
        else:
            branches[cell(p[2])]=len(gap)
            for q in gap:missing.setdefault(ident(q),q)
    print('finished',olds,'to replay',len(ready),'other branches',len(branches),'unique missing',len(missing),flush=True)
    if probe:return
    space()
    (BASE/'parents').mkdir(exist_ok=True)
    save(BASE/'account.json',dict(old=olds,ready=list(map(encode,ready)),gaps=branches,missing=list(map(encode,missing.values()))))
    def one(q):
        space()
        with Replay()as judge:rec=fold_checked(q,have,lengths,judge,BASE/'parents/proofs')
        need(rec['result']=='SAFE' and rec['head']==encode(q) and rec['verified_nodes']>0 and rec['through']==33,'invalid replay')
        save(cid(q),rec)
        print('PASS',rec['head'],rec['verified_nodes'],round(rec['replay_seconds'],1),flush=True)
    with ThreadPoolExecutor(jobs)as pool:list(pool.map(one,ready))
    print('checked total',olds+len(ready),flush=True)

def final(jobs,run):
    _,rest,fixed=plan()
    partitions={}
    for folder in D.glob('h9_checked_sealed*'):
        for r in rows(folder/'trials.jsonl'):
            h=parsed(r['head'])
            if h in fixed and r.get('result')=='SAFE' and r['through']==33 and r.get('verified_nodes',0)>0:
                partitions[h]=(r,folder/'proofs'/(r['sha256']+'.bin.gz'))
    for q in rest:
        if cid(q).is_file():
            r=load(cid(q));partitions[q]=(r,P(r['certificate']))
    print('parent records',len(partitions),'out of 118',flush=True)
    if not run:return
    need(len(partitions)==118,'missing parent. No global result.')
    checkparents(list(partitions))
    def check(q):
        rec,path=partitions[q]
        need(rec['head']==encode(q)and rec['through']==33 and rec['result']=='SAFE','wrong old record')
        with gzip.open(path,'rb')as z,Replay()as checker:
            first=z.readline(260)
            need(first.endswith(b'\n')and header(first)[:3]==(b'H35c',33,q),'unexpected prefix')
            sha=hashlib.sha256()
            def feed():
                sha.update(first);yield first
                while chunk:=z.read(1024**2):
                    sha.update(chunk);yield chunk
            result=checker.frames(len(first)+rec['body_bytes'],feed(),first.rstrip())
            need(sha.hexdigest()==rec['sha256'] and result[0]==rec['verified_nodes']>0,'record mismatch')
            print('REPLAYED',encode(q),result[0],flush=True)
            return dict(history=encode(q),end=33,sha256=sha.hexdigest(),verified_nodes=result[0],file=str(path))
    with ThreadPoolExecutor(jobs)as pool:records=list(pool.map(check,sorted(partitions)))
    answers=combine(records,'H9',33)
    report=dict(through=33,after='H8 H9',parts=records,answers=answers,verified_nodes=sum(x['verified_nodes']for x in records))
    need(len(answers)==223 and len(records)==118,'not a full strategy')
    save(BASE/'H9-B33-replayed.json',report)
    print('COMPLETE H8 H9 33',len(records),len(answers),report['verified_nodes'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['stage','stock','seal','status','verify'])
    p.add_argument('--jobs',type=int,default=2)
    a=p.parse_args()
    need(1<=a.jobs<=16,'bad job count')
    if a.action=='stage':stage()
    elif a.action=='stock':stock()
    elif a.action=='seal':seal(a.jobs)
    elif a.action=='status':seal(a.jobs,True);final(a.jobs,False)
    else:final(a.jobs,True)
