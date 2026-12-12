"""Threshold DF-PN for a bounded Black portfolio. Exhaustion is local, never a loss certificate."""
from graph43 import *
INF=10**9
class Node:
    def __init__(self,p):
        self.p=p;self.black=len(p)%2==0;self.k=board(p)
        self.pn=self.dn=1;self.children=None;self.t=None;self.effort=0;self.weight=0
    def seal(self,t):
        self.pn,self.dn,self.t=0,INF,t
    def stop(self):
        self.pn,self.dn=INF,0
    def update(self):
        if not self.children:return
        if self.black:
            self.pn=min(x.pn for x in self.children.values())
            self.dn=min(INF,sum(x.dn for x in self.children.values()))
            if not self.pn:
                # The same after-Black position may be reached by playing a
                # different last stone. Its AND children are shared. The incoming
                # Black move belongs to THIS OR edge, not the AND sample path.
                b,child=next((b,x) for b,x in self.children.items() if not x.pn)
                require(b not in self.p and board(self.p+bytes([b]))==child.k,'bad OR edge')
                self.seal(('g',b,tuple(child.children),{w:x.t for w,x in child.children.items()}))
        else:
            self.pn=min(INF,sum(x.pn for x in self.children.values()))
            self.dn=min(x.dn for x in self.children.values())
            if not self.pn:self.seal(('g',self.p[-1],tuple(self.children),{w:x.t for w,x in self.children.items()}))
    def pick(self,phi,delta):
        if self.black:
            z=sorted(self.children.values(),key=lambda x:(x.pn,x.weight,x.effort))
            a=z[0];second=z[1].pn if len(z)>1 else INF
            return a,min(phi,second+1),min(INF,delta-self.dn+a.dn)
        z=sorted(self.children.values(),key=lambda x:(x.dn,-x.weight,x.effort))
        a=z[0];second=z[1].dn if len(z)>1 else INF
        return a,min(INF,phi-self.pn+a.pn),min(delta,second+1)

def threshold(n,phi,delta,expand,remaining):
    if not remaining() or not n.pn or not n.dn:return
    if n.children is None:
        n.effort+=1;expand(n)
    n.update()
    while n.children and n.pn<phi and n.dn<delta and remaining():
        a,x,y=n.pick(phi,delta)
        require(x>a.pn and y>a.dn,'invalid threshold')
        threshold(a,x,y,expand,remaining)
        n.effort+=1;n.update()

def transplant(s,q,t,budget,stats):
    # Same Black strategy on a changed White square. Recompute every defense.
    if budget[0]<=0 or time.monotonic()>=s.dead or len(q)>=s.max_ply:return
    budget[0]-=1
    if t[0]=='v':return s._check(q,[t[1]])
    if t[0]=='f':return
    b=t[1];pin=s.h.get(board(q))
    if (pin and pin[0]!=b) or b in q or not V.in_area(b,q):return
    rs=check_action(s.r,q,b)
    if rs is None:return
    if not rs:return ('t',b)
    if len(q)+3>s.max_ply or t[0]!='g':return
    a=q+bytes([b]);allowed=[w for w in rs if V.in_area(w,a)]
    order=s.get_rank(a,allowed)
    if len(order)!=min(s.width,len(allowed)) or not order:return
    sub={}
    for w in order:
        child=a+bytes([w]);z=s.memo.get(board(child))
        if not z and w in t[3]:z=transplant(s,child,t[3][w],budget,stats)
        if not z:
            opts=[j[1] for j in t[3].values() if j[0]=='v']
            if opts:z=s._check(child,opts)
        if not z:
            for alt in t[3].values():
                if alt[0]!='g' or alt is t[3].get(w):continue
                z=transplant(s,child,alt,budget,stats)
                if z:break
        if not z:return
        sub[w]=z
    return ('g',b,tuple(order),sub)

