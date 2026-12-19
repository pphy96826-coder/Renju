"""Join complete H8 H9 Black-fifth defenses in one replay, without a raw spool.

The first pass reads only the prefix of each saved gzip member. During the
second pass the original SHA-256 and body size must match and the complete,
transformed parent must pass the independent checker before publication.
SPDX-License-Identifier: GPL-3.0-only
"""
from dataclasses import dataclass
from pathlib import Path
import gzip, hashlib
from defense import accept_blocks, encode, header, need
from join_defense import plan as make_plan
from queue33 import ident
from share_moves import ordered_even, transfer
from split import plan as decode_plan
from reference import judge, OK, FIVE

@dataclass(frozen=True)
class Component:
    path: Path
    sha: str
    count: int
    skip: int
    first: bytes

    def blocks(self):
        h=hashlib.sha256()
        with gzip.open(self.path,'rb') as z:
            prefix=z.read(self.skip)
            need(len(prefix)==self.skip,'truncated child header')
            h.update(prefix)
            yield self.first
            seen=self.skip
            for block in iter(lambda:z.read(524288),b''):
                seen+=len(block)
                need(seen<=self.count,'oversized child')
                h.update(block)
                yield block
        need(seen==self.count and h.hexdigest()==self.sha,'wrong child length or digest')

    @property
    def size(self):
        return self.count-self.skip+len(self.first)

def component(h,entry,lengths):
    _,want,(_,source,path,sha)=entry
    with gzip.open(path,'rb')as z:
        first=z.readline(220)
        need(first.endswith(b'\n')and header(first)[:3]==(b'H35c',33,source),'wrong source')
        # Both transformations only change the header and at most one leading
        # orientation tag. Include payload after the tag to keep it non-empty.
        start=z.read(4)
        n=lengths.get(sha)
        if n is None:
            n=len(start)+sum(map(len,iter(lambda:z.read(524288),b'')))
        need(isinstance(n,int)and n>=len(start),'invalid source length')
    data=first+start
    if want!=source:data=ordered_even(data,want,33)
    data=transfer(data,h,33)
    v,t,q,body=header(data)
    need(v==b'H35c'and t==33 and q[:-1]==h,'wrong assembled prefix')
    return Component(path,sha,len(first)+n,len(first)+len(start),bytes([q[-1]])+body)

def fold_checked(q,have,lengths,checker,proofs):
    need(q[:2]==(112,97)and len(q)==4,'expected H8 H9 after White four')
    base,points=decode_plan(make_plan(q,33),33,q)
    black,white=[sum(1<<p for p in q[i::2])for i in (0,1)]
    parts=[];total=len(base)
    for b in points:
        rule=judge(black,white,b)[0]
        need(rule!=FIVE,'immediate Black win')
        if rule!=OK:
            parts.append(None);total+=1;continue
        h=q+(b,);k=ident(h)
        need(k in have,'missing Black fifth '+encode(h))
        item=component(h,have[k],lengths)
        total+=item.size;parts.append(item)
    def blocks():
        yield base
        for item in parts:
            if item is None:yield b'\xfe'
            else:yield from item.blocks()
    rec=dict(head=encode(q),through=33,exceptions=len(points),split=True,spooled=False)
    return accept_blocks(rec,q,total,blocks(),checker,proofs)
