"""Build a lower-search rejection table from checked, bounded Black attacks.
A White-to-move board requires ALL empty squares, and a Black-to-move board
needs one legal verified win. Do not consume a status label as evidence.
Only the independent survival replay certifies a White defense.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
from functools import lru_cache
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import json,sys,gzip,argparse
from defense import parsed,encode,digest,need,atomic
from queue33 import rows
from harvest import legal
from bank import canonical
from attack_keys import children,address
from check import cell,symmetry
from join33 import rebind,img,colored
from attack_check import init

@lru_cache(300000)
def key(q):return address(q)
def replay(it):
    from kill import api
    folder,r=it
    q=parsed(r['head']);t=r['through']
    need(len(q)%2==1 and legal(q) and t in(29,31,33),'wrong white turn')
    known=[];seen=set()
    for rec in r['branches']:
        if not rec.get('key'):continue
        w,=parsed(rec['white'])
        need(w not in q and w not in seen,'bad or repeated reply');seen.add(w)
        h=q+(w,);tag=digest(bytes([t])+bytes(h))
        need(rec['key']==tag,'wrong proof address')
        proof=json.loads(gzip.decompress((folder/'proofs'/(tag+'.json.gz')).read_bytes()))
        sig=api.verify(bytes(h),proof,min(19,t-len(h)))
        need(cell(sig['b'])==rec['black'] and sig['d']==rec['length'],'changed checked result')
        need(legal(h) and sig['d']%2 and sig['d']<=t-len(h),'bad terminal or bound')
        known.append((h,len(h)+sig['d'],sig['b'],tag))
    return q,known

class Graph:
    def __init__(self):
        self.nodes={};self.parents=defaultdict(set);self.open={};self.complete={};self.fused=0
    def install(self,h,t,b,source):
        k=key(h)
        if k not in self.nodes or self.nodes[k][0]>t:self.nodes[k]=(t,h,b,source)
    def add(self,q,known):
        need(legal(q)and len(q)%2,'bad parent')
        self.parents[len(q)].add(q)
        for h,t,b,tag in known:
            need(h[:-1]==q and len(h)%2==0 and t>len(h) and t%2,'bad child')
            self.install(h,t,b,tag)
    @staticmethod
    @lru_cache(maxsize=300000)
    def predecessors(q):
        # A completed White-to-move node depends only on the colored board.
        # A different Black stone may have been played last. A legal history
        # is mandatory, including that last Black move. Preserve H8.
        choices=[]
        for i in range(2,len(q)-1,2):
            p=list(q);p[i],p[-1]=p[-1],p[i]
            h=tuple(p)
            if legal(h):choices.append((h[:-1],h[-1]))
        return tuple(choices)
    def seal(self):
        # Rebuild the frontier when additional attacks have arrived.
        # Keeping the old missing list would schedule a solved node again.
        self.open.clear();self.complete.clear();self.fused=0;self.extra=set()
        # From deeper nodes to shallower ones, with re-use between orders.
        for n in sorted(self.parents,reverse=True):
            for q in sorted(self.parents[n]):
                missing=[];worst=0;child_key=children(q)
                for w in range(225):
                    if w in q:continue
                    h=q+(w,);k=child_key(w)
                    if k not in self.nodes:missing.append(w);continue
                    t,src,b,tag=self.nodes[k]
                    if src!=h:
                        orient=rebind(src,h)
                        need(colored(img(src,orient))==colored(h)and symmetry(b,orient)not in h,'bad transform')
                        self.fused+=1
                    worst=max(worst,t)
                if missing:self.open[q]=missing
                else:
                    need(worst>len(q)and worst<=33,'bad assembled depth')
                    self.complete[q]=worst
                    self.install(q[:-1],worst,q[-1],None)
                    for h,b in self.predecessors(q):
                        self.install(h,worst,b,None)
                        self.extra.add(key(h))
    def masks(self,cap=64):
        # The k column counts remaining Black turns AFTER the proposed White
        # reply. A win due at 31 must not remove that reply in a 29-ply job.
        visited=set()
        for q in sorted((*self.open,*self.complete)):
            address=key(q)
            if address in visited:continue
            visited.add(address)
            pool=[w for w in range(225)if w not in q]
            if len(self.open.get(q,()))>cap:continue
            child_key=children(q)
            deadline={w:self.nodes.get(child_key(w),(999,))[0]for w in pool}
            for t in sorted(set(deadline.values())):
                if t>33:continue
                open_moves=[w for w in pool if deadline[w]>t]
                if len(open_moves)>cap:continue
                yield ((t-len(q))//2,len(q),*q,*open_moves)
    def write_masks(self,dest,cap=64):
        atomic(dest,("".join(" ".join(map(str,row))+"\n" for row in self.masks(cap))).encode())
    def emit(self,dest):
        pairs=sorted(self.nodes.values(),key=lambda x:(len(x[1]),x[1]))
        # Count remaining black plays. White certificates never depend on these files.
        lines=[' '.join(map(str,((t-len(q)+1)//2,b,*q)))for t,q,b,_ in pairs]
        states=[dict(head=encode(q),through=t,attack=cell(b),token=tag)for t,q,b,tag in pairs]
        self.write_masks(dest/'survivors.txt')
        atomic(dest/'losses.txt',''.join(l+'\n'for l in lines).encode())
        atomic(dest/'index.jsonl',''.join(json.dumps(r,separators=(',',':'))+'\n'for r in states).encode())
        summary=dict(unique=len(pairs),white_positions=sum(map(len,self.parents.values())),
            rebound=self.fused,alternate_last=len(self.extra),full={encode(q):t for q,t in self.complete.items()},
            open={encode(q):[cell(w)for w in moves]for q,moves in self.open.items()})
        atomic(dest/'graph.json',(json.dumps(summary,separators=(',',':'))+'\n').encode())
        return summary
def bounded_replays(pool,items):
    # Keep one bounded group in flight. A single opening can include more
    # than 50 million checks. Shard its White choices but keep input order.
    for start in range(0,len(items),192):
        work=[];groups=[]
        for folder,row in items[start:start+192]:
            before=len(work)
            branches=row['branches'];depth=len(row['head'].split())
            if depth<=7 and len(branches)>32 and (folder/'cost.jsonl').is_file():
                step=6 if depth==5 else 32
                moves=[parsed(r['white']) for r in branches if r.get('key')]
                need(len(set(moves))==len(moves),'repeated White reply across batches')
                for i in range(0,len(branches),step):
                    work.append((folder,dict(row,branches=branches[i:i+step])))
            else:work.append((folder,row))
            groups.append(len(work)-before)
        results=iter(pool.map(replay,work))
        for count in groups:
            q,wins=next(results)
            for _ in range(1,count):
                other,more=next(results);need(q==other,'wrong group')
                wins.extend(more)
            yield q,wins
def audit(a):
    work=[(p,r)for p in a.inputs for r in rows(p/'trials.jsonl')]
    need(work and all((p/'trials.jsonl').is_file() for p in a.inputs),'missing inputs')
    g=Graph()
    with ProcessPoolExecutor(max_workers=a.jobs,initializer=init,initargs=(a.engine,))as p:
        for q,known in bounded_replays(p,work):g.add(q,known)
    g.seal()
    stats=g.emit(a.out)
    print('certified attacks',stats['unique'],'boards',stats['white_positions'],'rebind',stats['rebound'],'full',len(g.complete))
    for q,t in g.complete.items():print('ALL',len(q),encode(q),t,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('inputs',nargs='+',type=Path)
    p.add_argument('--jobs',type=int,default=6)
    p.add_argument('--engine',type=Path,default=Path('build/upper/v75'))
    audit(p.parse_args())
