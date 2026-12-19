"""Try one displaced White stone in a checked Black strategy.
All reuse is provisional. The original v75 verifier replays every new
tactical leaf. Joined attacks require every unoccupied White point.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse,gzip,json,sys,time
from collections import Counter
from pathlib import Path
from defense import parsed,encode,need,atomic,digest
from attack_proof import replay,SCHEMA
from harvest import legal
from join33 import colored,rebind
from check import cell,symmetry
from reference import FIVE_AT

TABLES=tuple(bytes(symmetry(p,t)for p in range(225))+bytes(31) for t in range(8))
def key(h):
    b,w=bytes(h[::2]),bytes(h[1::2])
    return (b'\0'+min(bytes(sorted(b.translate(v))+sorted(w.translate(v)))for v in TABLES)).hex()

def rotated(token,t,permutation=None):
    if not t and permutation is None:return token
    def point(x):
        if not 0<=x<225:return x
        p=symmetry(x,t)
        return p if permutation is None else permutation[p]
    data=[]
    for b,d,f,*tail in token['nodes']:
        seq=[point(b),d,point(f),*tail[:1]]
        for item in sorted((point(x),y)for x,y in zip(tail[1::2],tail[2::2])):seq.extend(item)
        data.append(seq)
    return dict(token,b=point(token['b']),nodes=data)

def reachable(nodes,root):
    keep={}
    def include(q):
        k=key(q)
        if k in keep:return
        r=keep[k]=nodes[k]
        if 'token' in r:return
        h=parsed(r['head'])+(r['black'],)
        for w in range(225):
            if w not in h:include(h+(w,))
    include(root)
    return keep

def walk(src,root,to,end,budget,api,siblings=0,rescue=0,*,permutation=None):
    need(src['format']==SCHEMA and legal(root) and legal(to) and encode(root)in src['targets'],'unsupported root')
    if permutation is None:
        need(4<=len(root)==len(to)<end and len(root)%2==0 and end%2 and
             root[:-1]==to[:-1],'expected a change to the last White stone')
    else:
        need(len(root)%2==0 and len(root)==len(to)<end and end%2 and
             sorted(permutation)==list(range(225)) and
             colored(tuple(permutation[p]for p in root))==colored(to),'not the projected root')
        inverse=[0]*225
        for i,p in enumerate(permutation):inverse[p]=i
    seen={};index={};rows={};missing=[];stats=Counter();old=root[-1];new=to[-1]
    pool={}
    def visit(q,h):
        sig=key(h)
        if sig in seen:return seen[sig]
        r=src['nodes'][key(q)]
        head=parsed(r['head'])
        inv=0 if head==q or colored(head)==colored(q) else rebind(head,q)
        source_move=symmetry(r['black'],inv)
        attack=source_move if permutation is None else permutation[source_move]
        bound=min(19,end-len(h))
        need(bound>=1 and bound%2,'bad limit')
        record=dict(head=encode(h),black=attack)
        ok=False
        if 'token' in r and attack not in h:
            # Retain the entire proposed strategy, rebind the public prefix,
            # and validate its moves and branches on the new board.
            token=dict(rotated(r['token'],inv,permutation),p=bytes(h).hex());token['sha256']=api._digest(token)
            try:info=api.verify(bytes(h),token,bound,attack)
            except ValueError:stats['rejected']+=1
            else:
                stats['carried']+=1;record['token']=token;ok=True
        if not ok and 'token' not in r and attack not in h and bound>=3 and legal(h+(attack,)):
            stats['joins']+=1
            u=q+(source_move,);v=h+(attack,)
            need(source_move not in q,'invalid source attack')
            whites=sum(1<<x for x in h[1::2])
            pending=[]
            for w in range(225):
                if w in v:continue
                x=(new if w==old else w)if permutation is None else inverse[w]
                need(x not in u,'bad permutation')
                if any((whites|1<<w)&s==s for s,_ in FIVE_AT[w]):
                    pending.append(w);stats['white_wins']+=1
                elif not visit(u+(x,),v+(w,)):pending.append(w)
            rows[v]=pending
            if not pending:ok=True;stats['complete']+=1
        candidates=pool.setdefault(h[:-1],{}) if siblings else {}
        if not ok and len(h)>len(root):
            for tok in list(candidates.values())[::-1]:
                if tok['b']in h:continue
                token=dict(tok,p=bytes(h).hex());token['sha256']=api._digest(token)
                try:api.verify(bytes(h),token,bound,token['b'])
                except ValueError:continue
                record.update(black=token['b'],token=token)
                stats['siblings']+=1;ok=True;break
        limit=rescue if 'token'not in r else budget
        if not ok and limit and len(h)>len(root):
            try:z=api.search(bytes(h),bound,limit)
            except ValueError as exc:
                if 'out-of-area' not in str(exc):raise
                z={'status':'UNKNOWN'}
            if z['status']=='WIN':
                record.update(black=z['b'],token=z['token'])
                ok=True;stats['repaired']+=1
        if ok:
            index[sig]=record
            if siblings and 'token' in record:
                token=record['token'];k=(token['b'],token['d'])
                candidates[k]=token
                if len(candidates)>siblings:del candidates[next(iter(candidates))]
        elif h+(attack,)not in rows:missing.append(encode(h))
        seen[sig]=ok
        return ok
    complete=visit(root,to)
    stats['missing']=len(missing);stats['states']=len(seen)
    return complete,index,rows,missing,dict(stats)

def export(folder,end,index,rows):
    # Only directly verified tactical leaves go into the exchange. Internal
    # branches are deliberately left open for attack_graph.seal to rebuild.
    data=[]
    for q in sorted(rows,key=len):
        branches=[]
        for w in range(225):
            if w in q:continue
            h=q+(w,);node=index.get(key(h))
            if not node or not node.get('token') or parsed(node['head'])!=h:continue
            token=node['token'];tag=digest(bytes((end,))+bytes(h))
            atomic(folder/'proofs'/(tag+'.json.gz'),gzip.compress(json.dumps(token,separators=(',',':')).encode(),mtime=0))
            branches.append(dict(white=cell(w),black=cell(token['b']),length=token['d'],key=tag))
        data.append(dict(head=encode(q),through=end,branches=branches))
    atomic(folder/'trials.jsonl',''.join(json.dumps(r,separators=(',',':'))+'\n'for r in data).encode())

def main(a):
    sys.path.insert(0,str(a.engine.resolve()))
    from kill import api
    s=json.loads(gzip.decompress(a.src.read_bytes()));q=parsed(s['targets'][0])
    for w in parsed(a.moves):
        t=time.perf_counter();target=q[:-1]+(w,);dest=a.out/cell(w)
        dest.mkdir(parents=True,exist_ok=False)
        ok,idx,rs,gaps,stats=walk(s,q,target,a.end,a.budget,api,a.siblings,a.rescue)
        facts=dict(target=encode(target),solved=ok,rows=len(rs),**stats)
        facts['root_open']=[cell(x)for h,z in rs.items()if len(h)==len(target)+1 for x in z]
        facts['seconds']=round(time.perf_counter()-t,2)
        print(facts,flush=True)
        atomic(dest/'gaps.txt',''.join(x+'\n'for x in gaps).encode())
        atomic(dest/'open.jsonl',''.join(json.dumps(dict(head=encode(h),open=[cell(x)for x in z]))+'\n'for h,z in rs.items()if z).encode())
        if ok:
            obj=dict(format=SCHEMA,targets=[encode(target)],nodes=reachable(idx,target))
            report=replay(obj,a.end,a.engine,[target])
            raw=gzip.compress(json.dumps(obj,sort_keys=True,separators=(',',':')).encode(),mtime=0)
            atomic(dest/'counter.json.gz',raw);facts.update(replay=report,sha256=digest(raw))
            print('PASS',encode(target),facts['sha256'],report,flush=True)
        if a.exchange:export(dest,a.end,idx,rs)
        atomic(dest/'summary.json',json.dumps(facts).encode())
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('src',type=Path);p.add_argument('out',type=Path);p.add_argument('moves')
    p.add_argument('--end',type=int,choices=[29,31,33],default=31)
    p.add_argument('--budget',type=int,default=0)
    p.add_argument('--siblings',type=int,default=0)
    p.add_argument('--rescue',type=int,default=0)
    p.add_argument('--exchange',action='store_true')
    p.add_argument('--engine',type=Path,default=Path('build/upper/v75'))
    main(p.parse_args())
