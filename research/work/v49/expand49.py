"""Width-eight migration. Treat old leaves as suggestions. Shard once per (opening, exact white position)."""
from root48 import *
from graph43 import spec,js,verify,required
from coverage import admissible
from types import SimpleNamespace
from collections import Counter,defaultdict
import multiprocessing as mp,os,time,fcntl,gzip
from pathlib import Path
J8=J/'width8';GATE49=J/'gate49'
def live8():
    return ok48() and not (J8/'STOP').exists()
def guard8():
    m=read(J/'r14/manifest.json');idx=read(GATE49/'index.json')
    require(live8() and m['width']==8 and m['phases']['4']['complete'] and m['max_ply']==35 and m['phases']['4']['receipt']==idx['gate'],'gate')
    require(m==read(MAIN/'manifest.json') and read(import47.driver.STATE)['state']=='paused','driver moved')
    require(sha(Path(V.__file__).read_bytes()).hex()==idx['driver'] and sha(Path('course-proof').read_bytes()).hex()==idx['judge'],'driver/judge')
    return m,idx
def ident8():return sha(js(spec(8,35)).encode()).hex()
def start8():
    m,idx=guard8()
    J8.mkdir(exist_ok=True)
    f=J8/'scope.json'
    if f.exists():
        d=read(f);require(d['id']==ident8() and d['gate']==idx['gate'],'profile')
        return d
    e=V.Deep(V.BINDIR/'pbrain-rapfi');e.game_ply_cap=35
    try:
        reps={v for v in V.L.root_orbits() if V.in_area(v,V.H)}
        root=V.ranks(e,V.H,reps,m['root_order'],8,1450)[:8]
        require(len(reps)==11 and root[:4]==m['root_order'][:4] and len(set(root))==len(root)==8 and set(root)<=reps,'incomplete white 2')
        d=dict(id=ident8(),spec=spec(8,35),gate=idx['gate'],reps=sorted(reps),order=root,white2=seq(root),scope='staged ranked width 8 only')
        atomic(f,d);print('ROOTS',seq(root),flush=True);return d
    finally:e.close()
def feed(m):
    """Unique ranked positions, with all old edges. No propagation until the new ranks are committed."""
    tasks={};indices={};leaves={};oldroots={}
    for v in m['root_order'][:4]:
        p=V.H+bytes([v]);h=p.hex()
        rec=V.checked_bytes(GATE49/m['phases']['4']['results'][h]['receipt'])
        g=rec['graph'];seen=set();oldroots[h]=g
        active=read(J/'end-13/checkpoint/width-v21'/(h+'-progress.json'))['ranks']
        active.update(read(GATE49/(h+'-delta.json')))
        def walk(q,i):
            if i in seen:return
            seen.add(i);z=g['nodes'][i]
            if 'white' not in z:
                leaves[(h,board(q))]=z
                return
            a=q+bytes([z['black']]);key=(h,board(a));old=active[key[1].hex()]
            require(z['order']==old[:4] and len(z['order'])==4,'order')
            if key not in tasks:
                tasks[key]=dict(p=q,b=z['black'],old=old,ls=[],tail=True)
            t=tasks[key];require(t['old']==old,'order split')
            indices[(h,i)]=key
            for w in z['order']:
                j=z['white'][str(w)];x=g['nodes'][j]
                if 'white' in x:t['tail']=False
                elif 'vcf' in x:t['ls'].append(x['vcf'])
                else:t['ls'].append([x['black']])
                walk(a+bytes([w]),j)
        walk(p,0)
        require(len(seen)==len(g['nodes']),'graph')
    return tasks,indices,leaves,oldroots
