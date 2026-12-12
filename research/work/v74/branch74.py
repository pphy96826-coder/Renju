"""Re-open stalled Black decisions *above* the historical frontier. No changes to pins or AND ranks."""
from drive74 import *
from functools import lru_cache
seen=0
floors=defaultdict(dict)
loaded=False
@lru_cache(1)
def ancestors():
    return [(bytes.fromhex(r['path']),r['b']) for r in read(DEST/'edges.json')['open'] if 12<=len(r['path'])<=24]
def restore(f):
    global loaded
    if loaded:return
    st=read(D74/'status.json')
    require(st['profile']==ident8() and st['base']==HASH67,'signed base')
    restored=0
    for h,digest in st['claims'].items():
        if rt(bytes.fromhex(h)) in f.trees:continue
        c=read(D74/'claims'/(h+'.json'))
        require(c['digest']==digest and bytes(c['graph']['path']).hex()==h,'claim changed')
        registers(f,[c]);restored+=1
    loaded=True
    print('RESTORED',len(st['claims']),restored,flush=True)
def progress(f,i):
    global seen
    while seen<i:
        d=D74/('wave%03d'%seen)
        for h,sec in read(d/'jobs.json'):
            # Only deliberately compared nodes have scores for every White child.
            if len(h)>48:continue
            doc=json.loads(gzip.decompress((d/(h+'.gz')).read_bytes()))
            if not doc.get('comparison'):continue
            p=bytes.fromhex(h);k=rt(p)
            for row in doc['comparison']:
                b=row['b'];ws=row['ws'];rates=row['rates'];a=p+bytes([b])
                if f.rank.get(rt(a),[])[:8]!=ws:continue
                require(len(ws)==len(set(ws))==len(rates)==8 and all(0<=x<=1 for x in rates) and row['floor']==min(rates),'bad min')
                floors[k][b]=(row['floor'],seen,row['ms'])
        seen+=1

def upstream(f,book,below,ages,pins,i):
    variants={};schedules={}
    for p,original in ancestors():
        h=p.hex();k=rt(p);age=ages.get(h,0)
        if not below.get(h) or age<2 or board(p) in pins or tactic.block(p) is not None:continue
        moves={original}|set(book.get(k,{}))
        eligible=[]
        for b,v in book.get(k,{}).items():
            if b==original:continue
            a=p+bytes([b]);ws=f.rank.get(rt(a),[])[:8]
            if len(ws)!=8 or (v.get('ws') is not None and v['ws']!=ws):continue
            if not set(v['miss'])<=set(ws) or tactic.refutes(p,b,ws) is not None:continue
            rem=sum(rt(a+bytes([w])) not in f.trees for w in ws)
            floor,last,ms=floors.get(k,{}).get(b,(None,-1,0))
            value=(0.5 if floor is None else floor)
            # Still try a completed proof even after a low engine score.
            if rem and value<.5 and i-last<12:continue
            eligible.append((rem>0,-value,rem,v['value'],b,ws))
        if eligible:variants[p]=[(b,ws,val) for _,__,n,val,b,ws in sorted(eligible)[:2]]
        if age%2==0 and len(moves)<9 and (len(moves)<=2 or age%6==0):
            schedules[h]=dict(group=h,through=len(below[h]),total=len(below[h]),prev=sorted(moves),upstream=True)
    return variants,schedules

def better(candidates):
    # Every fully proved candidate is handled before this function. For the
    # remaining measured moves use maximin, then actual cost. Keep unmeasured
    # candidates in contention, without fabricating a measured floor.
    measured=[r for r in candidates if r[0]!=None]
    unknown=[r for r in candidates if r[0]==None]
    if not measured:return min(unknown,key=lambda r:r[1])
    preferred=min(measured,key=lambda r:(-r[0],r[1]))
    if not unknown:return preferred
    new=min(unknown,key=lambda r:r[1])
    if preferred[0]<.5 or new[1]<preferred[1]:return new
    return preferred
class Select:
    def expand(self,q):
        k=rt(q)
        if k in self.cache or k in self.f.trees or k not in floors or len(self.src.get(k,{}))<2:
            return super().expand(q)
        rows=self.src[k]
        candidates=[]
        try:
            for b,d in sorted(rows.items(),key=lambda kv:(len(kv[1]['miss']),kv[1]['value'])):
                self.src[k]={b:d}
                self.stuck.discard(k);self.cache.pop(k,None)
                left=super().expand(q)
                if not left:return {}
                if k in left or k in self.stuck:continue
                value=floors[k].get(b,(None,None,None))[0]
                cost=sum((1+2*self.visits[j])*(.88 if len(p)>12 else 1) for j,p in left.items())
                cost+=max(0,min(45,d['value']))*.014
                candidates.append((value,cost,b,left))
        finally:self.src[k]=rows
        if candidates:
            best=better(candidates)
            self.cache[k]=best[3];self.stuck.discard(k)
            self.decisions.append([q.hex(),best[2],[[x[2],x[0],round(x[1],4)] for x in candidates]])
            return best[3]
        self.cache[k]={k:q};self.stuck.add(k)
        return self.cache[k]
