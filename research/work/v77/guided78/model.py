"""C++ sparse policy, used only to schedule Black moves."""
from pathlib import Path
import ctypes as C,sys,random,time
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from order import *
def encode(q):
    row=bytearray(225)
    for i,p in enumerate(q):row[p]=1+(i&1)
    return bytes(row)
class Model:
    def __init__(self,load=True):
        self.cpp=C.CDLL(str(D/'policy.so'))
        self.cpp.learn.argtypes=[C.c_char_p,C.c_char_p,C.c_int,C.c_int,C.POINTER(C.c_float)]
        self.cpp.rank_policy.argtypes=[C.c_char_p,C.POINTER(C.c_float),C.POINTER(C.c_float)]
        self.cpp.rank_policy.restype=None
        T=C.c_float*self.cpp.policy_size()
        self.weights=T.from_buffer_copy((D/'policy.bin').read_bytes())if load else T()
    def train(self,qs,n):
        data=b''.join(encode(q)for q,b in qs);labels=bytes(b for q,b in qs)
        used=self.cpp.learn(data,labels,len(qs),n,self.weights)
        (D/'policy.bin').write_bytes(bytes(self.weights));return used
    def __call__(self,q):
        scores=(C.c_float*225)();self.cpp.rank_policy(encode(q),self.weights,scores)
        return list(scores)
def train():
    t=time.monotonic()
    random.seed(78);data=read(D/'samples.json.gz');random.shuffle(data)
    # Keep all orientations of a board in the same partition.
    valid=[];train=[];held=set();counts=Counter()
    for h,b,d,s in data:
        if s in (2,6) and 6<=len(h)//2<=16 and len(valid)<1200:
            q=bytes.fromhex(h);k=canon(q)[0]
            if k not in held:held.add(k);valid.append((q,b))
    for h,b,d,s in data:
        if counts[s]>={1:9000,2:18500,3:4800,4:4000,5:6000,6:9600}[s]:continue
        q=bytes.fromhex(h)
        if 6<=len(q)<=22 and canon(q)[0]not in held:
            train.append((q,b));counts[s]+=1
    print('dataset',counts,len(train),len(valid),time.monotonic()-t,flush=True)
    model=Model(False)
    print('trained',model.train(train,4),time.monotonic()-t,flush=True)
    dump(D/'held.json.gz',[(q.hex(),b)for q,b in valid])
if __name__=='__main__':train()
