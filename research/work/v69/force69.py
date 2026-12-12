"""Skip every non-blocking White search. Preserve the original eight witnesses on disk."""
from warm69 import *
def forced_square(p,b):
    if len(p)<6 or len(p)>32 or b in p or not V.in_area(b,p):return
    B=tactic.bits(p[::2])|(1<<b);W=tactic.bits(p[1::2])
    why,win,ends=tactic.scan(B,W)
    if why or win or not ends:return
    a=p+bytes([b])
    # fives excludes overlines along the completing direction. Replay still decides legality.
    ends=V.fives(a)
    if len(ends)==1 and V.in_area(ends[0],a):return ends[0]
def shortcut(u,p,b):
    m=forced_square(p,b)
    if m is None:return
    a=p+bytes([b]);pin=u.pins.get(board(p))
    if pin and pin[0]!=b:return
    rr=check_action(u.r,p,b)
    if not rr or m not in rr:return
    ws=u.rank8(p,b)
    if len(ws)!=8 or m not in ws:return
    direct=[]
    for w in ws:
        if w==m:continue
        q=a+bytes([w]);pin=u.pins.get(board(q))
        if w not in rr or not V.in_area(w,a) or V.extends_white_five(q) or not V.in_area(m,q) or (pin and pin[0]!=m):return
        direct.append(q)
    # Check the specific one-ply win, without an engine search or VCF discovery.
    answers=V.ask_many(u.r,[(q,dict(lines=[[m]])) for q in direct])
    if len(answers)!=7 or any(x.get('vcf')!=[m] for x in answers):return
    for q in direct:u.memo[rt(q)]=('v',(m,))
    u.counts['forced_edges']+=1;u.counts['no_search']+=7
    return m,ws
class Linear(Retry):
    def tryaction(self,p,b,v):
        z=shortcut(self,p,b)
        if not z:return super().tryaction(p,b,v)
        w,ws=z;a=p+bytes([b]);q=a+bytes([w])
        t=self.direct(q)
        # Lookup of other replies is satisfied by the constant witnesses. Only q may recurse.
        d=dict(p=p.hex(),b=b,ws=ws,miss=[] if t else [w],estimate=v,have={},only=w)
        self.edges[a]=d
        if not t and (tactic.refutes(p,b,[w]) is not None or counter63.cut(p,b,ws,lambda x,c:repair8.forest.rank.get(rt(x+bytes([c])),[])[:8])):
            self.counts['local_refusal']+=1;return
        return d
    def visit(self,p,end,donor,pv,depth):
        if depth and self.edges.get(p[:-1],{}).get('only') is not None:
            require(self.edges[p[:-1]]['only']==p[-1],'search entered a non-blocker')
            self.counts['forced_follow']+=1
        return super().visit(p,end,donor,pv,depth)
def play69(f,src,prior,name,qs,n=14,sec=12):
    safe69();require(qs and len(set(map(rt,qs)))==len(qs) and not set(map(rt,qs))&prior,'repeat')
    solve50.Adaptive=Linear
    dest=D69/name
    for i in range(3):
        if (dest/'summary.json').exists():break
        try:work(f,str(dest),qs,{},sec,1200,n)
        except (TimeoutError,BrokenPipeError,RuntimeError) as e:
            print('RETRY',e,flush=True);safe69()
    require(read(dest/'summary.json')['complete'] and read(dest/'plan.json')['tasks']==[q.hex() for q in qs],'batch failed')
    absorb(f,src,dest);prior.update(map(rt,qs))
    stats=Counter()
    for doc in pack(str(dest)):stats.update(doc['counts'])
    print('FORCED',name,stats['forced_edges'],stats['no_search'],stats['forced_follow'],flush=True)
    safe69()
