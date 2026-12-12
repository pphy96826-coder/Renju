"""Native candidate batches. Full legal domain and proof verification remain separate."""
from f9 import *
import subprocess
class Batch:
    def __init__(self):
        self.db={};self.count=collections.Counter();self.pins=V.proof_pins(True)
        self.proc=subprocess.Popen([str(OUT/'discover')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    def close(self):
        self.proc.stdin.close();self.proc.stdout.close()
        require(self.proc.wait(timeout=15)==0,'batch exit')
    def block(self,a,lines=(),budget=3,rescue=18):
        k=board(a)
        if k in self.db:
            self.count['memo']+=1
            return self.db[k]
        require(live() and len(a)%2==1,'stop or board')
        lines=list(dict.fromkeys(map(tuple,lines)))
        self.proc.stdin.write(js(dict(path=list(a),lines=lines,budget=budget,rescue=rescue))+'\n')
        z=json.loads(self.proc.stdout.readline())
        require('error' not in z,('batch',z.get('error'),seq(a)))
        self.count['batches']+=1
        if 'counter' in z:
            self.count['counter']+=1
            return None
        gaps=set(z['missing']);items=collections.defaultdict(int);allw=set(range(225))-set(a)
        require(set(w for w,j in z['hits'])|gaps==allw and len(z['hits'])+len(gaps)==len(allw),'partition')
        for w,j in z['hits']:
            t=z['lines'][j];p=a+bytes([w])
            if not C.admissible(p,t,self.pins):gaps.add(w);continue
            items[tuple(t)]|=1<<w
        self.count['covered']+=len(allw)-len(gaps)
        self.count['uncovered']+=len(gaps)
        row=([[list(t),hex(v)] for t,v in items.items()],sorted(gaps))
        self.db[k]=row
        return row
def offers(a):return [[m] for m in fives(a)]+[[m] for m,l,r in shapes(a)]
def verify_hits(q,t,batch):
    if 'subs' not in t:return
    a=q+bytes([t['black']]);pool=[v for v,m in t['groups']];found=batch.block(a,pool)
    require(found,'counter on verified')
    groups,gaps=found
    require(set(gaps)<=set(map(int,t['subs'])),'dropped witness')
    child={str(w):t['subs'][str(w)] for w in gaps}
    u=dict(black=t['black'],groups=groups,subs=child)
    for w,x in child.items():
        if 'subs' in x:child[w]=verify_hits(a+bytes([int(w)]),x,batch)
    return u
def bench():
    r=Referee()
    try:root(r)
    finally:r.close()
    b=Batch();data={}
    try:
        for w in moves('A15 H6 F8'):
            t=readproof(w);q=P7+bytes([w])
            start=time.perf_counter();u=verify_hits(q,t,b);seed=time.perf_counter()-start
            doc=compile_doc(q,u);start=time.perf_counter();n=cl.verify(doc,True)
            data[co(w)]=dict(n=n,batch=seed,original=time.perf_counter()-start,digest=sha(cl.js(doc)).hex())
            print(co(w),data[co(w)],flush=True)
        for w in moves('A15 H7 G8'):
            q=P7+bytes([w])
            for m in moves('G8 H6'):
                if m in q:continue
                a=q+bytes([m]);x=b.block(a,offers(a))
                require(x is not None,'unexpected terminal')
                row=next(v for v in read(OUT/'survey'/('scout-'+co(w)+'.json')) if v['b']==co(m)) if not (co(w)=='H7' and co(m)=='H6') else None
                if row:require(row['n']==len(x[1]) and list(map(co,x[1][:16]))==row['moves'],'survey')
        atomic(OUT/'batch.json',dict(stats=dict(b.count),data=data,source=sha((OUT/'discover').read_bytes()).hex(),ok=True))
        print('PASS',dict(b.count))
    finally:b.close()
if __name__=='__main__':bench()
