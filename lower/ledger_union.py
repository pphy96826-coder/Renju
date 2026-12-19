"""Merge only exact real White continuations from multiple capped searches.
The consumer replays all proofs. A journal is never a survival certificate.
SPDX-License-Identifier: GPL-3.0-only
"""
import gzip,io
from pathlib import Path
from defense import need,digest
from split_seed import cells,expand,MASK
LIMIT=48<<20
ROWS=49152
def parse(blob,t,head=()):
    f=io.BytesIO(blob);tag,num=f.readline().split();n=int(num)
    need(tag in (b'WEDGE1',b'WEDGE2'),'unknown journal')
    m=8 if tag==b'WEDGE2'else 1
    need(0<=n<=ROWS*m and t in (19,21,23,25,27,29,31,33,35),'wrong frame or horizon')
    b0=sum(1<<x for x in head[::2]);w0=sum(1<<x for x in head[1::2]);total=0
    for _ in range(n):
        start=f.tell();line=f.readline();k,work,size,*v=map(int,line.split())
        total+=size
        need(0<size<=LIMIT and total<=m*LIMIT and 0<=work<2**64 and len(v)==8 and 2<=k<=17,'invalid entry size')
        b,e=expand(v[:4]),expand(v[4:]);w=MASK^(b|e)
        need(not(b&e) and b.bit_count()==w.bit_count()+1 and 225-e.bit_count()+2*k-2==t,'wrong turn or horizon')
        need((b&b0)==b0 and (w&w0)==w0,'unrelated head')
        p=f.tell();f.seek(size,1)
        need(f.tell()<=len(blob)and blob[p]<225 and ((e>>blob[p])&1),'wrong White response')
        yield (k,b,e),work,size,memoryview(blob)[start:f.tell()]
    need(f.tell()==len(blob),'trailing data')
def combine(files,t,head,factor=3):
    need(1<=factor<=8,'invalid retention')
    data={};seen=0;bytes_used=0
    for path in files:
        if not path.is_file():continue
        seen+=1
        for key,work,size,raw in parse(gzip.decompress(path.read_bytes()),t,head):
            old=data.get(key)
            if old and old[1]<=size:continue
            inc=size-(old[1]if old else 0)
            if bytes_used+inc>LIMIT*factor or not old and len(data)>=ROWS*factor:continue
            bytes_used+=inc;data[key]=(work,size,bytes(raw))
    if not seen:return None
    first=('WEDGE2'if len(data)>ROWS or bytes_used>LIMIT else'WEDGE1')+' '+str(len(data))+'\n'
    return first.encode()+b''.join(x[2]for x in data.values())
def seed(q,t,folders,factor=3):
    token=digest(bytes([t,*q]))+'.gz'
    return combine([Path(p,'ledger',token)for p in folders],t,q,factor)
