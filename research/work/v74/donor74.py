"""Process-resident Renju move hints only. Never bypass the target referee or ranker."""
import ctypes as C
import os, subprocess,sys,tempfile
from pathlib import Path
from functools import lru_cache
from collections import Counter

HERE=Path(__file__).resolve().parent
OPENINGS=bytes((97,96,82,81,64,80,66,67))
LABELS=('same','cross_opening','d4','strong_sibling','white_sibling','white_near','local','local_near')
class Hit(C.Structure):
    _fields_=[(n,C.c_int32) for n in ('b','score','type','sym','idx','source','donor_rank','target_rank','delta','support')]

@lru_cache(1)
def _lib():
    src=HERE/'donor74.cpp'
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        file=Path(folder)/'_donor74.so'
        env=os.environ.copy()
        sdk='/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk'
        if sys.platform=='darwin' and os.path.isdir(sdk):env['SDKROOT']=sdk
        subprocess.run([env.get('CXX','c++'),'-O3','-std=c++17','-fPIC','-shared',str(src),'-o',str(file)],check=True,env=env)
        lib=C.CDLL(str(file))
    ptr=C.c_void_p;i=C.c_int;size=C.c_size_t
    for f,ret,args in [(lib.donor_new,ptr,[size]),(lib.donor_free,None,[ptr]),(lib.donor_count,size,[ptr]),
                     (lib.donor_memory,size,[ptr]),(lib.donor_add,i,[ptr,C.c_char_p,size]),
                     (lib.donor_batch,i,[ptr,C.c_char_p,i,i,i,i,C.POINTER(Hit)]),
                     (lib.donor_source,i,[ptr,i,ptr])]:
        f.restype=ret;f.argtypes=args
    return lib

def _opening(h):
    if isinstance(h,str):h=bytes.fromhex(h)
    elif isinstance(h,bytes) and len(h)==4:h=bytes.fromhex(h.decode('ascii'))
    if len(h)!=2 or h[0]!=112 or h[1]>=225:raise ValueError('expected White 2 namespace')
    return h[1]

def board(p):return bytes(sorted(p[::2]))+b'\xff'+bytes(sorted(p[1::2]))

class DonorIndex:
    """Build in the scheduler before fork, then query read-only in each child.

    ranks is a borrowed mapping from (p[:2].hex(), board(p)) to frozen White moves.
    No neural search, ranking generation or proof construction is performed.
    """
    def __init__(self,trees=(),ranks=None,*,reserve=None,budget=96):
        self.lib=_lib()
        self.ranks=ranks
        self.budget=int(budget)
        if not 1<=self.budget<=4096:raise ValueError('budget')
        if reserve is None:reserve=len(trees) if hasattr(trees,'__len__') else 65536
        if not 0<=reserve<2**31:raise ValueError('reserve')
        self.ptr=self.lib.donor_new(reserve)
        if not self.ptr:raise MemoryError('donor index')
        self.skipped=0
        self.extend(trees)
    def close(self):
        if getattr(self,'ptr',None):
            self.lib.donor_free(self.ptr);self.ptr=None
    def __del__(self):self.close()
    def _alive(self):
        if not self.ptr:raise RuntimeError('closed donor index')
    def __len__(self):
        self._alive();return self.lib.donor_count(self.ptr)
    @property
    def memory_bytes(self):
        self._alive();return self.lib.donor_memory(self.ptr)
    def extend(self,trees):
        """Append a delta (mapping or items), once per source key, between worker batches."""
        self._alive();names={};data=bytearray();before=len(self);seen=0
        def flush():
            if not data:return
            rc=self.lib.donor_add(self.ptr,bytes(data),len(data))
            if rc<0:raise RuntimeError('bad donor stream',rc)
            data.clear()
        for (h,k),t in (trees.items() if hasattr(trees,'items') else trees):
            seen+=1
            if t is None:continue
            if h not in names:names[h]=_opening(h)
            kind=t[0]
            if kind=='g':b=t[1];c=1
            elif kind=='v':b=t[1][0];c=2
            elif kind=='t':b=t[1];c=3
            else:continue
            if not 0<=b<225 or not 3<=len(k)<=35 or len(k)%2==0:continue
            data.extend((len(k)-1,names[h],b,c))
            data.extend(k)
            if len(data)>=524288:flush()
        flush();added=len(self)-before;self.skipped+=seen-added;return added
    def _request(self,p):
        p=bytes(p)
        if not 2<=len(p)<=34 or len(p)%2 or p[0]!=112 or max(p)>=225 or len(set(p))!=len(p):
            raise ValueError('expected non-repeating chronological Black-to-move path starting at H8')
        data=bytearray(b'\xff'*171)
        data[0]=len(p);data[1:1+len(p)]=p;data[35:43]=OPENINGS
        if self.ranks is not None:
            h=p[:2].hex()
            for i in range(3,len(p),2):
                a=board(p[:i])
                ws=self.ranks.get((h,a))
                if ws is None:ws=self.ranks.get((p[:2],a))
                if ws is not None and len(ws)>=8:
                    j=35+8*(i//2);data[j:j+8]=bytes(ws[:8])
        return data
    def _run(self,paths,limit,near,local):
        self._alive()
        if not 1<=limit<=32:raise ValueError('limit must be 1..32')
        blob=b''.join(self._request(p) for p in paths)
        n=len(blob)//171
        if not n:return ()
        out=(Hit*(n*limit))()
        if self.lib.donor_batch(self.ptr,blob,n,limit,self.budget,bool(near)+2*bool(local),out):
            raise ValueError('bad batch')
        return [[z for z in out[j:j+limit] if z.b>=0] if out[j+limit-1].b>=0 and all(z.b>=0 for z in out[j:j+limit])
                else _until_end(out,j,limit) for j in range(0,n*limit,limit)]
    def batch(self,paths,limit=4,*,near=True,local=True):
        return [[z.b for z in row] for row in self._run(paths,limit,near,local)]
    def hints(self,p,limit=4,*,near=True,local=True):
        return self.batch([p],limit,near=near,local=local)[0]
    def explain(self,p,limit=4,*,near=True,local=True):
        result=[]
        for hit in self._run([p],limit,near,local)[0]:
            raw=(C.c_uint8*36)()
            n=self.lib.donor_source(self.ptr,hit.idx,raw)
            if n<0:raise RuntimeError('donor id')
            k=bytes(raw[2:2+n//2])+b'\xff'+bytes(raw[2+n//2:2+n])
            result.append(dict(move=hit.b,match=LABELS[hit.type],score=hit.score,
                sym=hit.sym,source_h=bytes([112,raw[0]]).hex(),source_board=k.hex(),
                source_move=hit.source,kind=' gvt'[raw[1]],donor_rank=hit.donor_rank or None,
                target_rank=hit.target_rank or None,delta=hit.delta))
        return result

def _until_end(out,start,n):
    row=[]
    for j in range(start,start+n):
        if out[j].b<0:break
        row.append(out[j])
    return row
