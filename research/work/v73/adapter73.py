"""Proof-search intercept. Keep a compact tactical token until exporting a v49 witness."""
import short70 as mate
from seal73 import checked
from pathlib import Path
import sys
D73=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(D73.parent/'solver-v70/src'))
from recover70 import *
import recover70
DB73=D73/'ranks.sqlite'
def base73():
    safe70()
    require(not (D73/'STOP').exists(),'v73 stopped')
    if not DB73.exists():
        with tempfile.TemporaryDirectory(dir=D73) as td:
            new=Path(td)/'copy.sqlite'
            copy_db(DB70,new)
            try:os.link(new,DB73)
            except FileExistsError:pass
    require(not DB73.samefile(DB70),'unisolated v73')
    f=init66()
    attach65(f,DB73)
    solve50.safe=seal51.live=lambda:live70() and not (D73/'STOP').exists()
    repair51.HOME51=D73
    supplements(f)
    fast55.history={}
    return f

class Certified(Exception):
    """Stop the current OR node once its suggested move has a complete witness."""
    def __init__(self,p,t):self.p,self.t=p,t

class Short:
    __slots__=('token',)
    def __init__(self,token):self.token=token
    # Sprint may ask a sibling for its first move. Never imitate a complete old graph.
    def __getitem__(self,i):
        if i==0:return 'g'
        if i==1:return self.token['b']
        if i==3:return {}
        raise TypeError('call project() at the old certificate boundary')

def continuous(node):
    attacks=[]
    while node['f']!=-3:
        attacks.append(node['b'])
        if node['f']<0:return tuple(attacks)
        node=node['w'][str(node['f'])]

def project(u,p,node):
    """Translate a checked strategy for legacy replay only. Never call a Black search."""
    b=node['b'];pin=u.pins.get(board(p))
    require(not pin or pin[0]==b,'pinned Black move')
    line=continuous(node)
    if line:return ('v',line)
    order=tuple(u.rank8(p,b))
    require(len(order)==len(set(order))==8,'missing projection rank')
    kids={}
    for w in order:
        q=p+bytes([b,w])
        if node['f']==-3 or w==node['f']:
            kids[w]=project(u,q,node['w'][str(w)])
        else:
            require(node['f']>=0 and node['wins']==[node['f']],'uncovered White move')
            kids[w]=('v',(node['f'],))
    return ('g',b,order,kids)

def export(u,p,t):
    seen={};tokens=[]
    def visit(q,x):
        k=rt(q)
        if k in seen:return seen[k]
        if isinstance(x,Short):
            token=x.token;original=bytes.fromhex(token['p'])
            require(k==rt(original) and len(q)==len(original),'bad transposition')
            proof=mate.reopen(original,token)['proof']
            y=project(u,q,proof)
            tokens.append(dict(reached=q.hex(),token=token))
        elif x[0]=='g':
            _,b,ws,children=x
            y=('g',b,ws,{w:visit(q+bytes([b,w]),children[w]) for w in ws})
        else:y=x
        seen[k]=y
        return y
    return visit(p,t),tokens

