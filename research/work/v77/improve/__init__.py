"""Branching first-move search with certified positive results."""
from seven import *
import ctypes as C
from functools import lru_cache
BASE=Path(__file__).resolve().parent

@lru_cache(None)
def engine():
    f=C.CDLL(str(BASE/'improve77.so')).solve77
    f.argtypes=[C.c_char_p,C.c_int,C.c_int,C.c_uint64,C.c_int,C.c_int,C.c_int,C.c_int]
    f.restype=C.c_char_p
    return f

def raw(q,d=19,cap=240000,s=8,lock=-1,width=4,skip=0):
    pin=PINS.get(colored(q),-1)
    if pin>=0:
        need(lock in (-1,pin),'wrong locked first move')
        lock=pin
    need(type(q)is bytes and type(cap)is int and 0<cap<2**63,'invalid input')
    x=engine()(q,len(q),d,cap,lock,s,width,skip)
    if not x:raise ValueError('invalid position or search settings')
    stats=json.loads(x)
    return stats.pop('nodes',None),stats

def search(q,d=19,cap=240000,s=8,lock=-1,width=4,skip=0):
    nodes,stats=raw(q,d,cap,s,lock,width,skip)
    if nodes:
        stats['replay']=verify(q,token(q,nodes),d,PINS.get(colored(q),lock))
    return nodes,stats

# Avoid repeating any completed trial on the same colored board within this job.
# A failed attempt is reusable as a cost hint only; it never closes a branch.
class Trials:
    def __init__(self):
        self.miss={};self.have={}
    def try_one(self,q,d=19,cap=240000,s=8,lock=-1,width=4,skip=0):
        k=colored(q)
        pin=PINS.get(k,lock)
        need(lock==-1 or pin==lock,'incorrect lock')
        for b,t in self.have.get(k,{}).items():
            if (pin<0 or pin==b) and t[-1][1]<=d:
                verify(q,token(q,t),d,pin)
                return t,dict(ticks=0,cache='win')
        key=(k,d,s,pin,width,skip)
        if self.miss.get(key,0)>=cap:
            return None,dict(ticks=0,cache='miss')
        nodes,stats=search(q,d,cap,s,pin,width,skip)
        if nodes:self.have.setdefault(k,{})[nodes[-1][0]]=nodes
        else:self.miss[key]=cap if stats['cutoff'] else 2**63
        return nodes,stats
