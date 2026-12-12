"""Exercise resource limits and replay a s22 certificate on physical boards."""
from seven import pt, token, verify, need
from checklocks import guard
from quiet78 import raw, search

def pos(s):
    return bytes(map(pt,s.split()))

def test():
    def reject(f):
        try:f()
        except ValueError:return
        raise AssertionError('unexpected acceptance')
    q=pos('H8 H9 I9 G8 I10 G4')
    reject(lambda:raw(q[:-1]))
    reject(lambda:raw(q,mode=16))
    reject(lambda:raw(q,cap=0))
    reject(lambda:raw(q,replay=0))
    z,s=raw(q,cap=10)
    need(z is None and s['cutoff'] and s['ticks']==11,'cutoff')
    # An over-tight resource cap returns UNKNOWN.
    z,s=raw(q,cap=100000,replay=1)
    need(z is None,'replay cap')
    fast=pos('H8 A15 I8 A14 J8 A13')
    z,s=search(fast,d=3,cap=10000,lock=pt('G8'),replay=1)
    need(z and z[-1][1:]==[3,-1] and s['estimate']==1,'pinned fork')
    fast+=pos('G8 F8')
    z,s=search(fast,d=1,cap=10000,replay=1)
    need(z==[[pt('K8'),1,-2]],'exact five')
    z,s=search(q,d=19,cap=500000,width=8,mode=1)
    need(z and guard(q,z) and s['replay']['nodes']<=s['estimate'],'real s22')
    need(z[-1][0]==pt('J10'),'known tactic')
    z[-1][0]=q[1]
    reject(lambda:verify(q,token(q,z),19))
    print('quiet78 tests passed')
if __name__=='__main__':test()
