"""Fuzzy transfer from the four highest ranked siblings. All branches are re-expanded on the destination."""
from load60 import *
from transfer50 import move
import dead59 as tactic
from solve50 import Adaptive
import repair8
from functools import lru_cache
def distance(a,b):
    return max(abs(a%15-b%15),abs(a//15-b//15))
@lru_cache(50000)
def white(p):
    return frozenset(p[1::2])
def valid_line(u,p,t):
    return (t and len(p)+2*len(t)-1<=35 and repair8.admissible(p,t,u.pins))
class Borrow(Adaptive):
    def solve(self,p,end):
        self.till=end;self.sent=set();self.nodes=0
        ranked=sources(repair8.forest,p)
        pool=[(p[:-1]+bytes([v]),t,i) for i,v,t in ranked if t]
        self.counts['available']=len(pool)
        if not pool:return
        require(not self.lookup(p),'already done')
        return self.walk(p,pool,0)
    def walk(self,p,pool,depth):
        hit=self.lookup(p)
        if hit:return hit
        if time.monotonic()>self.till or self.nodes>=48 or depth>11 or len(p)>34:return
        if not pool:return
        if tactic.exclude(p):
            self.counts['avoid_double']+=1;return
        force=tactic.block(p)
        k=rt(p);pin=self.pins.get(board(p))
        proposed=defaultdict(list);lines=[]
        for q,t,i in pool:
            if not t:continue
            b=move(t)
            if b in p or (pin and pin[0]!=b) or (force is not None and b!=force) or not V.in_area(b,p):continue
            require(set(p[::2])==set(q[::2]),'color mismatch')
            diff=len(white(p)-white(q))
            if diff>2:continue
            if t[0]=='v' and valid_line(self,p,t[1]):lines.append(list(t[1]))
            proposed[b].append((q,t,i,diff))
        if lines:
            ans=self.r.ask(p,lines=lines,search=False).get('vcf')
            if ans in lines and V.vcf_within(self.r,p,ans,35):
                hit=('v',tuple(ans));self.memo[k]=hit;self.counts['line_ok']+=1;return hit
        if len(p)>=34:return self.direct(p)
        def order(b):
            group=proposed[b]
            return (min(x[3] for x in group),-len(set(x[2] for x in group)),min(x[2] for x in group),b)
        for b in sorted(proposed,key=order)[:(4 if not depth else 2)]:
            if (k,b) in self.sent:continue
            if time.monotonic()>self.till or self.nodes>=48:return
            self.sent.add((k,b));self.nodes+=1
            via=proposed[b]
            self.counts['root_attempt' if not depth else 'continued']+=1
            a=p+bytes([b]);children=[];quick=Counter()
            for q,t,i,diff in via:
                if t[0]=='g':
                    for j,w in enumerate(t[2]):
                        sub=t[3][w]
                        children.append((q+bytes([b,w]),sub,i,w,j))
                        if sub[0]=='v':quick[sub[1]]+=1
                elif t[0]=='v' and len(t[1])>1:quick[tuple(t[1][1:])]+=1
            tag=bytes(sorted(a[::2]))
            self.lines[tag]=[list(z) for z,c in quick.most_common(6)]+self.lines[tag][:6]
            d=self.tryaction(p,b,35-len(p))
            if not d:continue
            if d.get('terminal'):
                z=('t',b);self.memo[k]=z;return z
            self.counts['tactical_or_exact']+=8-len(d['miss'])
            if tactic.refutes(p,b,d['miss']) is not None:
                self.counts['bad_branch']+=1;continue
            for w in d['miss']:
                q=a+bytes([w])
                if self.lookup(q):continue
                if time.monotonic()>self.till:break
                ranked=[]
                for origin,sub,i,v,j in children:
                    diff=len(white(q)-white(origin))
                    if diff>2:continue
                    ranked.append(((diff,v!=w,distance(v,w),j,i),origin,sub,i))
                ranked.sort(key=lambda x:x[0]);top=ranked[:10]
                if top:
                    self.counts['same_reply' if not top[0][0][1] else 'edited_reply']+=1
                    self.walk(q,[(r,t,i) for _,r,t,i in top],depth+1)
            kids={w:self.lookup(a+bytes([w])) for w in d['ws']}
            if all(kids.values()):
                z=('g',b,tuple(d['ws']),kids);self.memo[k]=z
                self.counts['subtree' if depth else 'root_tree']+=1
                return z
def study():
    f=restore60();warm(f)
    rows=[]
    for p,i in targets():
        if i<4:continue
        source=[dict(rank=j+1,white=w,black=move(t),kind=t[0]) for j,w,t in sources(f,p) if t]
        rows.append(dict(p=p.hex(),rank=i+1,sources=source))
    rows.sort(key=lambda r:sha(b'borrow-60'+bytes.fromhex(r['p'])))
    require(len(rows)==80 and len({rt(bytes.fromhex(z['p'])) for z in rows})==80,'cohort')
    layout=dict(base=HASH59,profile=ident8(),parts=[rows[::2],rows[1::2]])
    spec=HOME60/'sample.json'
    if not spec.exists():atomic(spec,layout)
    require(read(spec)==layout,'sample changed')
    for j,engine in enumerate([Borrow,Tape,Tape,Borrow]):
        locked60();name='trial-'+str(j);folder=HOME60/name
        todo=[bytes.fromhex(r['p']) for r in layout['parts'][j//2]]
        db=HOME60/(name+'.sqlite')
        if not db.exists():copy_db(DB59,db)
        repair8.STORE=seed50.stitch8.STORE=db;solve50.Adaptive=engine
        if not (folder/'summary.json').exists():work(f,str(folder),todo,{},8,450,12)
        summary=read(folder/'summary.json');require(summary['complete'] and read(folder/'plan.json')['tasks']==[q.hex() for q in todo],'incomplete')
        effects=Counter()
        for x in pack(str(folder)):
            effects.update(x['counts']);effects['partial']+=int(not x['closed'] and bool(x['proofs']))
        print('TRIAL',j,engine.__name__,summary,effects,flush=True)
    print('END TRANSFER',flush=True)
if __name__=='__main__':study()

