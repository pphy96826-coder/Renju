"""Recover tactical attacks from the compressed, pinned Black book.
Only a fresh v75 replay can emit a tactical leaf. A long or failed
book record remains unresolved and never supplies a defense proof.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
import sys,argparse,json,struct,gzip,time
from collections import Counter
from functools import lru_cache
from defense import parsed,need,digest,encode,atomic
from harvest import legal
from check import cell
from reference import completions

SHA='7aef3961c6ca905d6714dfaadeda24ea084dd4f7342132c646b97dbd27bee3da'
class Book:
    def __init__(self,path):
        raw=Path(path).read_bytes()
        need(digest(raw)==SHA and raw[:8]==b'H8MATCH1','changed book')
        packed=memoryview(raw)
        n,size=struct.unpack_from('<II',packed,8)
        self.first=packed[16:241]
        self.table=packed[241:241+225**2*4]
        at=241+225**2*4
        self.off=packed[at:at+4*n]
        self.data=packed[-size:]
    @lru_cache(100000)
    def node(self,i):
        need(i!=0,'implicit response')
        start=struct.unpack_from('<I',self.off,4*i)[0]
        b,d,m,base=struct.unpack_from('<BBBI',self.data,start)
        return b,d,base,dict(struct.iter_unpack('<BI',self.data[start+7:start+7+5*m]))
    def path(self,q):
        need(len(q)>=4 and legal(q) and self.first[q[1]]==q[2],'expected book orientation')
        i=struct.unpack_from('<I',self.table,4*(q[1]*225+q[3]))[0]
        for k in range(4,len(q),2):
            b,d,base,e=self.node(i)
            need(q[k]==b and d>1,'off book')
            if len(q)>k+1:i=e.get(q[k+1],base)
        return i
    @lru_cache(100000)
    def work(self,i):
        b,d,base,e=self.node(i)
        if d>19:return 10**12
        visits=1
        # Bound traversal cost including pass. Discard only from this
        # optional conversion, never from the attacker's obligations.
        if base:visits+=(226-len(e))*self.work(base)
        for j in e.values():
            if not j:return 10**12
            visits+=self.work(j)
            if visits>=10**12:return 10**12
        return visits
    def candidate(self,i,h,api):
        order={};data=[]
        def add(i):
            if i in order:return order[i]
            b,d,base,e=self.node(i)
            if base:
                row=[b,d,-3,add(base)]
                for w,j in sorted(e.items()):row.extend((w,add(j)))
            elif len(e)==1:
                w,j=next(iter(e.items()));row=[b,d,w,add(j)]
            elif not e and d in (1,3):row=[b,d,-2 if d==1 else -1]
            else:raise ValueError('no compact forced form')
            data.append(row);order[i]=len(data)-1
            return order[i]
        if not i:
            # A default index of zero encodes an unlisted non-block.
            # Reconstruct an actual exact five, then require v75 validation.
            ends=completions(sum(1<<x for x in h[::2]),sum(1<<x for x in h[1::2]))
            need(ends,'no legal one-ply finish')
            data.append([(ends&-ends).bit_length()-1,1,-2])
        else:add(i)
        b,d=data[-1][:2]
        t=dict(format=api.FORMAT,p=bytes(h).hex(),b=b,d=d,nodes=data)
        t['sha256']=api._digest(t)
        return t

def one(book,q,end,api,maxwork,dest,only=None):
    need(len(q)%2==1 and 5<=len(q)<end,'expected odd prefix')
    top=book.path(q);b,d,base,e=book.node(top)
    starts=time.perf_counter();out=[];stats=Counter();states=[]
    for w in range(225):
        if w in q or (only is not None and w not in only):continue
        h=q+(w,);i=e.get(w,base);limit=min(19,end-len(h))
        depth=book.node(i)[1] if i else 1
        why='late' if depth>end-len(h) else 'long' if depth>19 else 'try'
        result=None
        if why=='try':
            if i and book.work(i)>maxwork:why='cost'
            else:
                try:
                    token=book.candidate(i,h,api)
                    result=api.verify(bytes(h),token,limit)
                except ValueError:why='rejected'
                else:
                    why='replayed';stats['checks']+=result['nodes']
                    need(legal(h),'terminal continuation')
                    key=digest(bytes([end])+bytes(h))
                    if dest is not None:
                        data=gzip.compress(json.dumps(token,separators=(',',':')).encode(),mtime=0)
                        atomic(dest/'proofs'/(key+'.json.gz'),data)
                    out.append(dict(white=cell(w),black=cell(result['b']),length=result['d'],key=key))
        states.append([cell(w),depth+len(h),why,i,book.work(i)if i and depth<=19 else None])
        stats[why]+=1
    report=dict(head=encode(q),through=end,branches=out,open=[r[0]for r in states if r[2]!='replayed'],
        tested=len(states),refuted=len(out),full=len(out)==225-len(q))
    return report,dict(head=encode(q),entries=states,totals=dict(stats),elapsed=round(time.perf_counter()-starts,3))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('inputs',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--end',type=int,choices=[29,31,33],default=31)
    p.add_argument('--book',type=Path,default=Path('build/upper-index.bin'))
    p.add_argument('--engine',type=Path,default=Path('build/upper/v75'))
    p.add_argument('--retry',type=Path,nargs='+',help='only retry deferred or implicit entries')
    p.add_argument('--only');p.add_argument('--maxwork',type=int,default=400000)
    a=p.parse_args();sys.path.insert(0,str(a.engine.resolve()))
    from kill import api
    book=Book(a.book);a.out.mkdir(exist_ok=False,parents=True)
    retry={}
    if a.retry:
        need(not a.only,'select one filter')
        for old in a.retry:
            for item in (old/'cost.jsonl').read_text().splitlines():
                m=json.loads(item)
                retry[m['head']]=tuple(parsed(x[0])[0]for x in m['entries']if x[2]in('cost','implicit'))
    with (a.out/'trials.jsonl').open('x')as res,(a.out/'cost.jsonl').open('x')as detail:
        for line in a.inputs.read_text().splitlines():
            if not line.strip():continue
            only=retry.get(line,()) if a.retry else parsed(a.only)if a.only else None
            if only==():continue
            r,m=one(book,parsed(line),a.end,api,a.maxwork,a.out,only)
            print(r['head'],m['totals'],m['elapsed'],flush=True)
            for f,v in ((res,r),(detail,m)):print(json.dumps(v,separators=(',',':')),file=f,flush=True)
