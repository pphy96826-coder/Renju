"""Alternatives on stalled tasks are candidates only. Original legal move, rank and certificate checks remain mandatory."""
from drive74 import *
from horizon74 import Bound,c_foul
from prefetch74 import confirm33
avoid={}
attempts={}
hints={}
def init(f,book,counter,jobs,pivots):
    global avoid,attempts
    attempts={k:counter[k] for k in jobs}
    avoid={k:set(book.get(k,{})) for k,(p,s) in jobs.items() if p in pivots or counter[k]>=2}
    print('RESELECT',sum(bool(v) for v in avoid.values()),flush=True)
class Hunter(Rapid):
    def rapid(self,p,seconds):
        k=rt(p);self.aim=p;self.skip=set(avoid.get(k,()))
        if board(p) in self.pins or tactic.block(p) is not None:self.skip.clear()
        self.last_bound=Bound(lambda a:repair8.forest.rank.get(rt(a),[])[:8],c_foul(mate.lib),must_block=True)
        self.guide=hints.get(k,[])
        if isinstance(self.guide,dict):
            self.options=self.guide['refs'];self.guide=self.guide['short']
        else:self.options=[]
        return super().rapid(p,seconds)
    def probe70(self,p,end,hint=-1,locked=-1,limit_ply=10):
        if hint<0 and locked<0 and p==self.aim:
            for b in self.guide:
                if b not in self.skip:
                    hint=b;self.counts['advice']+=1;break
        return super().probe70(p,end,hint,locked,limit_ply)
    def tryaction(self,p,b,v):
        if p==self.aim and b in self.skip:
            self.counts['skip_prior']+=1;return
        if len(p)==30 and b not in p and self.last_bound.black31(p,b)['state']=='cut':
            self.counts['cut31']+=1;return
        d=super().tryaction(p,b,v)
        if p==self.aim and self.skip:self.skip.add(b)
        return d
    def visit(self,p,end,donor,pv,depth):
        if len(p)==32 and not self.lookup(p) and time.monotonic()<end:
            s=confirm33(p,repair8.forest,self,rt,board,check_action,mate.lib,budget=12)
            self.counts['pre33']+=len(s.get('new_rank_keys',[]))
            if s['state']=='cut':
                self.counts['cut33']+=1;return
            if s.get('b') is not None:pv=[s['b']]
        source=None
        if depth==0 and p==self.aim and self.options and not pv and tactic.block(p) is None and board(p) not in self.pins:
            allowed={'same','cross_opening','d4','strong_sibling','white_sibling'}
            for b,kind in self.options:
                if b in self.skip or b in p or not V.in_area(b,p):continue
                if kind not in allowed and (attempts.get(rt(p),0)<2 or len(p)<12):continue
                pv=[b];source=kind
                self.counts['guided_'+kind]+=1;break
        out=super().visit(p,end,donor,pv,depth)
        if source and out:
            move=out[1][0] if out[0]=='v' else out[1]
            if move==pv[0]:self.counts['used_'+source]+=1
        return out
    def probe(self,p,ms):
        if p!=self.aim or not self.skip:return super().probe(p,ms)
        left=self.end-time.monotonic()
        if left<.15:return []
        t=time.monotonic()
        try:
            rows,tape=self.native.step(p,min(1950,int(left*610)),2,excluded=sorted(self.skip))
        except (RuntimeError,TimeoutError,BrokenPipeError,ValueError):
            self.counts['alt_query_error']+=1
            return super().probe(p,ms)
        self.counts['query_ms']+=round(1000*(time.monotonic()-t))
        self.counts['alt_queries']+=1
        allowed=[]
        for row in rows:
            if row['move'] in self.skip:continue
            self.rated.append([p.hex(),row['move'],row.get('eval'),row.get('pv',[])])
            if str(row.get('eval','')).startswith('-'):
                self.counts['low']+=1;continue
            allowed.append(row)
        return sorted(allowed,key=score)
