"""Package or independently verify Black counterexamples. No negative cache or book needed.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
import argparse,json,sys,gzip
from defense import need,atomic,digest,parsed,encode
from harvest import legal
from check import cell
from bank import canonical
from queue33 import rows

SCHEMA='h8-h9-bounded-counterexample-1'
def tag(q):return canonical(q,0).hex()
def pack(graph,folders,targets,*,force=None):
    index={tag(parsed(r['head'])):r for r in rows(graph/'index.jsonl')}
    if force is not None:
        # Pin the requested move in the target's own frame. A graph may
        # carry several wins but retain only its shortest one in the index.
        need(len(targets)==1 and legal(targets[0]+(force,)),'expected one nonterminal Black join')
        index[tag(targets[0])]=dict(head=encode(targets[0]),attack=cell(force),token=None)
    nodes={}
    def one(q):
        k=tag(q)
        if k in nodes:return
        r=index[k];h=parsed(r['head']);b,=parsed(r['attack'])
        entry=nodes[k]=dict(head=encode(h),black=b)
        if r['token']:
            name=r['token']+'.json.gz'
            for folder in folders:
                saved=folder/'proofs'/name
                if not saved.is_file():continue
                token=json.loads(gzip.decompress(saved.read_bytes()))
                if (token['p'],token['b'],token['d'])==(bytes(h).hex(),b,r['through']-len(h)):
                    entry['token']=token
                    break
            else:raise ValueError(('no matching strategy',name))
        else:
            for w in range(225):
                if w not in h and w!=b:one(h+(b,w))
    for q in targets:one(q)
    return dict(format=SCHEMA,targets=[encode(q)for q in targets],nodes=nodes)
def replay(data,limit,engine,expect):
    sys.path.insert(0,str(engine.resolve()))
    from kill import api
    need(set(data)=={'targets','nodes','format'}and data['format']==SCHEMA,'bad schema')
    roots=[parsed(q) for q in data['targets']]
    need(roots and roots==expect and len(set(roots))==len(roots),'check the exact targets')
    nodes=data['nodes'];known={};stats=dict(leaves=0,joins=0,white=0,checks=0)
    def visit(q):
        need(len(q)%2==0 and len(q)<limit and legal(q),'illegal target')
        k=tag(q)
        if k in known:return known[k]
        r=nodes[k];h=parsed(r['head'])
        need(len(h)==len(q) and tag(h)==k and legal(h),'bad color sets or transform')
        b=r['black'];need(type(b)is int and 0<=b<225 and b not in h,'bad attack')
        if 'token' in r:
            # All leaf proofs are verified on their actual, legally played
            # histories. Equality of D4-normalized black and white sets
            # carries the resulting bound across order and orientation.
            info=api.verify(bytes(h),r['token'],min(19,limit-len(h)),b)
            need(info['b']==b and info['d']>0 and info['d']%2==1,'token attack mismatch')
            depth=len(h)+info['d'];stats['leaves']+=1;stats['checks']+=info['nodes']
        else:
            need(set(r)=={'head','black'}and legal(h+(b,)),'illegal or already terminal join')
            replies=[w for w in range(225)if w not in h and w!=b]
            stats['joins']+=1;stats['white']+=len(replies)
            depth=max(visit(h+(b,w))for w in replies)
        need(depth<=limit,'too late')
        known[k]=depth;return depth
    bounds=[visit(q)for q in roots]
    need(len(known)==len(nodes),'unused records')
    return dict(**stats,states=len(nodes),bounds=dict(zip((encode(q)for q in roots),bounds)))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('proof',type=Path);p.add_argument('targets',type=Path)
    p.add_argument('--pack',type=Path);p.add_argument('--from-sets',type=Path,nargs='+')
    p.add_argument('--engine',type=Path,default=Path('build/upper/v75'))
    p.add_argument('--force',help='package one specific nonterminal first attack')
    p.add_argument('--through',type=int,choices=(27,29,31,33),default=29)
    a=p.parse_args()
    targets=[parsed(l)for l in a.targets.read_text().splitlines()if l]
    force=None
    if a.force:
        need(bool(a.pack),'force only during packaging')
        force,=parsed(a.force)
    if a.pack:
        obj=pack(a.pack,a.from_sets,targets,force=force)
        raw=gzip.compress(json.dumps(obj,sort_keys=True,separators=(',',':')).encode(),mtime=0)
    else:raw=a.proof.read_bytes()
    info=replay(json.loads(gzip.decompress(raw)),a.through,a.engine,targets)
    if a.pack:atomic(a.proof,raw)
    print('PASS',digest(raw),info)
