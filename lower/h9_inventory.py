"""Local H8 H9 through-33 inventory. A parent is green only after an independent replay.
Partial fragments, archived cloud counts, and Rapfi hints cannot certify a move.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse, json, time, gzip
from pathlib import Path
from collections import Counter
from functools import lru_cache
from defense import Replay,accept,atomic,cell,digest,encode,header,need,parsed
from restore_h9 import wishes
from queue33 import ident,rows
from cascade33 import mappings,match
from join_defense import fold
from share_moves import ordered_even, key
from harvest import legal

D=Path('build/short33')
BASE='restoredH9 h9others1 h9others2 mainBackI8 mainBackOthers fixed6h9 bh2 black5h'.split()
@lru_cache(None)
def inputs():
    raw=json.loads((D/'h9-by-third.json').read_bytes())
    parents,keys=wishes(raw)
    old={ident(parsed(s))for x in raw['items']for s in x['owners']}
    return parents,keys,old,mappings(v[0]for v in keys.values())
@lru_cache(24000)
def exchanged(h):
    return list(match(inputs()[3],h))

def source_paths(extra=()):
    files=[D/t for t in BASE]
    files+=sorted(D.glob('h9_checked_*'))
    files.extend(extra)
    return list(dict.fromkeys(files))

def proof_sources(extra=()):
    for d in source_paths(extra):
        f=d/'trials.jsonl'
        if not f.is_file():continue
        for r in rows(f):
            if r.get('through')!=33 or r.get('result')!='SAFE' or r.get('verified_nodes',0)<1:continue
            h=parsed(r['head'])
            if len(h)==5:h+=parsed(r['reply'])
            if len(h) not in (4,6):continue
            need(h[:2]==(112,97)and legal(h),'unrelated proof data '+str(f))
            sha=r['sha256'];need(len(sha)==64 and set(sha)<=set('0123456789abcdef'),'bad hash')
            path=d/'proofs'/(sha+'.bin.gz')
            if not path.is_file():continue
            yield h,(r['verified_nodes'],h,path,sha)

def inventory(extra=()):
    parents,keys,old,_=inputs()
    have={};done=set()
    for h,item in proof_sources(extra):
        if len(h)==4:
            if h in parents:done.add(h)
            continue
        for q,w in exchanged(h):
            k=ident(q)
            want=(item[0],q+(w,)!=h)
            if k not in have or want<have[k][0]:have[k]=(want,q+(w,),item)
    missing={k for k in keys if k not in have}
    union=set();details=[];revised={}
    for q in parents:
        sub={q+(p,):ident(q+(p,))for p in range(225) if p not in q}
        need(len(sub)==221,'bad total')
        todo=[h for h,k in sub.items() if k in missing]
        if cell(q[2])!='I9':union.update(map(ident,todo))
        else:revised[cell(q[3])]=set(map(ident,todo))
        details.append(dict(prefix=encode(q),third=cell(q[2]),white=cell(q[3]),left=len(todo),
              pending=[cell(h[-1]) for h in todo],old=[cell(h[-1]) for h in todo if ident(h) in old],
              verified=q in done))
    details.sort(key=lambda r:(not r['verified'],r['left'],r['third']))
    # A single White fourth must cover every legal Black fifth. Never
    # merge the two alternatives to manufacture coverage.
    choice=min(revised,key=lambda w:(len(revised[w]),w!='G7'))
    base=union&old;restore=union-old;extra=revised[choice]-union
    return dict(groups=details,unique=len(union),recovery=len(restore),frontier=len(base),
                variant=choice,new_open=len(extra),after_restore=len(extra|base),total_open=len(union|revised[choice]),
                parents=len({r['third']for r in details if r['verified']}),stamp=int(time.time())),have

def seal(name,extra=(),check_all=False):
    from join_defense import child
    out=D/('h9_checked_'+name)
    view,have=inventory(extra)
    ready=[parsed(r['prefix'])for r in view['groups']if not r['left']and not r['verified']]
    if not ready and not check_all:return
    out.mkdir(exist_ok=False)
    with Replay()as judge,(out/'trials.jsonl').open('x',buffering=1)as log:
        if not check_all:
            from h9_fold_stream import fold_checked
            lengths={r['sha256']:r['body_bytes'] for p in source_paths(extra)
                     for r in rows(p/'trials.jsonl') if 'sha256' in r and 'body_bytes' in r}
            for q in ready:
                r=fold_checked(q,have,lengths,judge,out/'proofs')
                need(r['result']=='SAFE'and r['verified_nodes']>0 and r['head']==encode(q),'parent incomplete')
                print(json.dumps(r),file=log)
                print('PASS',r['head'],r['verified_nodes'],flush=True)
            atomic(out/'summary.json',json.dumps(dict(folded=list(map(encode,ready)),proofs=len(have),streamed=True)).encode())
            return
        evidence={}
        for k,(price,h,item)in have.items():
            if h!=item[1] or check_all:
                data=ordered_even(child(item,33),h,33)
                r=dict(head=encode(h[:-1]),reply=cell(h[-1]),through=33,sha256=digest(data),
                       source_sha256=item[3],origin=encode(item[1]))
                accept(r,data,judge,h[:-1],out/'proofs')
                need(r['result']=='SAFE' and r['verified_nodes']>0,'exchange not replayed')
                print(json.dumps(r),file=log)
                item=(r['verified_nodes'],h,Path(r['certificate']),r['sha256'])
            evidence[key(h[:-1],33)]=item
        for q in ready:
            r=fold(q,33,{},judge,out/'proofs',None,evidence)
            need(r['result']=='SAFE'and r['verified_nodes']>0 and r['head']==encode(q),'parent incomplete')
            print(json.dumps(r),file=log)
            print('PASS',r['head'],r['verified_nodes'],flush=True)
    atomic(out/'summary.json',json.dumps(dict(folded=list(map(encode,ready)),proofs=len(evidence))).encode())

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--add',nargs='+',type=Path,default=[])
    p.add_argument('--seal')
    p.add_argument('--check-all',action='store_true')
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.seal:seal(a.seal,a.add,a.check_all)
    view,have=inventory(a.add)
    if a.output:atomic(a.output,json.dumps(view).encode())
    for r in view['groups']:print(r['prefix'],r['left'],r['old'],r['verified'])
    print({k:v for k,v in view.items()if k!='groups'},'covered',len(have))
