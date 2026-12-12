"""Reusable bounded search on a local non-pass board. Candidate groups are provisional until replay."""
from adapt46 import *
class Seek:
    def __init__(self,engine,batch,bank,limit,depth=1):
        self.engine=engine;self.b=batch;self.bank=bank;self.dead=limit;self.depth=depth
        self.hints={};self.opts={};self.memo={};self.no=set();self.paths={};self.tried=[];self.stats=collections.Counter()
        self.start=0;self.pins=batch.pins
    def hints_at(self,p):
        k=board(p)
        if k in self.opts:return self.opts[k]
        if self.pins.get(k):return [self.pins[k][0]]
        seeds=self.hints.get(k,[])
        deep=len(p)-self.start
        found=self.bank.get(bytes(sorted(p[::2])),{})
        if deep>2 and seeds and self.depth==1:
            return list(dict.fromkeys(fives(p)+seeds+list(found)))
        ms=int(([520,245,125,90][min(3,deep//2)])*self.depth)
        rows,_=self.engine.step(p,ms,4 if deep<4 else 3)
        self.stats['native']+=1
        order=[r['move'] for r in rows]
        for r in rows:
            line=r['pv']
            for j in range(2,len(line),2):
                nxt=p+bytes(line[:j])
                if len(set(nxt))<len(nxt) or line[j] in nxt:break
                self.hints.setdefault(board(nxt),[]).append(line[j])
        out=list(dict.fromkeys(fives(p)+order[:1]+seeds+order[1:]+list(found)))
        self.opts[k]=out;return out
    def intro(self,p):
        k=board(p)
        if k in self.memo:return self.memo[k]
        if k in self.no:return
        self.no.add(k)
        line=C.judge.ask(p,lines=[],search=True).get('vcf')
        if line and C.admissible(p,line,self.pins) and V.vcf_within(C.judge,p,line,35):
            self.memo[k]=dict(vcf=line);return self.memo[k]
    def decision(self,p,b):
        k=board(p);z=(k,b)
        if z in self.paths:return self.paths[z]
        self.paths[z]=None
        if b>=225 or b in p or not V.in_area(b,p):return
        if self.pins.get(k) and self.pins[k][0]!=b:return
        rs=check_action(C.judge,p,b)
        if rs is None:return
        if not rs:
            self.memo[k]=dict(black=b,terminal='B five');return
        if len(p)>32:return
        a=p+bytes([b]);require(set(rs)==set(range(226))-set(a),'domain')
        lines=offers(a)+self.bank.get(bytes(sorted(p[::2])),{}).get(b,[])
        row=self.b.block(a,lines)
        self.paths[z]=row
        if len(p)-self.start<=2 and row is not None:
            self.tried.append(dict(p=seq(a),count=len(row[1]),gaps=list(map(co,row[1][:15]))))
        return row
    def search(self,p,limit,first=None):
        k=board(p)
        if k in self.memo:return self.memo[k]
        if time.monotonic()>=limit or not live() or len(p)>34 or V.extends_white_five(p):return
        t=self.intro(p)
        if t:return t
        seqs=first or self.hints_at(p)
        options=seqs[:4 if len(p)<=self.start+2 else 3]
        for i,b in enumerate(options):
            if time.monotonic()>=limit:break
            row=self.decision(p,b)
            if k in self.memo:return self.memo[k]
            if not row:continue
            groups,gaps=row
            if len(gaps)>20:continue
            a=p+bytes([b]);sub={}
            pause=time.monotonic();until=limit
            if len(p)==self.start and i+1<len(options):
                until=pause+(limit-pause)*(.51 if i==0 else .65)
            elif len(p)==self.start+2 and i+1<len(options):
                until=pause+(limit-pause)*.70
            for w in sorted(gaps,key=lambda m:(board(a+bytes([m])) not in self.memo,V.rate(m,a)),reverse=True):
                u=self.search(a+bytes([w]),until)
                if not u:break
                sub[str(w)]=u
            if len(sub)!=len(gaps):continue
            self.memo[k]=dict(black=b,groups=groups,subs=sub)
            return self.memo[k]
def solve(job):
    w,secs,scale=job
    if not live() or w not in absent():return
    p=P7+bytes([w]);C.init();batch=Batch();n=0;error=None
    try:
        with tempfile.TemporaryDirectory(dir=OUT) as td:
            e=RecoveryNative(Path(td)/'seek.tape')
            try:
                e.e.game_ply_cap=35
                s=Seek(e,batch,bank,time.monotonic()+secs,scale);s.start=len(p)
                opts=s.hints_at(p)
                opts=list(dict.fromkeys(opts[:1]+list(moves('G8 H6 H5 I10'))+opts[1:]))
                t=s.search(p,s.dead,opts)
            finally:e.close()
        if t:
            try:n=store(w,t,'seek')
            except ValueError as x:error=str(x)
        cache={k.hex():v for k,v in s.memo.items() if 'subs' in v and k!=board(p)}
        digest=pack(cache,folder/(str(w)+'.json.gz'))
        atomic(folder/(str(w)+'.json'),dict(w=w,name=co(w),n=n,err=error,queries=dict(s.stats),stats=dict(batch.count),memo=len(cache),sha256=digest,tries=s.tried))
        print('SEEK',co(w),n,len(cache),dict(s.stats),error,flush=True)
    finally:C.judge.close();batch.close()
if __name__=='__main__':
    ready();folder=OUT/sys.argv[1];folder.mkdir(exist_ok=False);bank=inventory()
    todo=sorted([w for w in absent() if w not in moves('H7 G8')],key=lambda w:V.rate(w,P7),reverse=True)
    jobs=[(w,int(sys.argv[2]),int(sys.argv[3])) for w in todo]
    print('START',seq(bytes(todo)),flush=True)
    with mp.get_context('fork').Pool(5,maxtasksperchild=1) as pool:pool.map(solve,jobs,chunksize=1)
    print('END')
