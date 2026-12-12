"""Exhaust the aligned portion of a transformed strategy; rebuild all other replies on the destination."""
from base53 import *
from affine51 import delta,normalized,forward,backward,views,kind,shift,tests
from transfer50 import D4,move
from coverage import admissible
from layers50 import consume
from and50 import Waves
from collections import defaultdict
def build(f):
    refs={};seen=set();pool=defaultdict(list)
    def add(q,t):
        key=rt(q)
        if key in seen:return
        seen.add(key)
        if t[0]=='g':
            bs,ws=key[1].split(b'\xff');a,x,y=normalized(bs)
            pool[a].append((x,y,ws,q,t))
            for w,z in t[3].items():add(q+bytes([t[1],w]),z)
    for k in f.maximal:add(f.paths[k],f.ready[k])
    for q,t in boundary(f).values():add(q,t)
    return pool
def aligned(p):
    out={}
    for i,bs,ws,c in views(p):
        sig,x,y=normalized(bs)
        for a,b,w,q,t in pool.get(sig,()):
            tr=(i,a-x,b-y)
            if tr==(0,0,0) or not all(shift(v,a-x,b-y) in w if shift(v,a-x,b-y) is not None else False for v in ws):continue
            z=backward(t[1],tr)
            if z is None or z in p or not V.in_area(z,p):continue
            out.setdefault(z,(tr,q,t))
    return list(out.values())
def hint(tr,q,t):
    return dict(transform=tr,src=q.hex(),original=move(t),mapped=backward(move(t),tr),kind=kind(tr))
class Replay(DeepChoices):
    def task50(self,p,sec,ms):
        self.walked=set();self.examples={};self.front=0;self.choices=aligned(p)
        doc=super().task50(p,sec,ms)
        doc.update(root=[hint(*v) for v in self.choices],aligned=self.examples)
        return doc
    def solve(self,p,end):
        return self.visit(p,end,self.choices)
    def visit(self,p,end,choices):
        k=rt(p)
        if self.lookup(p):return self.lookup(p)
        if len(p)>34 or time.monotonic()>end or V.extends_white_five(p):return
        for tr,q,t in choices:
            if time.monotonic()>end:return
            require({forward(v,tr) for v in p[::2]}==set(q[::2]) and {forward(v,tr) for v in p[1::2]}==set(q[1::2]),'partial match')
            b=backward(move(t),tr)
            if b is None or b in p or not V.in_area(b,p) or (k,b) in self.walked:continue
            self.walked.add((k,b))
            self.counts['aligned']+=1
            self.examples.setdefault(p.hex(),[]).append(hint(tr,q,t))
            if t[0]=='v':
                line=[backward(v,tr) for v in t[1]]
                if None not in line and admissible(p,line,self.pins):
                    ok=self.r.ask(p,lines=[line],search=False).get('vcf')
                    if ok and admissible(p,ok,self.pins) and V.vcf_within(self.r,p,ok,35):
                        self.memo[k]=('v',tuple(ok));self.counts['line']+=1;return self.memo[k]
            d=self.tryaction(p,b,35-len(p))
            if not d:continue
            if d.get('terminal'):z=('t',b)
            else:
                kids={}
                for w in d['ws']:
                    child=p+bytes([b,w]);sub=self.lookup(child)
                    if not sub:
                        v=forward(w,tr);tips=[]
                        if t[0]=='g' and v in t[3]:tips.append((tr,q+bytes([t[1],v]),t[3][v]))
                        else:self.counts['outside_source']+=1
                        tips.extend(aligned(child))
                        sub=self.visit(child,end,tips)
                    if sub:kids[w]=sub
                if len(kids)!=8:continue
                z=('g',b,tuple(d['ws']),kids)
            self.memo[k]=z;self.counts['assembled']+=1;return z
def run():
    global pool
    tests();f=restore53();pool=build(f);front=f.frontier();todo=list(front)
    probes=read(HOME53/'wing-probes.json')
    more=[bytes.fromhex(x['p']) for x in probes['items']]
    for p in more:
        if rt(p) not in f.trees:todo.append(p)
    tasks={};options={}
    for p in todo:
        if rt(p) in tasks:continue
        hints=aligned(p)
        if hints:
            tasks[rt(p)]=p;options[p.hex()]=list(map(lambda x:hint(*x),hints))
            print('SOURCE',seq(p),[(seq(q),co(backward(t[1],tr)),tr) for tr,q,t in hints[:3]],flush=True)
    atomic(HOME53/'exact.json',dict(base=HASH52,profile=ident8(),targets=options))
    solve50.Adaptive=Replay;name=str(HOME53/'replay')
    work(f,name,list(tasks.values()),{},95,900,min(5,len(tasks)))
    for x in pack(name):print('MAP',seq(bytes.fromhex(x['path'])),x['closed'],len(x['proofs']),x['counts'],flush=True)
if __name__=='__main__':run()

