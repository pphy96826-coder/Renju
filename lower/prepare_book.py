#!/usr/bin/env python3
"""Rebuild the optional Black counterexample index from the published upper bound.
No record in this index can establish a White defense.
SPDX-License-Identifier: GPL-3.0-only
"""
from array import array
from pathlib import Path
from types import SimpleNamespace
import gzip, hashlib, json, struct
from defense import need, atomic
from book_attack import SHA

def export(p,dest):
    first=bytearray([255]*225);table=[0]*(225*225);used=0
    for w,steps in p.meta['first'].items():
        u=int(w);b=p.meta['physical'][w][2];first[u]=b
        need(len(steps)==225,'bad first layer')
        for w4,k in enumerate(steps):
            if not k:continue
            need(len({112,u,b,w4})==4 and 0<k<len(p.off),'bad opening')
            table[u*225+w4]=k
            used+=1
    need(used==7770 and len(p.off)==1148137,'unrecognized policy')
    blob=b'H8MATCH1'+struct.pack('<II',len(p.off),len(p.raw))+first+struct.pack('<%dI'%len(table),*table)+struct.pack('<%dI'%len(p.off),*p.off)+p.raw
    atomic(dest,blob)
    print('records',len(p.off),'bytes',len(blob),'sha256',hashlib.sha256(blob).hexdigest())
    return blob

def build():
    root=Path(__file__).resolve().parent
    docs=root.parent/'docs'
    raw=gzip.decompress((docs/'strategy.h8').read_bytes())
    need(hashlib.sha256(raw).hexdigest()=='21f0c8b18f43e6bc501d577aded789bfed6b76fa2b10842db0ae056f8e1b6081','unexpected H8 policy')
    meta=json.loads((docs/'index.html').read_text().split('id="config">')[1].split('</script>')[0])
    off=array('I')
    i=0
    while i<len(raw):
        off.append(i)
        i+=7+5*raw[i+2]
    need(i==len(raw),'truncated strategy')
    blob=export(SimpleNamespace(raw=raw,meta=meta,off=off),root/'build/upper-index.bin')
    need(hashlib.sha256(blob).hexdigest()==SHA,'reconstructed index mismatch')
if __name__=='__main__':build()
