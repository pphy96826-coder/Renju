"""Index high-support local rotations and reflections around the last five stones, both colors."""
from trial51 import *
import trial51
from affine51 import patch,delta,around,views,D4
from collections import defaultdict
def patches(q):
    for i,bs,ws,c in views(q):
        for anchor in q[-5:]:
            for r in (3,2):
                a=D4[i][anchor];k=patch(bs,ws,a,r)
                if k:yield k,i,a,anchor
class LocalBook:
    def __init__(self,trees,targets):
        self.local=defaultdict(dict);self.hits=0;self.black={}
        self.old=read(HOME51/'transforms.json')['candidates']
        want={k for q in targets for k,*rest in patches(q)}
        for key,t in trees.items():
            if t[0]!='g':continue
            h,raw=key;bs,ws=raw.split(b'\xff')
            if len(bs)<3:continue
            m=move(t)
            for c in bs+ws:
                ax,ay=delta(m,c)
                if max(abs(ax),abs(ay))>3:continue
                for r in (3,2):
                    if max(abs(ax),abs(ay))>r:continue
                    k=patch(bs,ws,c,r)
                    if k not in want:continue
                    self.hits+=1;slot=self.local[k];d=(ax,ay)
                    if d not in slot:slot[d]=[0,c,t,key]
                    slot[d][0]+=1
    def propose(self,q,maxn=6):
        old={r['move'] for r in self.old.get(q.hex(),[])}
        votes=Counter();best={}
        for k,i,a,anchor in patches(q):
            if k not in self.local:continue
            for n,src,t,key in self.local[k].values():
                tr=(i,*delta(src,a));b=backward(move(t),tr)
                if tr==(0,0,0) or b is None or b in q or b in old:continue
                size=len(k[1])+len(k[2])
                weight=size*size*k[0]*(1+min(3,n.bit_length()-1)*.25)
                votes[b]+=weight
                if b not in best or best[b][0]<weight:
                    best[b]=(weight,('patch'+str(2*k[0]+1),tr,b,t,(key[0],key[1],anchor)))
        return [best[b][1] for b,n in votes.most_common(maxn)]
def report(hint):
    z=record(hint);z['anchor']=hint[-1][2];return z
def run():
    tests();guard();f=base_result();trial51.Book=LocalBook;trial51.record=report
    won={rt(bytes.fromhex(d['path'])) for d in pack(str(HOME51/'transfers')) if d['closed']}
    book=trial51.book=buildbook(f);paths=[p for p in f.frontier() if rt(p) not in won]
    options=trial51.options={rt(p):book.propose(p,6) for p in paths}
    selected=sorted([q for q in paths if options[rt(q)]],key=lambda p:(not p.startswith(H9),-len(p),p))
    doc=dict(profile=ident8(),base=sha((HOME51/'result/delta.json').read_bytes()).hex(),candidates={q.hex():list(map(report,options[rt(q)])) for q in paths})
    atomic(HOME51/'local-windows.json',doc)
    print('CANDIDATES',len(selected),Counter((options[rt(p)][0][0],kind(options[rt(p)][0][1])) for p in selected),flush=True)
    solve50.Adaptive=Try;label=str(HOME51/'windows')
    work(f,label,selected,{},2.75,800,15)
    print('MATCHED',Counter((d['witness']['mode'],d['witness']['kind']) for d in pack(label) if d['closed']),flush=True)
if __name__=='__main__':run()
