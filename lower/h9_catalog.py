"""Reusable read-only index of completed H9 runs. No cached item is a proof.
A changed result file rebuilds the index. Assemblies still read the original
payloads and replay the actual root bytes with the independent verifier.
SPDX-License-Identifier: GPL-3.0-only
"""
from array import array
from collections import defaultdict
from functools import lru_cache
import gzip,json
from pathlib import Path
from defense import need,parsed
from check import symmetry
from queue33 import rows
from forest import packed,orbit,reusable_reply

R=tuple((p%15-7)**2+(p//15-7)**2 for p in range(225))
TBL=tuple(bytes([symmetry(x,s)for x in range(225)]+list(range(225,256))) for s in range(8))

def exact(q):
    n=33-len(q)
    need(2<=n<=32 and n%2==0,'non-White position')
    black=bytes(q[::2]);white=bytes(q[1::2])
    return bytes([n//2])+min(bytes(sorted(black.translate(t)))+bytes(sorted(white.translate(t))) for t in TBL)

@lru_cache(300000)
def position(q):return exact(q)

def stamp(p):
    s=p.stat()
    return s.st_dev,s.st_ino,s.st_mtime_ns,s.st_size

def witness(r):
    return {k:r[k] for k in ('through','head','reply','result','certificate','sha256','body_bytes','verified_nodes') if k in r}

class Catalog:
    def __init__(self):
        self.files={}
        self.headers=[]
        self.buckets={}
        self.offsets={}
        self.matches={}
        self.builds=0

    def add_parts(self,q,f):
        if len(q)+1>25:return
        with gzip.open(f,'rb')as z:
            desc=json.loads(z.readline());start=z.tell()
        need(tuple(desc['q'])==q and desc['through']==33,'partial mismatch')
        slot=len(self.headers)
        self.headers.append((q,f))
        n,b,w=orbit(q)
        for name,(offset,size)in desc['parts'].items():
            x=int(name)
            if x<0:continue
            need(x<225 and x not in q and offset>=0 and size>0,'invalid partial geometry')
            shape=(n+1,b+R[x],w)
            bag=self.buckets.get(shape)
            if bag is None:
                bag=self.buckets[shape]=array('Q')
            bag.append(slot*256+x);bag.append(start+offset);bag.append(size)

    def load_file(self,p,roots):
        out=[]
        for r in rows(p/('roots.jsonl'if roots else'trials.jsonl')):
            if r.get('through')!=33 or not('result'in r and 'head'in r):continue
            h=parsed(r['head'])
            if len(h)<(6 if roots else 5):continue
            if roots and 'partial'in r:
                record=packed(p,r)
                out.append(('plan',record))
                self.add_parts(record[0],record[1])
            elif r['result']=='SAFE':
                if not roots:need(r.get('verified_nodes',0)>0 and Path(r['certificate']).is_file(),'missing proof')
                out.append(('safe',(h,witness(r))))
            elif not roots and len(h)%2:
                out.append(('cost',(r['result'],r.get('visits',0),p,h)))
        return out

    def lookup(self,h,k):
        # Distance only shortlists candidates. The full colored position key,
        # in the correct horizon, is required before returning a payload.
        shape=orbit(h)
        bag=self.buckets.get(shape)
        if bag is None:return None
        best=self.matches.get(k)
        for i in range(self.offsets.get(k,0),len(bag),3):
            size=bag[i+2]
            if best is not None and size>=best[0]:continue
            slot,b=divmod(bag[i],256);q,path=self.headers[slot];candidate=q+(b,)
            if exact(candidate)==k:
                if not reusable_reply(q,b,path,bag[i+1],size):continue
                best=(size,'fragment',candidate,(path,bag[i+1],size))
        self.offsets[k]=len(bag)
        if best is not None:self.matches[k]=best
        return best

    def snapshot(self,g,paths,history,goals):
        need(g.t==33 and not g.true and not g.plans,'expected a fresh defense forest')
        ordered=[]
        for roots,folders in ((True,paths),(False,history)):
            for p in folders:
                f=p/('roots.jsonl'if roots else'trials.jsonl')
                if not f.is_file()or roots and not(p/'summary.json').is_file():continue
                ordered.append((roots,p,f,stamp(f)))
        ids={f:s for _,_,f,s in ordered}
        if any(ids.get(f)!=a[0]for f,a in self.files.items()):self.__init__()
        targets=set(goals);offers=[]
        for roots,p,f,s in ordered:
            if f not in self.files:
                events=self.load_file(p,roots)
                need(s==stamp(f),'completed trial log changed during read')
                self.files[f]=(s,events)
            for kind,record in self.files[f][1]:
                if kind=='plan':
                    h,_,children=record
                    g.plans[g.k(h[:-1])].append(record)
                    targets.update(children)
                elif kind=='safe':
                    h,r=record
                    g.known(h if len(h)%2 else h[:-1],r);offers.append(record)
                    if not roots and len(h)%2==0:g.counts['even_choices']+=1
                else:g.costs[g.k(record[-1])].append(record)
        g.counts.update(saved=len(g.true),open_plans=len(self.headers))
        missed=set()
        for h in targets:
            if len(h)>25:continue
            k=g.k(h)
            if k in g.true or k in missed:continue
            item=self.lookup(h,k)
            if item is not None:g.true[k]=item
            else:missed.add(k)
        g.counts['fragments']=sum(v[1]=='fragment'for v in g.true.values())
        g.exchange(targets,offers)
        self.builds+=1
