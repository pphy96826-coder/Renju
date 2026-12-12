"""Move entire H11 continuations across changed White stones. Every success goes through full non-pass replay."""
from h11survey import *
import h11survey, functools,tempfile
sys.path.insert(0,str(W/'graph-v43'/'src'))
import closure43 as cl
from stage import Referee,check_action
from trial57 import expand
from functools import lru_cache
def initialize():
    global idx,rows,g,starts,solved,pins,pool
    g=source();starts=paths(g);pins=V.proof_pins(True)
    idx=json.loads((D/'h11-judge/index.json').read_bytes())
    require(idx['id']==ID and idx['referee']==sha(Path('course-proof').read_bytes()),'identity')
    solved=set(idx['solved']);rows={};pool=defaultdict(list)
    for k,d in enumerate(idx['parts']):
        raw=(D/'h11-judge'/(str(k)+'.gz')).read_bytes();require(sha(raw)==d,'hash')
        for row in json.loads(gzip.decompress(raw))['rows']:rows[row[0]]=row
    for i in sorted(solved):
        p=starts[i];pool[bytes(sorted(p[::2]))].append((i,frozenset(p[1::2])))
@lru_cache(None)
def weight(i):
    return 1+sum(weight(k) for w,k in rows[i][2])
def choices(p):
    white=set(p[1::2]);by=defaultdict(list)
    for i,y in pool.get(bytes(sorted(p[::2])),[]):
        d=len(y-white)
        if d>2:continue
        b=g['nodes'][i]['black']
        if b in p:continue
        by[b].append((d,weight(i),i))
    def key(b):
        items=by[b];best=min(items)
        return best[0],best[1],-len(items),b
    return [(b,[k for _,_,k in sorted(by[b])]) for b in sorted(by,key=key)[:4]]
def hints(src):
    freq=Counter()
    for i in src:
        for t,h in rows[i][1]:freq[tuple(t)]+=int(h,16).bit_count()
    return [list(t) for t,_ in freq.most_common(12)]
def area_ok(q,t):
    if len(q)+2*len(t)-1>35 or not t:return False
    for m in t:
        if m in q or not V.in_area(m,q):return False
        q+=bytes([m])
    return True
