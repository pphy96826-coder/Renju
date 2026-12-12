"""Search graph: share D4-coloured positions. No skipping of real White moves."""
from light80 import *
from dataclasses import dataclass
from math import log2
from long78.split import subgraph
from flow import TABLE
def legal(a):
    q=a[:-1];b=a[-1]
    if b in q or not(area(q)>>b)&1 or not guard(q,b)or len(a)>35:return None
    B,W=mask(q[::2]),mask(q[1::2])
    st=judge(B,W,b)[0]
    if st==FIVE:return 0
    if st!=OK or len(a)>33:return None
    B|=1<<b
    if completions(W,B,False):return None
    m=ALL&~(B|W);ep=completions(B,W)
    if ep:m=ep if ep.bit_count()==1 else 0
    return m
def rot(p,q):
    i=quickcanon(p)[1];j=quickcanon(q)[1]
    return TABLE[i][j]
@dataclass
class Arc:
    a:bytes
    z:object
    holes:dict
    tag:str
    def __repr__(self):return seq(self.a)+'/'+str(len(self.holes))
def isgood(p):
    a,z=p
    return z and z['misses']<=14
class Graph:
    def __init__(self):
        self.d,self.roots=targets()
        self.weights=Counter(map(code,self.d))
        self.rk={};self.leaf={};self.edges=defaultdict(dict);self.reach={};self.tried=set();self.rated=set();self.trials=Counter();self.scanned=set()
        self.access=Counter();self.prior=defaultdict(dict);self.changed=0
    def add(self,q,t,tag):
        k=code(q)
        if t and len(q)+t[-1][1]<=35 and (k not in self.leaf or (len(t),t[-1][1])<(len(self.leaf[k][1]),self.leaf[k][1][-1][1])):self.leaf[k]=q,t,tag
    def op(self,a,z,tag,force=False):
        p=a[:-1];u=code(p);k=code(a)
        self.scanned.add((u,k))
        if not force and (not z or z['misses']>14):return
        m=legal(a)
        if m is None:return
        holes={}
        if z:
            for w,t in z['exceptions']:
                if m>>w&1 and not t:
                    q=a+bytes([w]);holes[code(q)]=q
        else:
            for w in bits(m):
                q=a+bytes([w]);holes[code(q)]=q
        prev=self.edges[u].get(k)
        if prev and len(prev.holes)<=len(holes):return
        self.edges[u][k]=Arc(a,z,holes,tag)
        if z:
            for w,t in z['exceptions']:
                if t:self.add(a+bytes([w]),t,tag)
    def rate(self,rows):
        for h,ls in rows.items():
            q=bytes.fromhex(h);k=code(q)
            if ls or k not in self.rk:self.rk[k]=q,ls
    def ranking(self,q):
        k=code(q)
        if k not in self.rk:return []
        p,rows=self.rk[k];t=T[rot(p,q)]
        return [t[r[0]]for r in rows]
    def val(self,k):
        a=self.rk.get(k)
        if a and a[1]:return max(evaluation(r[1]) for r in a[1])
        return 500
    def load(self):
        for f in ('extra','hard','scouts','bonus'):
            for h,t in fetch(f).items():self.add(bytes.fromhex(h),t[0] if f=='scouts'else t,f)
        for f in ('r0','r1'):self.rate(take(f))
        for f in ('p0','p1'):
            for h,z in take(f).items():self.op(bytes.fromhex(h),z,f)
        for f in ('w0','s0','w1'):
            if (P/(f+'.json.gz')).exists():
                for h,t,c in take(f):
                    q=bytes.fromhex(h);self.tried.add(code(q));self.add(q,t,f)
        for path in sorted(P.glob('turn*.json.gz')):self.update(read(path))
        self.refresh();return self
    def update(self,rec):
        tag=rec['tag']
        self.rate(rec['rk'])
        for h,z,f in rec['edges']:self.op(bytes.fromhex(h),z,tag,f)
        for h,t,*_ in rec['witnesses']:
            q=bytes.fromhex(h);self.tried.add(code(q));self.add(q,t,tag)
        for h in rec['visits']:self.trials[code(bytes.fromhex(h))]+=1
    def refresh(self):
        self.reach=dict(self.leaf)
        self.choices={};self.open={}
        for u in sorted(self.edges,key=len,reverse=True):
            if u in self.reach:continue
            actions=[]
            for a in self.edges[u].values():
                children={k:q for k,q in a.holes.items()if k not in self.reach}
                if not children:
                    self.reach[u]=a;break
                actions.append((a,children))
            if u not in self.reach:self.choices[u]=actions
        self.open={k:q for k,q in self.roots.items()if k not in self.reach}
    def stats(self):
        c=Counter(name(q[1])for q in self.d if code(q)not in self.reach)
        return len(self.open),sum(c.values()),dict(c)
    def export(self,tag,roots=None):
        roots=[q for q in self.d if code(q)in self.reach]if roots is None else roots
        grouped=defaultdict(list);visited=defaultdict(set)
        for q in roots:
            w=name(q[1]);seen=visited[w];rows=grouped[w]
            def out(q,seed=None,origin='guide'):
                k=key(q)
                if k in seen:return
                seen.add(k)
                if seed is not None:t=seed;tag=origin
                else:
                    found=self.reach[code(q)]
                    if isinstance(found,Arc):
                        a,z=found.a,found.z
                        i=rot(a[:-1],q);b=T[i][a[-1]]
                        x=q+bytes([b]);m=legal(x);need(m is not None,'bad arc')
                        rows.append([x.hex(),None,found.tag])
                        if z:
                            ex={T[i][r]:move_tree(t,i) if t else None for r,t in z['exceptions']}
                            gd=move_tree(z['guide'],i)
                        for v in bits(m):
                            child=x+bytes([v])
                            st=ex.get(v,gd)if z else None
                            out(child,st,found.tag+'-local')
                        return
                    a,t,tag=found
                    t=move_tree(t,rot(a,q))
                if t[-1][1]<=19:rows.append([q.hex(),t,tag]);return
                b,d,f,*args=t[-1];a=q+bytes([b])
                rows.append([a.hex(),None,tag])
                need(f>=0 or f==-3,'long shape')
                child={};ex=dict(zip(args[1::2],args[2::2]))
                for v in bits(legal(a)):
                    j=ex.get(v,args[0])
                    if j not in child:child[j]=subgraph(t,j)
                    out(a+bytes([v]),child[j],tag)
            out(q)
        doc=dict(tag=tag,claims=[q.hex()for q in roots],proofs=grouped)
        save('draft'+tag,doc)
        print('DRAFT',tag,len(roots),sum(map(len,grouped.values())),flush=True)
if __name__=='__main__':
    g=Graph().load()
    print(g.stats(),len(g.reach),len(g.edges))
    for L in [4,6,8]:
        print('nodes',L,Counter(min(len(x)for a,x in v)for k,v in g.choices.items()if len(k)==L+1 and v),flush=True)
    g.export('0')