def migrate(s,q,t,budget,stats):
    if t[0]!='g':return
    stats['tree_attempt']+=1
    z=transplant(s,q,t,budget,stats)
    if z:
        verify(s.r,q,V.plan_json(q,z),s.width,s.frozen,s.h,s.max_ply)
        stats['tree_replayed']+=1
        return z

def estimated_cost(missing,first,have,dist,hard,prior):
    # Missing obligations dominate, followed by the strongest unresolved reply,
    # previously expensive work and the length of the known verified continuations.
    return round(24*missing+9*first+min(16,hard/3)+.22*dist-min(8,have/100)+min(4,prior*.1),4)

class Planner:
    def __init__(self,s,db,seconds=10,nodes=130,candidates=4):
        self.s=s;self.db=db;self.expiry=min(time.monotonic()+seconds,s.dead)
        require(s.width==db.width and s.max_ply==db.cap,'task profile mismatch')
        self.budget=nodes;self.stats=collections.Counter();self.table={}
        self.moves=candidates;self.hints=[];self.effects=[];self.trials={};self.order_rows=[];self.migrate_budget=[100]
    def node(self,p):
        k=board(p)
        if k not in self.table:self.table[k]=Node(p)
        return self.table[k]
    def remaining(self):
        return self.stats['expanded']<self.budget and time.monotonic()<self.expiry and room()
    def prior(self,p):
        s=self.s;k=board(p)
        if k in s.memo:return s.memo[k]
        t,source=self.db.fetch(s.r,p,s.frozen,True,True)
        if t:self.stats[source]+=1;return t
        if self.db.cap==35:
            t=s.exact_prior(p)
            if t:return t
        return None
    def solve_child(self,n,t):
        if not t:return False
        n.seal(t);self.s.memo[n.k]=t;return True
    def candidates(self,p):
        s=self.s;k=board(p);pin=s.h.get(k)
        if pin:return [pin[0]]
        preferred=[]
        for b,c in self.db.db.execute('SELECT move,cost FROM hint WHERE profile=? AND pos=? ORDER BY cost LIMIT 3',(self.db.id,sha(k))):
            preferred.append(b)
        for b in (s.public.get(k),s.prev.get(k.hex())):
            if b is not None:preferred.append(b)
        preferred+=s.stage0.get(k,[])[:2]+s.paths.get(p.hex(),{}).get('black',[])[:2]
        early=s.options(p)
        if not s.queried[k] and (not early or len(p)<=16) and time.monotonic()+.16<self.expiry:
            s.probe(p,130,4);self.stats['probes']+=1
        options=V.fives(p)+preferred[:2]+s.options(p)+preferred[2:]+s.starts(p)
        return [b for b in dict.fromkeys(options) if b not in p and V.in_area(b,p)][:self.moves]
    def expand(self,n):
        self.stats['expanded']+=1
        p=n.p;s=self.s
        if not n.black:raise ValueError('unprepared AND')
        if len(p)>=s.max_ply or V.extends_white_five(p):n.stop();return
        if self.solve_child(n,self.prior(p)):return
        if self.db.cap==35 and len(p)>=32:
            t=s.last_three(p)
            if t is not NotImplemented:
                if not self.solve_child(n,t):n.stop()
                return
        opts=self.candidates(p)
        t=s._check(p,[(b,) for b in opts])
        if self.solve_child(n,t):return
        n.children={}
        for rank,b in enumerate(opts):
            if time.monotonic()>=self.expiry:break
            rs=check_action(s.r,p,b)
            if rs is None:self.stats['illegal_or_counterwin']+=1;continue
            if not rs:n.seal(('t',b));n.children=None;return
            if len(p)+3>s.max_ply:continue
            a=p+bytes([b]);legal=[w for w in rs if V.in_area(w,a)]
            order=s.get_rank(a,legal)
            if not order or len(order)!=min(len(legal),s.width):continue
            an=self.node(a);n.children[b]=an
            if an.children is not None:continue
            an.children={w:self.node(a+bytes([w])) for w in order}
            cheap=s.cheap_children(a,order)
            trees=[];have=dist=hard=0
            for w,child in an.children.items():
                if child.pn and child.children is None:
                    v=cheap.get(w) or self.prior(child.p)
                    if v:self.solve_child(child,v)
                if not child.pn:
                    if child.t[0]=='g':trees.append(child.t)
                    owned=self.db.options(child.p,1)
                    if owned:dist=max(dist,owned[0][2]);have+=owned[0][3]
                else:
                    rec=self.db.db.execute('SELECT effort FROM metadata WHERE profile=? AND pos=?',(self.db.id,sha(child.k))).fetchone()
                    child.weight=1+(rec[0] if rec else 0);hard=max(hard,child.weight)
            for child in an.children.values():
                if not child.pn:continue
                for tree in trees[:2]:
                    if self.migrate_budget[0]<=0:break
                    if self.solve_child(child,migrate(s,child.p,tree,self.migrate_budget,self.stats)):break
            an.update()
            missing=[w for w,v in an.children.items() if v.pn]
            an.weight=estimated_cost(len(missing),order[0] in missing,have,dist,hard,rank)
            self.hints.append((n,b,an,dict(missing=missing,order=order,first_open=order[0] in missing,distance=dist,existing=have,prior_work=hard)))
            if not an.pn:break
        if not n.children:n.stop()
    def commit(self):
        profile=self.db.id;now=time.time()
        pos=[];meta=[];hints=[];coverage=[]
        for n in self.table.values():
            if n.children is None:continue
            row=position(n.p);pos.append(row);key=row[0]
            meta.append((profile,key,self.db.cap-len(n.p),n.pn,n.dn,'candidate' if n.pn==0 else 'portfolio_exhausted' if not n.dn else 'open',n.effort,now))
            if not n.black:
                covered=bits(w for w,c in n.children.items() if not c.pn)
                missing=bits(w for w,c in n.children.items() if c.pn)
                coverage.append((profile,key,bytes(n.children),mask(covered),mask(missing),b''))
        for n,b,child,info in self.hints:
            hints.append((profile,sha(n.k),b,child.weight,child.pn,child.dn,js(info)))
        with self.db.transaction() as db:
            db.executemany('INSERT OR IGNORE INTO position VALUES(?,?,?,?,?,?,?)',pos)
            db.executemany("""INSERT INTO metadata VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(profile,pos) DO UPDATE SET
            pn=excluded.pn,dn=excluded.dn,state=excluded.state,effort=metadata.effort+excluded.effort,stamp=excluded.stamp
            WHERE metadata.state!='verified'""",meta)
            db.executemany('INSERT OR REPLACE INTO hint VALUES(?,?,?,?,?,?,?)',hints)
            db.executemany('INSERT OR REPLACE INTO coverage VALUES(?,?,?,?,?,?)',coverage)
    def run(self,p):
        s=self.s;end=s.dead;s.dead=self.expiry
        try:
            n=self.node(p);threshold(n,INF,INF,self.expand,self.remaining)
            self.commit()
            # Persist only independently replayed strategies, including solved
            # islands below an incomplete root. Never publish a local disproof.
            seen=set()
            for v in sorted(self.table.values(),key=lambda x:len(x.p)):
                if v.pn or not v.black or v.k in seen or not room():continue
                if v is not n and self.stats['saved']>=48:break
                if self.db.options(v.p) and v is not n:continue
                g=V.plan_json(v.p,v.t)
                hid=self.db.put(s.r,v.p,g,s.frozen,'dfpn')
                self.stats['saved']+=1
                if v is n:self.receipt=hid.hex()
                def visit(q,t):
                    kk=board(q)
                    if kk in seen:return
                    seen.add(kk)
                    if t[0]=='g':
                        for w,ch in t[3].items():visit(q+bytes([t[1],w]),ch)
                visit(v.p,v.t)
            self.stats.update(pn=n.pn,dn=n.dn,entries=len(self.table))
            return n.t
        finally:s.dead=end


