"""Read WEDGE1 journals for a newly partitioned search. No acceptance here.
Filter by the actual colour sets AND remaining budget. The checker replays the join.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
from collections import defaultdict
from defense import need,digest
import gzip,io
MASK=(1<<225)-1
def expand(v):
    need(len(v)==4 and all(0<=s<2**64 for s in v),'bad bit words')
    n=sum(x<<(64*i)for i,x in enumerate(v))
    need(n&~MASK==0,'out of board');return n
def cells(x):
    while x:
        z=x&-x;yield z.bit_length()-1;x^=z
def header(n):return b'WEDGE1 '+str(n).encode('ascii')+b'\n'
class Partition:
    def __init__(self,q,t,raw):
        need(6<=len(q)<t and len(q)%2==0 and len(set(q))==len(q),'even parent')
        kroot=(t+1-len(q))//2
        b0=sum(1<<x for x in q[::2]);w0=sum(1<<x for x in q[1::2])
        self.proofs={};self.subsets=defaultdict(list);self.entries=0;self.work=0
        if not raw:return
        f=io.BytesIO(raw);name,num=f.readline().split()
        need(name in(b'WEDGE1',b'WEDGE2')and 0<=int(num)<=49152*(8 if name==b'WEDGE2'else 1),'journal')
        self.version=name
        for _ in range(int(num)):
            row=f.readline();k,work,n,*v=map(int,row.split())
            need(0<n<=48*1024**2 and len(v)==8 and 2<=k<=17,'bad size')
            block=f.read(n);need(len(block)==n,'truncated evidence')
            b,e=expand(v[:4]),expand(v[4:])
            w=MASK^(b|e)
            need(not b&e and block[0]<225 and (e>>block[0])&1,'invalid fragment')
            if (b&b0)!=b0 or w&w0!=w0:continue
            # Only ordinary, real positions with one more Black than White.
            count=225-e.bit_count()
            if count+2*k-2!=t or b.bit_count()!=w.bit_count()+1:continue
            extra=b^b0;self.entries+=1
            if kroot==k and w==w0 and extra.bit_count()==1:
                self.proofs[extra.bit_length()-1]=block;self.work+=work
            elif k<kroot:
                rec=row+block
                for p in cells(extra):self.subsets[p].append(rec)
        need(not f.read(),'unexpected journal tail')
    def seed(self,p):
        rows=self.subsets.get(p)
        return self.version+b' '+str(len(rows)).encode()+b'\n'+b''.join(rows)if rows else None
    @classmethod
    def load(cls,q,t,source):
        token=digest(bytes([t])+bytes(q[:-1]))
        path=source/'ledger'/(token+'.gz')
        raw=gzip.decompress(path.read_bytes())if path.is_file()else None
        return cls(q,t,raw)
