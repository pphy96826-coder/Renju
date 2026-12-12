"""Width-eight bounded OR/AND proof builder. Replay before exporting any positive match."""
from pilot50 import *
import collections,contextlib
def select(p,acts):
    return sorted(acts,key=lambda d:(bool(d['miss']),d['estimate']>35-len(p), (d['estimate'] if d['estimate']<150 else 50)+0.7*len(d['miss']),d['estimate']))
def estimate(row):
    a=score(row)
    return a if a<100 else 100
def actof(v):
    return (v['b'],v['ws'],v.get('estimate',100))
def query(u,p,ms):
    result=u.query(p,ms,3)
    return list(u.native.last_rows) if result else []
class Adaptive(Local8):
    def tryaction(self,p,b,v):
        info=step(self,p,b)
        if info is None:return
        info['estimate']=v
        if info.get('terminal'):return info
        self.edges[p+bytes([b])]=info
        return info
    def solve(self,p,end):
        if time.monotonic()>=end or len(p)>34 or V.extends_white_five(p):return
        k=rt(p)
        t=self.direct(p)
        if t:return t
        if len(p)>=34 or k in self.failed:return
        self.counts['black_nodes']+=1
        if self.counts['black_nodes']%70==0:require(safe(),'stopped')
        src=self.pins.get(board(p));h=self.hints[k];strong=[b for b in sorted(h,key=h.get,reverse=True) if h[b]>15000]
        replies=self.suggest.get(k)
        ms=self.ms if len(p)==self.depth else max(80,min(self.ms//2,540 if len(p)<17 else 220))
        if src:rows=[(src[0],0)]
        elif replies:rows=[(o['b'],o.get('estimate',100)) for o in select(p,replies)]
        else:
            if strong and len(p)>self.depth+2 and (len(p)-self.depth)%6:rows=[(b,35-len(p)) for b in strong[:2]]
            else:
                q=query(self,p,ms)
                rows=[(x['move'],score(x)) for x in q]
                if (not rows or rows[0][1]>35-len(p)) and len(p)<=self.depth+4 and (end-time.monotonic())>1.3:
                    q2=query(self,p,ms*3)
                    rows=[(x['move'],score(x)) for x in q2]+rows
                    self.counts['reprobe']+=1
                rows.extend((b,101) for b in strong[:2])
        tested=set();opts=[]
        def check(rows):
            for b,v in rows:
                if b in tested:continue
                if len(tested)>=4:break
                tested.add(b);act=self.tryaction(p,b,v)
                if not act:continue
                if not act['miss']:
                    if act.get('terminal'):t=('t',b)
                    else:t=('g',b,tuple(act['ws']),{w:self.lookup(p+bytes([b,w])) for w in act['ws']})
                    self.memo[k]=t;return t
                opts.append(act)
                if (act['estimate']<100 and len(act['miss'])<=1) or (len(opts)>=2 and len(p)>self.depth+2):break
        t=check(rows)
        if t:return t
        if not src and len(tested)<3 and not opts and end>time.monotonic():
            t=check([(v['move'],score(v)) for v in query(self,p,ms)])
            if t:return t
        opts=select(p,opts)
        while opts and time.monotonic()<end:
            info=opts.pop(0);b=info['b'];a=p+bytes([b]);children={};ws=info['ws']
            until=end
            if opts and not src and len(p)<=self.depth+2:until-=max(0,end-time.monotonic())*.24
            for w in ws:
                q=a+bytes([w]);z=self.lookup(q) or self.solve(q,until)
                if not z:break
                children[w]=z
            if len(children)==8:
                t=('g',b,tuple(ws),children);self.memo[k]=t;return t
        if time.monotonic()<end-.04:self.failed.add(k)
    def task50(self,p,sec,ms):
        now=time.monotonic();self.ms=ms;self.depth=len(p);self.edges={};self.counts=Counter();self.failed.clear()
        t=self.solve(p,now+sec)
        proofs=[];saved=set();gaps=[]
        if t:proofs.append(self.issue(p,t))
        else:
            for a,d in sorted(self.edges.items(),key=lambda x:len(x[0])):
                if self.lookup(a[:-1]):continue
                missing=[]
                for w in d['ws']:
                    q=a+bytes([w]);child=self.lookup(q)
                    if not child:missing.append(w)
                    elif child[0]=='g' and rt(q) not in saved and rt(q) not in repair8.forest.trees:
                        proofs.append(self.issue(q,child));saved.add(rt(q))
                gaps.append(dict(a=a.hex(),ws=d['ws'],miss=missing,value=d['estimate']))
        return dict(path=p.hex(),closed=bool(t),proofs=proofs,gaps=gaps,counts=dict(self.counts),seconds=round(time.monotonic()-now,4))
def runjob(p):
    f=OUT/(p.hex()+'.json.gz')
    if f.exists():
        doc=json.loads(gzip.decompress(f.read_bytes()))
        require(doc['profile']==repair8.profile.hex() and doc['path']==p.hex(),'cached task')
    else:
        require(safe(),'stopped')
        with tempfile.TemporaryDirectory(dir=U) as td:
            u=Adaptive(td)
            try:
                u.suggest=suggest
                doc=u.task50(p,SEC,MS);doc['profile']=repair8.profile.hex()
                blob=gzip.compress(js(doc).encode(),compresslevel=3,mtime=0)
                tmp=f.with_suffix('.tmp');tmp.write_bytes(blob);tmp.replace(f)
            finally:u.close()
    print('RESULT',seq(p),int(doc['closed']),len(doc['proofs']),doc['seconds'],doc['counts'].get('black',0),flush=True)
    return Counter(tasks=1,solved=int(doc['closed']),certificates=len(doc['proofs']),nodes=sum(g['nodes'] for g in doc['proofs']),queries=doc['counts'].get('black',0))
def work(f,label,todo,choices,sec,ms,n):
    global OUT,SEC,MS,suggest
    OUT=U/label;SEC=sec;MS=ms;suggest=choices
    OUT.mkdir(exist_ok=True)
    require(len(set(map(rt,todo)))==len(todo),'duplicate targets')
    spec=dict(tasks=[p.hex() for p in todo],secs=sec,ms=ms,workers=n,profile=ident8())
    with (OUT/'lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_NB|fcntl.LOCK_EX)
        if (OUT/'plan.json').exists():require(read(OUT/'plan.json')==spec,'plan mismatch')
        else:atomic(OUT/'plan.json',spec)
        start=time.monotonic();counts=Counter()
        print('QUEUED',label,len(todo),flush=True)
        with mp.get_context('fork').Pool(n,maxtasksperchild=8) as pool:
            for c in pool.imap_unordered(runjob,todo,chunksize=1):
                counts+=c
                if not safe():break
        summary=dict(stats=counts,complete=counts['tasks']==len(todo),seconds=time.monotonic()-start)
        atomic(OUT/'summary.json',summary);print('BATCH',summary,flush=True)
def pack(label):
    folder=U/label
    require(read(folder/'summary.json')['complete'],'incomplete '+label)
    for h in read(folder/'plan.json')['tasks']:
        x=json.loads(gzip.decompress((folder/(h+'.json.gz')).read_bytes()))
        require(x['path']==h and x['profile']==repair8.profile.hex(),'bad task')
        yield x
if __name__=='__main__':
    f=faster();d=read(U/'level8.json')
    v={rt(bytes.fromhex(x['p'])):x['options'] for x in d}
    todo=sorted((bytes.fromhex(x['p']) for x in d),key=lambda q:(co(q[1])!='F10',q))
    work(f,'first',todo,v,17,1050,14)