class ShortWorker(Linear):
    cap=100000
    def task50(self,p,sec,ms):
        self.checked=set();self.tried70=set();self.leaves70=[];self.exports70=[]
        data=super().task50(p,sec,ms)
        data.update(short=self.leaves70,exports=self.exports70,version=mate.VERSION)
        return data
    def probe70(self,p,end,hint=-1,locked=-1,limit_ply=10):
        if len(p)>34 or time.monotonic()>=end or V.extends_white_five(p):return
        k=rt(p)
        if locked>=0:
            if (k,locked,limit_ply) in self.checked:return
            self.checked.add((k,locked,limit_ply))
            self.counts['reported']+=1
        else:
            if k in self.tried70:return
            self.tried70.add(k)
        pin=self.pins.get(board(p))
        if pin:hint=pin[0]
        if not 0<=hint<225 or hint in p:hint=-1
        start=time.monotonic()
        limit=self.cap if end-start>=.45 else min(self.cap,6000)
        self.counts['short_calls']+=1
        try:z=checked(p,budget=limit,mode=2,hint=hint,limit=limit_ply,locked=locked)
        except ValueError as exc:
            if str(exc)!='invalid prefix':raise
            self.counts['invalid_prefix']+=1
            return
        self.counts['short_us']+=int(1e6*(time.monotonic()-start))
        if z['status']!='WIN':
            self.counts['short_cutoff']+=z['stats']['cutoff']
            return
        if pin and z['b']!=pin[0]:
            self.counts['pin_fallback']+=1
            return
        self.counts['sealed_us']+=z['checked']['us']
        token=z['token']
        if locked>=0:
            require(token['b']==locked and token['d']<=limit_ply,'report mismatch')
            self.counts['checked_mate']+=1
        self.counts['short_hits']+=1
        self.counts['short_'+str(z['d'])]+=1
        self.leaves70.append(token)
        t=Short(token)
        self.memo[k]=t
        return t
    def solve(self,p,end):
        known=self.lookup(p)
        if known:return known
        t=self.probe70(p,end)
        if t:
            self.counts['short_root']+=1
            return t
        return super().solve(p,end)
    def visit(self,p,end,donor,pv,depth):
        known=self.lookup(p)
        if known:return known
        if depth and self.edges.get(p[:-1],{}).get('only') is not None:
            require(self.edges[p[:-1]]['only']==p[-1],'searched non-blocking reply')
        t=self.probe70(p,end,pv[0] if pv else -1)
        if t:return t
        try:return super().visit(p,end,donor,pv,depth)
        except Certified as hit:
            if hit.p!=p:raise
            return hit.t
    def probe(self,p,ms):
        rows=super().probe(p,ms)
        for row in rows:
            value=str(row.get('eval',''))
            if not value.startswith('+M') or not value[2:].isdigit():continue
            d=int(value[2:])
            if d<1 or d>min(10,35-len(p)):continue
            t=self.probe70(p,self.end,locked=row['move'],limit_ply=d)
            if t:raise Certified(p,t)
        return rows
    def issue(self,p,t):
        if not self.leaves70:return super().issue(p,t)
        start=time.monotonic()
        y,tokens=export(self,p,t)
        c=super().issue(p,y)
        self.exports70.append(dict(p=p.hex(),legacy=c['digest'],tokens=tokens))
        self.counts['export_us']+=int((time.monotonic()-start)*1e6)
        return c

def dispatch70(f,name,qs,sec,n,bot=ShortWorker):
    safe70()
    require(qs and len(set(map(rt,qs)))==len(qs),'duplicate job')
    solve50.Adaptive=bot
    dest=D73/name
    for i in range(3):
        if (dest/'summary.json').exists():break
        try:work(f,str(dest),qs,{},sec,1200,n)
        except (TimeoutError,BrokenPipeError,RuntimeError) as e:
            print('RETRY',e,flush=True);safe70()
    require(read(dest/'summary.json')['complete'] and read(dest/'plan.json')['tasks']==[q.hex() for q in qs],'batch failed')
    stats=Counter()
    for doc in pack(str(dest)):
        if bot==ShortWorker:
            require(doc['version']==mate.VERSION,'changed tactical build')
            for report in doc['exports']:
                require(report['legacy'] in {c['digest'] for c in doc['proofs']},'missing replay')
            if doc['counts'].get('short_root'):
                require(doc['closed'] and not doc['gaps'] and len(doc['short'])==1 and
                        not doc['counts'].get('black') and len(doc['proofs'])==1,'search expanded a hit')
        stats.update(doc['counts'])
    print('COUNTS',name,dict(stats),flush=True)
    safe70()
    return stats

def pilot70(name,n,bot=ShortWorker):
    f=base73()
    f.trees.clear()
    sample=read(D73/'src/sample-extra.json')
    order=[i+j*30 for i in range(30) for j in range(3)]
    qs=[bytes.fromhex(sample[i]['p']) for i in order[:n]]
    stats=dispatch70(f,name,qs,3,min(10,n),bot)
    if bot==ShortWorker:require(stats['short_root']+stats['checked_mate']==n,'unresolved test')
if __name__=='__main__':
    pilot70(sys.argv[1],int(sys.argv[2]),Linear if 'before' in sys.argv[3:] else ShortWorker)