class Rebuild:
    def __init__(self):
        self.r=Referee();self.proc=subprocess.Popen([str(W/'solver-v46'/'discover')],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.e=None
    def close(self):
        self.r.close();self.proc.stdin.close();self.proc.stdout.close();self.proc.wait(timeout=12)
        if self.e:self.e.close()
    def rank(self,p):
        if not self.e:self.e=V.Deep(V.BINDIR/'pbrain-rapfi');self.e.game_ply_cap=35
        try:
            rows=self.e.query(p,6 if len(p)==self.start else 3,ms=1450 if len(p)==self.start else 480,max_node=3000000,allowed=[w for w in range(225) if w not in p and V.in_area(w,p)])
        except (RuntimeError,TimeoutError,BrokenPipeError):
            self.e.close();self.e=None;self.stats['engine_restart']+=1;return []
        self.stats['query']+=1
        if len(p)<=10:print('MOVES',p.hex(),[(x['move'],x['eval']) for x in rows],flush=True)
        for r in rows:
            pv=r.get('pv') or []
            if pv and pv[0]==r['move']:
                for i in range(2,len(pv),2):
                    self.plan.setdefault(board(p+bytes(pv[:i])),pv[i])
        return [(r['move'],[]) for r in rows]
    def node(self,p,b,src,depth):
        if b in p or not V.in_area(b,p) or len(p)>=34:return
        k=board(p)
        if k in pins and pins[k][0]!=b:return
        replies=check_action(self.r,p,b)
        if not replies:return
        a=p+bytes([b]);self.stats['move']+=1
        self.proc.stdin.write(js(dict(path=list(a),lines=hints(src),budget=9,rescue=96))+b'\n');self.proc.stdin.flush()
        data=json.loads(self.proc.stdout.readline());require('error' not in data,'bad native operation')
        if len(p)<=12:print('EDGE',p.hex(),b,len(data.get('missing',[])),data.get('counter'),data.get('missing',[])[:12],flush=True)
        if 'counter' in data:return
        missing=data['missing'];groups=defaultdict(int)
        if len(missing)>18:return
        for v,j in data['hits']:
            t=data['lines'][j];q=a+bytes([v]);kk=board(q)
            if (kk in pins and pins[kk][0]!=t[0]) or not area_ok(q,t):missing.append(v);continue
            groups[tuple(t)]|=1<<v
        sub={}
        for v in missing:
            q=a+bytes([v]);kk=board(q)
            t=self.r.ask(q,lines=[],search=True).get('vcf')
            if t and (kk not in pins or pins[kk][0]==t[0]) and area_ok(q,t) and V.vcf_within(self.r,q,t,35):
                groups[tuple(t)]|=1<<v;self.stats['native']+=1;continue
            z=self.solve(q,depth+1)
            if not z:
                if len(p)<=12:print("CUT",p.hex(),b,v,flush=True)
                return
            sub[str(v)]=z
        self.stats['built']+=1
        return dict(black=b,groups=[[list(t),hex(h)] for t,h in groups.items()],subs=sub)
    def solve(self,p,depth):
        k=board(p)
        if k in self.memo:return self.memo[k]
        if depth>12 or self.stats['move']>=700 or time.monotonic()>self.dead:return
        self.memo[k]=None
        seen=set()
        for j in range(3):
            if time.monotonic()>self.dead:return
            if not j:cand=[(pins[k][0],[])] if k in pins else [(self.plan[k],[])] if k in self.plan else []
            elif (j==1)==(depth<=1):cand=self.rank(p) if self.stats['query']<150 else []
            else:cand=choices(p)
            for b,src in cand:
                if b in seen or self.stats['move']>=700:continue
                seen.add(b);z=self.node(p,b,src,depth)
                if z:
                    self.memo[k]=z
                    if not depth and src:self.stats['from_tree']+=1
                    return z
    def task(self,p):
        self.dead=time.monotonic()+85;self.plan={};self.start=len(p);self.memo={};self.stats=Counter()
        t=self.solve(p,0)
        if not t:return dict(path=list(p),done=False,stats=self.stats)
        doc=expand(p,t)
        n=cl.verify(doc,True)
        require(n==len(doc['nodes']),'verification error')
        return dict(path=list(p),done=True,tree=t,count=n,digest=sha(cl.js(doc)),stats=self.stats)
def chunk(batch):
    engine=Rebuild();stats=Counter()
    try:
        for p in batch:
            require(live(),'STOP')
            f=dest/(p.hex()+'.gz')
            if f.exists():r=json.loads(gzip.decompress(f.read_bytes()))
            else:
                r=engine.task(p)
                print('OUTCOME',p.hex(),r['done'],r['stats'],flush=True)
                save(f,gzip.compress(js(r),mtime=0))
            require(r['path']==list(p),'path error')
            stats.update(tasks=1,done=int(r['done']),nodes=r.get('count',0));stats.update(r['stats'])
        return stats
    finally:engine.close()
def main():
    global dest
    initialize();ids=[40212,16188]
    dest=D/'trace';dest.mkdir(exist_ok=True)
    seq=[]
    for i in ids:
        a=starts[i]+bytes([g['nodes'][i]['black']]);need=rows[i][3]
        require(len(a)==7 and len(need)==210 and len(rows[i][2])==8 and not rows[i][1] and all(j in solved for w,j in rows[i][2]),'scope')
        seq.extend(a+bytes([w]) for w in sorted(need,key=lambda v:V.rate(v,a),reverse=True))
    seq=[p for p in seq if not json.loads(gzip.decompress((D/'spread'/(p.hex()+'.gz')).read_bytes()))['done']]
    require(len(seq)==14,'failed set')
    targets=["70438e5f7f617e60ac9d628c807d6e5e5dae","70438e5f7f617e355160ac9d628c807d6e5e5dae","70438e5f7f617e516d273581715e606f","70438e427e4140356245448c8053","70438e427e41405f8c45449a808f","70438e237f618d335313039b8f908062","70438e427e44416f6e45469e7d62","70438e5f7f617e5e628c807d9dac6e605dae"]
    seq=[bytes.fromhex(x) for x in targets]+seq
    seq=[p for p in seq if not json.loads(gzip.decompress((D/'rescue'/(p.hex()+'.gz')).read_bytes()))['done']]
    require(len(seq)==2,'residual')
    require(len(set(seq))==len(seq),'duplicate sequence')
    print('SEQUENCES',len(seq),'UNIQUE',len(set(map(board,seq))),flush=True)
    save(dest/'plan.json',js(dict(ids=ids,source=SOURCE,paths=[p.hex() for p in seq])))
    stats=Counter();start=time.monotonic()
    with mp.get_context('fork').Pool(2) as workers:
        for j,c in enumerate(workers.imap_unordered(chunk,[seq[k:k+1] for k in range(len(seq))],chunksize=1)):
            stats.update(c)
            if j%1==0:print('EXTENDED',stats,time.monotonic()-start,flush=True)
    save(dest/'summary.json',js(dict(stats=stats,seconds=time.monotonic()-start)))
    print('END SPREAD',stats,flush=True)
if __name__=='__main__':main()





