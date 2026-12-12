"""A/B on complete transposing proofs using fresh verifier workers in both orders."""
from drive74 import *
import legacy_project74 as old
import project74 as new
def load(h):
    claim=read(D74/'claims'/(h+'.json'));p=bytes.fromhex(h)
    tokens=read(D74/'markers'/(h+'.json'))
    leaves={rt(bytes.fromhex(x['reached'])):Short(x['token']) for x in tokens}
    memo={}
    def walk(q,t):
        k=rt(q)
        if k in leaves:return leaves[k]
        if k in memo:return memo[k]
        if t[0]!='g':return t
        a=q+bytes([t[1]])
        r=('g',t[1],t[2],{w:walk(a+bytes([w]),t[3][w])for w in t[2]})
        memo[k]=r;return r
    return (p,walk(p,V.from_json(claim['graph']))),claim['digest']
def run():
    f,qs=baseline()
    data=[load(h) for h in ('706162537e54','706162546f53')]
    items=[x for x,y in data]
    results=[]
    for lab,impl in [('shared',new),('original',old)]:
        t=time.monotonic();got=impl.batchsign(items,n=9)
        dt=time.monotonic()-t
        require([x['digest']for x,y in got]==[z for _,z in data],'certificate changed')
        require([len(y)for x,y in got]==[2040,2040],'lost leaf')
        results.append(dict(mode=lab,seconds=dt,leaves=sum(len(y)for x,y in got),digests=[x['digest']for x,y in got]))
        print('CONTROL',results[-1],flush=True)
    atomic(D74/'projection-full.json',results)
if __name__=='__main__':run()
