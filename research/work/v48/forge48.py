"""Shard a ranked AND node. Reuse exact boards and Rapfi hints, verify selected subgraphs."""
from scout48 import *
from coverage import admissible
import itertools
class Forge(Unit):
    def __init__(self,h,td):
        super().__init__(h,td)
        self.memo={};self.misses=set();self.lines={};self.no=set();self.action={};self.failed=set()
        self.hints={};self.threats={};self.parents={};self.visits=0;self.start=time.monotonic();self.scale=1
        self.first=read(J/'scout.json')
    def bind(self,p,doc):
        req=required(V,doc);patch={}
        for k,ws in req.items():
            val=self.ranks.get(k,[])[:4]
            if val!=ws[:len(val)]:return
            if len(val)<4:patch[bytes.fromhex(k)]=ws
        if patch:
            self.db.execute('BEGIN IMMEDIATE')
            try:
                for k,ws in patch.items():
                    t=self.db.execute('SELECT ord FROM ranking WHERE h=? AND board=?',(self.h,k)).fetchone()
                    if t and list(t[0])!=ws:return
                self.db.executemany('INSERT OR IGNORE INTO ranking VALUES(?,?,?,?,?)',[(self.h,k,bytes(ws),p,'replay') for k,ws in patch.items()])
                self.db.commit()
            finally:
                if self.db.in_transaction:self.db.rollback()
            self.ranks.update({k.hex():v for k,v in patch.items()})
        return True
    def already(self,p):
        k=board(p)
        if k in self.memo:return self.memo[k]
        r=self.db.execute('SELECT hid FROM proof WHERE h=? AND board=?',(self.h,k)).fetchone()
        if r:
            d=read(OUT48/(r[0]+'.json'));g=d['graph']
            require(board(bytes(g['path']))==k,'stale key')
            g['path']=list(p)
            require(validate(g,d['ranks'],self.g.id,35).hex()==r[0],'digest')
            if self.bind(p,g):
                self.stats['shard']+=1;return self.mark(p,V.from_json(g))
        if k in self.misses:return
        self.misses.add(k)
        for hid,*_ in self.g.options(p,4):
            doc=self.g.unpack(hid,p)
            if 'full' in doc['nodes'][0]:continue
            if not self.bind(p,doc):continue
            self.stats['history']+=1;return self.mark(p,V.from_json(doc))
    def mark(self,p,t):
        self.memo[board(p)]=t
        if t[0]=='v':self.lines.setdefault(bytes(sorted(p[::2])),set()).add(t[1])
        return t
    def direct(self,p):
        k=board(p)
        if k in self.memo:return self.memo[k]
        if k in self.no:return
        self.no.add(k);self.stats['tactical']+=1
        ls=[(m,) for m in shape45.fives(p)]+[(m,) for m,_,_ in shape45.shapes(p[:-1]) if m!=p[-1]]
        ls+=list(itertools.islice(self.lines.get(bytes(sorted(p[::2])),()),8))
        ls=[l for l in dict.fromkeys(ls) if admissible(p,l,self.pins)]
        t=self.r.ask(p,lines=ls,search=True).get('vcf')
        if t and admissible(p,t,self.pins) and V.vcf_within(self.r,p,t,35):
            self.stats['vcf']+=1;return self.mark(p,('v',tuple(t)))
    def suggest(self,p,rows):
        for row in rows:
            pv=row['pv']
            for j in range(2,len(pv),2):
                q=p+bytes(pv[:j])
                if max(q)>=225 or len(set(q))!=len(q) or len(q)>34:break
                self.hints.setdefault(board(q),{}).setdefault(pv[j],1)
    def options(self,p):
        k=board(p)
        if k in self.pins:return self.pins[k][:1]
        if k in self.action:return self.action[k]
        first=self.first.get(p.hex(),{}).get('rows',[])
        hinted=list(self.hints.get(k,{}))
        weighted=self.threats.get(k,{})
        old=self.choices.get(k.hex());order=[] if old is None else [old]
        forced=shape45.fives(p)
        if not first and not (hinted or weighted) and len(p)<34:
            ms=[420,220,95,55][min(3,(len(p)-self.base)//2)]
            first=self.probe(p,int(ms*self.scale),3)
        self.suggest(p,first);native=[v['move'] for v in first]
        options=list(dict.fromkeys(forced+order+native[:1]+hinted+sorted(weighted,key=weighted.get,reverse=True)+native[1:]))
        self.action[k]=options
        return options
    def probe(self,p,ms,k):
        self.stats['probes']+=1
        rows,tape=self.e.step(p,ms,k)
        for q,b,v,kind in tape:
            if len(q)>34 or v<0:continue
            key=board(q);d=self.threats.setdefault(key,{})
            if v>d.get(b,-1):d[b]=v
        if len(self.threats)>95000:self.threats.clear()
        self.suggest(p,rows)
        return rows
    def solve(self,p,until):
        k=board(p)
        if k in self.memo:return self.memo[k]
        if time.monotonic()>=until or not ok48() or len(p)>34 or V.extends_white_five(p):return
        self.visits+=1
        t=self.already(p) or self.direct(p)
        if t:return t
        if len(p)==34:return
        choices=self.options(p);tried=set();spent=False
        while time.monotonic()<until and len(tried)<(5 if len(p)<=self.base+2 else 3):
            b=next((b for b in choices if b not in tried),None)
            if b is None:
                if spent or k in self.pins:break
                spent=True
                if until-time.monotonic()<.1:break
                fresh=self.probe(p,int(self.scale*(650 if len(p)<=self.base+2 else 185)),4)
                choices=list(dict.fromkeys(choices+[z['move'] for z in fresh]))
                self.action[k]=choices
                continue
            tried.add(b);ws=self.expand(p,b)
            if ws==[]:return self.mark(p,('t',b))
            if not ws:continue
            a=p+bytes([b]);children={};miss=[]
            for w in ws:
                q=a+bytes([w]);child=self.already(q) or self.direct(q)
                if child:children[w]=child
                else:miss.append(w)
            self.parents[a]=(ws,miss)
            rest=until-time.monotonic();stop=until
            if len(p)<=self.base+2 and len(tried)<3 and k not in self.pins:stop=until-max(0,rest)*(.29 if len(tried)==1 else .21)
            for w in miss:
                q=a+bytes([w]);child=self.solve(q,stop)
                if not child:break
                children[w]=child
            if len(children)==4:return self.mark(p,('g',b,tuple(ws),children))
        self.failed.add(k)
    def save(self,p,t):
        require(self.admissible(p) and ok48(),'seed')
        g=V.plan_json(p,t);ids=required(V,g)
        require(all(self.ranks[k][:4]==v for k,v in ids.items()),'rank')
        n=verify(self.r,p,g,4,self.ranks,self.pins,35)
        d=validate(g,ids,self.g.id,35).hex()
        f=OUT48/(d+'.json')
        if not f.exists():
            atomic(f,dict(path=seq(p),profile=self.g.id.hex(),tag=self.h,graph=g,ranks=ids,digest=d,nodes=n,cap=35))
        self.db.execute('INSERT OR IGNORE INTO proof VALUES(?,?,?,?,?)',(self.h,board(p),d,p,n))
        return dict(path=seq(p),digest=d,nodes=n)
    def finish(self,p,t,name):
        rows=[];left=[];used=set()
        if t:
            rows.append(self.save(p,t))
        else:
            for a,(ws,miss) in sorted(self.parents.items(),key=lambda x:len(x[0])):
                if board(a[:-1]) in self.memo:continue
                openw=[w for w in ws if board(a+bytes([w])) not in self.memo]
                if len(a)<=len(p)+3 or len(openw)==1:
                    left.append(dict(after=seq(a),order=list(map(co,ws)),missing=list(map(co,openw))))
                for w in ws:
                    q=a+bytes([w]);k=board(q);v=self.memo.get(k)
                    if not v or k in used or v[0]!='g' or len(rows)>=45:continue
                    used.add(k);rows.append(self.save(q,v))
        z=dict(q=seq(p),elapsed=time.monotonic()-self.start,solved=bool(t),nodes=rows[0]['nodes'] if t else 0,
          visits=self.visits,stats=dict(self.stats),proofs=rows,left=left)
        atomic(J/name/(p.hex()+'.json'),z)
        print('END',name,seq(p),z['nodes'],len(rows),len(left),round(z['elapsed'],2),self.visits,flush=True)
def run_one(job):
    name,p,seconds,scale=job;dest=J/name/(p.hex()+'.json')
    if not ok48() or dest.exists():return
    with unit(p,Forge) as u:
        require(u.admissible(p),'ranked path '+seq(p))
        u.scale=scale;u.base=len(p)
        t=u.solve(p,time.monotonic()+seconds)
        u.finish(p,t,name)
def isolated(job):
    for retry in range(2):
        try:return run_one(job)
        except (RuntimeError,BrokenPipeError,TimeoutError) as err:
            if isinstance(err,RuntimeError) and 'engine exited' not in str(err):raise
            print('transport',retry,seq(job[1]),str(err),flush=True)
            if retry:atomic(J/job[0]/(job[1].hex()+'.deferred'),dict(q=seq(job[1]),error=str(err)))
def batch(name,paths,workers,seconds,scale=1):
    rules();(J/name).mkdir(exist_ok=True)
    with mp.get_context('fork').Pool(workers,maxtasksperchild=2) as pool:
        for _ in pool.imap_unordered(isolated,[(name,q,seconds,scale) for q in paths],chunksize=1):pass
if __name__=='__main__':
    batch('first',targets(),16,53)


