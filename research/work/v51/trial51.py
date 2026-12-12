"""A checked replay on offset/rotated donor positions. No imported rank or imported verdict."""
from mirror51 import *
from affine51 import Book,kind,backward,forward,tests
from coverage import admissible
def buildbook(f):
    pool={}
    def add(p,t):
        k=rt(p)
        if k in pool:return
        pool[k]=t
        if t[0]=='g':
            for w,z in t[3].items():add(p+bytes([t[1],w]),z)
    for k in f.maximal:add(f.paths[k],f.ready[k])
    for q,t in boundary(f).values():add(q,t)
    queries=f.frontier()
    print('POOL',len(pool),len(queries),flush=True)
    lib=Book(pool,queries);print('BOOK',len(lib.black),len(lib.local),lib.hits,flush=True)
    return lib
def record(hint):
    mode,tr,b,t,k=hint
    return dict(mode=mode,transform=tr,kind=kind(tr),move=b,source=[k[0],k[1].hex()],original=move(t))
class Try(DeepChoices):
    def task50(self,p,sec,ms):
        self.plan=options[rt(p)];self.chosen=None;self.remaining=19;self.tried=set()
        doc=super().task50(p,sec,ms)
        doc.update(witness=self.chosen,hints=list(map(record,self.plan)))
        return doc
    def solve(self,p,end):
        return self.walk(p,end,self.plan,0)
    def walk(self,p,end,hints,depth):
        if len(p)>34 or V.extends_white_five(p):return
        k=rt(p)
        if self.lookup(p):return self.lookup(p)
        for hint in hints:
            if self.remaining<=0 or time.monotonic()>=end:return
            mode,tr,b,t,key=hint
            if b is None or b in p or not V.in_area(b,p):continue
            pin=self.pins.get(board(p))
            if pin and pin[0]!=b:continue
            if t[0]=='v':
                line=[backward(v,tr) for v in t[1]]
                if None not in line and admissible(p,line,self.pins):
                    v=self.r.ask(p,lines=[line],search=False).get('vcf')
                    if v and admissible(p,v,self.pins) and V.vcf_within(self.r,p,v,35):
                        self.memo[k]=('v',tuple(v));self.counts['line']+=1
                        if not depth:self.chosen=record(hint)
                        return self.memo[k]
            if (k,b) in self.tried:continue
            self.tried.add((k,b));self.remaining-=1;self.counts['attempts']+=1
            act=self.tryaction(p,b,90)
            if not act:continue
            if act.get('terminal'):proof=('t',b)
            else:
                kids={};ws=act['ws']
                for w in ws:
                    q=p+bytes([b,w]);child=self.lookup(q)
                    if not child:
                        advice=[]
                        if t[0]=='g':
                            m=forward(w,tr)
                            if m not in t[3]:m=t[2][0]
                            z=t[3][m];v=backward(move(z),tr)
                            if v is not None:advice.append(('mapped',tr,v,z,None))
                        if depth<2:advice.extend(book.propose(q,2))
                        child=self.walk(q,end,advice,depth+1)
                    if not child:break
                    kids[w]=child
                if len(kids)!=8:continue
                proof=('g',b,tuple(ws),kids)
            self.memo[k]=proof;self.counts['assembled']+=1
            if not depth:self.chosen=record(hint)
            return proof
def trial():
    global book,options
    tests();guard();f=base_result();book=buildbook(f)
    paths=f.frontier();options={rt(p):book.propose(p,5) for p in paths}
    matched=sorted([p for p in paths if options[rt(p)]],key=lambda p:(not p.startswith(H9),options[rt(p)][0][0],-len(p),p))
    doc=dict(base=sha((HOME51/'result/delta.json').read_bytes()).hex(),profile=ident8(),candidates={p.hex():list(map(record,options[rt(p)])) for p in paths})
    print('CANDIDATES',len(matched),Counter((options[rt(p)][0][0],kind(options[rt(p)][0][1])) for p in matched),flush=True)
    atomic(HOME51/'transforms.json',doc)
    solve50.Adaptive=Try
    name=str(HOME51/'transfers')
    work(f,name,matched,{},1.8,800,15)
    print('MATCHED',Counter((x['witness']['mode'],x['witness']['kind']) for x in pack(name) if x['closed']),flush=True)
if __name__=='__main__':trial()
