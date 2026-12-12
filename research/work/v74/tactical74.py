"""Batched Black move ordering. This module never accepts or rejects a proof."""
import ctypes as C
import os
from pathlib import Path
import struct
import threading
from typing import NamedTuple

_HERE=Path(__file__).resolve().parent
_ROW=struct.Struct('=i12B')
class Move(NamedTuple):
    b:int
    score:int
    tier:int
    ends:int
    block:int
    counter:int
    white:int
    fours:int
    open3:int
    threes:int
    pairs:int
    prevent:int
    flags:int
    @property
    def rank_first(self):
        """Spend ranking time on 4+3, open threes and the best defences."""
        return self.tier in (2,3) and self.counter<2

def pack(paths):
    """Alternating raw 0..224 square IDs (Black first) -> row-major board bytes."""
    data=bytearray()
    for raw in paths:
        p=bytes(raw)
        if len(p)%2 or len(p)>224 or (p and max(p)>=225) or len(set(p))!=len(p):
            raise ValueError('expected distinct board squares and Black to play')
        a=bytearray(225)
        for j,b in enumerate(p):
            a[b]=1+(j&1)
        data.extend(a)
    return bytes(data)

class Ranker:
    """One persistent CUDA stream per instance. Construct in its owning process."""
    def __init__(self,backend='cpu'):
        if backend not in ('cpu','cuda'):
            raise ValueError(backend)
        self.backend=backend
        lib=self.lib=C.CDLL(str(_HERE/(backend+'74.so')))
        lib.new74.argtypes=[]
        lib.new74.restype=C.c_void_p
        lib.delete74.argtypes=[C.c_void_p]
        lib.delete74.restype=None
        lib.rank74.argtypes=[C.c_void_p,C.c_char_p,C.c_int,C.c_int,C.c_void_p]
        lib.rank74.restype=C.c_char_p
        self._owner=os.getpid()
        self._lock=threading.Lock()
        self._ctx=lib.new74()
        if not self._ctx: raise MemoryError('ranker context')
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()
    def __del__(self):
        if getattr(self,'_ctx',None) and os.getpid()==self._owner:
            self.close()
    def close(self):
        if os.getpid()!=self._owner: return
        with self._lock:
            c,self._ctx=self._ctx,None
            if c:self.lib.delete74(c)
    def raw(self,data,k=12):
        """For pack(paths) or equivalent pre-encoded bytes. Return 16*n*k bytes."""
        if not isinstance(data,bytes) or len(data)%225 or data.translate(None,b'\x00\x01\x02'):
            raise ValueError('expected 225 bytes per board encoded as 0,1,2')
        if type(k)!=int or not 1<=k<=225:raise ValueError('k must be 1..225')
        n=len(data)//225
        if n>65536: raise ValueError('batch limit 65536')
        if self._owner!=os.getpid():raise RuntimeError('ranker cannot be shared across fork')
        with self._lock:
            if not self._ctx:raise RuntimeError('closed ranker')
            if not n:return b''
            buf=C.create_string_buffer(n*k*_ROW.size)
            err=self.lib.rank74(self._ctx,data,n,k,buf)
            if err:raise RuntimeError(err.decode())
            return buf.raw
    def top(self,paths,k=12):
        """Fast path returning one byte string of square IDs per position."""
        ids=self.raw(pack(paths),k)[4::_ROW.size]
        return [ids[i:i+k].rstrip(b'\xff') for i in range(0,len(ids),k)]
    def rank(self,paths,k=12):
        blob=self.raw(pack(paths),k)
        unpack=_ROW.iter_unpack(blob)
        rows=[]
        for _ in range(len(blob)//(_ROW.size*k)):
            r=[]
            for _ in range(k):
                score,b,tier,ends,block,counter,white,fours,op,threes,pairs,prevent,flags=next(unpack)
                if b!=255:r.append(Move(b,score,tier,ends,block if block!=255 else -1,
                                          counter if counter!=255 else -1,white,fours,op,threes,pairs,prevent,flags))
            rows.append(r)
        return rows
