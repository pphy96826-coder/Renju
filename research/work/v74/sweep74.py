"""Find setup moves which give certified short wins on the next Black turn.
Cheap sampled positions only order proposals. Success needs the target's real eight.
"""
from drive74 import *
import hunt74
from pressure74 import Compare
from horizon74 import c_foul
last={}
def proposals(ordered,jobs,f,book,pins,i):
    bykey={};weights=Counter()
    for price,p,ts,nclose,age in ordered:
        for q in ts:
            for n in range(max(8,len(p)+len(p)%2),min(26,len(q)),2):
                a=q[:n];k=rt(a)
                if k in f.trees or k in jobs or i-last.get(k,-99)<12 or not book.get(k):continue
                weights[k]+=1+nclose
                bykey[k]=a
    tasks=[]
    for k,_ in weights.most_common():
        p=bykey[k]
        if board(p) in pins or tactic.block(p) is not None:continue
        tasks.append(p);last[k]=i
        if len(tasks)>=80:break
    return tasks
class Scout(Compare):
    def rapid(self,p,seconds):
        info=hunt74.hints.get(rt(p),[])
        self.sweep=info.get('sweep') if isinstance(info,dict) else None
        report=super().rapid(p,seconds)
        if self.sweep:report['survey']=True
        return report
    def solve(self,p,end):
        if not self.sweep:return super().solve(p,end)
        known=self.lookup(p) or self.probe70(p,end) or self.direct(p)
        if known:return known
        self.counts['survey']+=1
        forbidden=c_foul(mate.lib)
        def cheap(q,cap):
            if self.lookup(q):return True
            try:t=mate.solve(q,budget=cap,mode=2,limit=9,detail='compact')
            except ValueError:return False
            return t['status']=='WIN'
        for b in self.sweep:
            if time.monotonic()+.15>=end:break
            if b in self.skip or b in p or not V.in_area(b,p) or forbidden(p,b):continue
            a=p+bytes([b]);self.counts['survey_moves']+=1
            sample=next((x for x in (0,14,210,224,15,29,195,209) if x not in a),None)
            if sample is None or not cheap(a+bytes([sample]),2800):continue
            stops=V.fives(a)
            if len(stops)==1 and not cheap(a+bytes([stops[0]]),8000):continue
            self.counts['survey_trial']+=1
            d=self.tryaction(p,b,11)
            if not d:continue
            if d.get('terminal'):return ('t',b)
            if len(d['miss'])<=2:
                for w in d['miss']:
                    q=a+bytes([w])
                    if not self.lookup(q):self.probe70(q,end)
            if all(self.lookup(a+bytes([w])) for w in d['ws']):
                t=graft(self,p,b,d['ws'])
                if t:
                    self.counts['survey_wins']+=1
                    return t
        return None
