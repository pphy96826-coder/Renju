"""Concurrent reuse for equivalent White decisions; only real complete continuations.
All returned bytes must be accepted by the caller's independent replay.
SPDX-License-Identifier: GPL-3.0-only
"""
import gzip,threading
from collections import OrderedDict
from concurrent.futures import Future
from pathlib import Path
from bank import canonical
from join33 import rebind,img
from check import symmetry,cell
from defense import parsed,encode,raw,need,header,digest

def key(q,t):
    need(len(q)%2 and t%2 and 2<=t-len(q)<=32,'real White decision expected')
    return canonical(q,(t-len(q))//2)

def transfer(data,q,t):
    """Rewrite the prefix and compose the orientation at the Black-to-move root."""
    version,end,source,body=header(data)
    need(version==b'H35c' and end==t and len(q)==len(source)-1 and q[0]==112,'foreign witness')
    moved=source[:-1]
    need(key(moved,t)==key(q,t),'different position')
    if moved==tuple(q):return data
    s=rebind(q,moved)
    w=next(m for m in range(225) if symmetry(m,s)==source[-1])
    need(w not in q,'bad transform')
    return raw(t,tuple(q)+(w,),orient(body,s,(t-len(q))//2))

def ordered_even(data,h,t):
    # The last White stone can differ between two equal even positions.
    # Require equality AFTER that move. The caller must replay on h.
    version,end,source,body=header(data)
    need(version==b'H35c'and end==t and len(h)==len(source)and
         len(h)%2==0 and h[0]==112 and len(set(h))==len(h),'wrong even history')
    need(canonical(source,0)==canonical(h,0),'colors or placement changed')
    return raw(t,h,orient(body,rebind(h,source),(t-len(h)+1)//2))

def orient(body,s,k):
    # Terminal payloads (two White completions, for example) consume
    # zero bytes in the replay grammar. Only orient an actual continuation.
    if s and body:
        need(k>=4,'too close to leaf for symmetry tag')
        if body[:1]==b'\xfa':
            need(len(body)>=2 and body[1]<8,'invalid rotation tag')
            rot=body[1];body=body[2:]
            s=next(v for v in range(8) if symmetry(1,v)==symmetry(symmetry(1,s),rot))
        if s:body=bytes((250,s))+body
    return body

def copy_reply(d,q,t):
    out=transfer(d,q,t);v,e,h,body=header(out)
    rec=dict(head=encode(q),reply=cell(h[-1]),through=t,sha256=digest(out),body_bytes=len(body),
             visits=0,cpu=0.0,wall=0.0,shared_from=encode(header(d)[2][:-1]),result='CANDIDATE',
             obstacle='-',hits=0,symmetry=0,bank=0,reuse_bytes=len(body),deferred=0,
             alternate=0,near=0,one=0,fork=0,pair=0)
    return rec,out

class Decisions:
    """Group races on an identical board. Failure never suppresses a retry."""
    def __init__(self,t,capacity=128<<20):
        self.t=t;self.limit=capacity;self.bytes=0;self.hits=0;self.waits=0
        self.cache=OrderedDict();self.busy={};self.lock=threading.Lock()
    def get(self,q,fn):
        if self.limit<=0 or self.t-len(q)<8:return fn()
        k=key(q,self.t)
        while True:
            src=None
            with self.lock:
                if k in self.cache:
                    self.cache.move_to_end(k)
                    src=self.cache[k]
                elif k in self.busy:
                    self.waits+=1;waiter=self.busy[k]
                else:
                    self.busy[k]=Future()
                    break
            if src is None:src=waiter.result()
            if src is not None:
                r,data=copy_reply(src,q,self.t)
                with self.lock:self.hits+=1
                return r,data
        accepted=None
        try:
            r,data=fn()
            if data is not None and r.get('result') in ('CANDIDATE','SAFE'):
                tag,end,h,_=header(data)
                if tag==b'H35c' and end==self.t and h[:-1]==q:accepted=data
            return r,data
        finally:
            with self.lock:
                if accepted is not None and len(accepted)<=self.limit:
                    while self.bytes+len(accepted)>self.limit:
                        _,drop=self.cache.popitem(last=False);self.bytes-=len(drop)
                    self.cache[k]=accepted;self.bytes+=len(accepted)
                self.busy.pop(k).set_result(accepted)

def exact_history(q,record,t):
    data=gzip.decompress(Path(record['certificate']).read_bytes())
    need(header(data)[2][:-1]==parsed(record['head'])and record.get('verified_nodes',0)>0
         and digest(data)==record['sha256']and record['through']==t,'historical witness mismatch')
    return copy_reply(data,q,t)