class Batch8:
    def __init__(self):
        self.r=Referee();self.pins=V.proof_pins(True);self.open()
    def open(self):
        self.e=V.Deep(V.BINDIR/'pbrain-rapfi');self.e.game_ply_cap=35
    def close(self):
        self.e.close();self.r.close()
    def rank(self,p,b,old):
        a=p+bytes([b]);k=board(a).hex()
        rr=check_action(self.r,p,b)
        require(rr and (board(p) not in self.pins or self.pins[board(p)][0]==b),'illegal position or pin')
        legal=[w for w in rr if V.in_area(w,a)]
        for attempt in range(2):
            u=SimpleNamespace(r=self.r,native_white=self.e,width=8,spine=V.spine_active(MAIN) and p.startswith(V.SPINE_PU),frozen={k:list(old)},white_queries=0,forced_ranks=0,max_rank_nodes=2,dead=time.monotonic()+100)
            try:
                ws=V.Search.get_rank(u,a,legal)
                if not ws:return [],'incomplete'
                require(ws[:len(old[:8])]==old[:8] and len(ws)==len(set(ws))==min(8,len(legal)) and set(ws)<=set(legal),'migrated prefix')
                return ws,('forced' if u.forced_ranks else ('native' if u.white_queries else 'prior'))
            except (RuntimeError,BrokenPipeError,TimeoutError) as e:
                if attempt or ('engine exited' not in str(e) and not isinstance(e,(BrokenPipeError,TimeoutError))):raise
                with contextlib.suppress(Exception):self.e.close()
                self.open()
    def leaf(self,q,ls):
        hints=[t for t in ls if admissible(q,t,self.pins)]
        line=self.r.ask(q,lines=hints,search=True).get('vcf')
        if line and admissible(q,line,self.pins) and V.vcf_within(self.r,q,line,35):
            z={'vcf':list(line)}
            verify(self.r,q,dict(path=list(q),nodes=[z]),8,{},self.pins,35)
            return z
    def one(self,t):
        p=t['p'];b=t['b'];a=p+bytes([b])
        ws,method=self.rank(p,b,t['old']);leaves={}
        for w in ws[4:]:
            q=a+bytes([w]);z=self.leaf(q,t['ls'])
            if z:leaves[str(w)]=z
        return dict(p=p.hex(),b=b,ord=ws,method=method,leaves=leaves,tail=t['tail'])
def run_batch(batch):
    u=Batch8();out=[]
    try:
        for t in batch:
            if not live8():break
            out.append(u.one(t))
        return out
    finally:u.close()
def counts(rows):
    c=Counter()
    for r in rows:
        c[r['method']]+=1;c['nodes']+=1;c['added']+=len(r['ord'][4:]);c['leaves']+=len(r['leaves'])
        if r['tail']:c['tails']+=1
        if len(r['ord'])==8 and len(r['leaves'])==4:
            c['direct']+=1
            if r['tail']:c['direct_tail']+=1
    return dict(c)
def test8():
    m,idx=guard8();scope8=start8();tasks,indices,leaves,roots=feed(m)
    n=Counter();pick=[]
    for t in tasks.values():
        p=t['p']
        if len(p)==2 or (t['tail'] and n[p[:4]]<12):
            pick.append(t);n[p[:4]]+=1
    print('INPUT',len(tasks),len(indices),len(leaves),len(pick),flush=True)
    f=J8/'pilot.json';require(not f.exists(),'already tested')
    start=time.monotonic()
    with mp.get_context('fork').Pool(12) as pool:
        chunks=pool.map(run_batch,[pick[i::12] for i in range(12)],chunksize=1)
    rows=sum(chunks,[]);require(len(rows)==len(pick),'partial')
    obj=dict(profile=scope8['id'],sizes=[len(tasks),len(indices),len(leaves)],rows=rows,seconds=time.monotonic()-start,stats=counts(rows))
    atomic(f,obj);print('PILOT',obj['seconds'],obj['stats'],flush=True)
    for r in rows:
        if len(r['p'])==4:print('WHITE4',seq(bytes.fromhex(r['p'])),co(r['b']),seq(r['ord']),flush=True)
if __name__=='__main__':test8()

