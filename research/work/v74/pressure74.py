"""Trace groups of unresolved leaves back to the earliest heavily shared decisions."""
from drive74 import *
from hunt74 import Hunter
import hunt74
recent=Counter()
def groups(ordered,f,book,focus,ages,pins,i):
    notes={};todo=[];seen=set()
    for price,p,ts,nclose,age in ordered:
        if age<2 or len(ts)<4:continue
        links=Counter()
        for q in ts:
            if not q.startswith(p):continue
            for n in range(len(p)+(len(p)%2),min(len(q),23),2):
                if n<6:continue
                links[q[:n]]+=1
        for u,amount in links.items():
            if amount<4 or amount*4<len(ts):continue
            k=rt(u)
            if k in f.trees or not book.get(k) or board(u) in pins or tactic.block(u) is not None:continue
            if len(book[k])>=7 or i-recent[k]<5:continue
            priority=(amount/len(ts))**1.35*(1+nclose)*(1.85 if u[:2].hex()==focus else 1)
            priority*=min(1.,len(ts)/12.)/(1+len(book[k])*.2)
            priority*=1.25 if 8<=len(u)<=16 else 1.
            todo.append((-priority,u,p,amount,len(ts)))
    for neg,u,p,m,n in sorted(todo):
        k=rt(u)
        if k in seen:continue
        seen.add(k);recent[k]=i
        notes[u.hex()]={'group':p.hex(),'through':m,'total':n,'prev':sorted(book[k]),'weight':round(-neg,5)}
        if len(notes)>=14:break
    return notes

class Compare(Hunter):
    def rapid(self,p,seconds):
        self.bench=[];guide=hunt74.hints.get(rt(p))
        self.test=isinstance(guide,dict) and bool(guide.get('compare'))
        data=super().rapid(p,seconds)
        if self.bench:data['comparison']=self.bench
        return data
    def solve(self,p,end):
        if not self.test or p!=self.aim or not self.skip:return super().solve(p,end)
        known=self.lookup(p) or self.probe70(p,end) or self.direct(p)
        if known:return known
        self.counts['compare_root']+=1
        try:
            z=measure(self,p,1800,k=3,exclude=sorted(self.skip))
        except (RuntimeError,ValueError,TimeoutError,BrokenPipeError):
            self.counts['compare_skip']+=1;return super().solve(p,end)
        for row in z:
            if time.monotonic()>=end-.75:break
            b=row['move']
            self.rated.append([p.hex(),b,row['eval'],row['pv']])
            if row['rate'] is None or row['rate']<.5:continue
            d=self.tryaction(p,b,score(row))
            if not d:continue
            if d.get('terminal'):return ('t',b)
            a=p+bytes([b]);ws=d['ws'];require(len(ws)==8 and len(set(ws))==8,'compare eight')
            if not d['miss']:
                t=graft(self,p,b,ws)
                if t:return t
            estimates=[];ms=160
            for w in ws:
                q=a+bytes([w])
                if self.lookup(q):estimates.append(1.0);continue
                if time.monotonic()>=end-.2:break
                try:rating=next(iter(measure(self,q,ms)),None)
                except (RuntimeError,ValueError,TimeoutError,BrokenPipeError):break
                if not rating or rating['rate'] is None:break
                self.rated.append([q.hex(),rating['move'],rating['eval'],rating['pv']])
                estimates.append(rating['rate'])
            if len(estimates)!=8:continue
            floor=min(estimates)
            self.counts['compare_all']+=1
            self.bench.append(dict(b=b,ws=ws,rates=estimates,floor=floor,missing=len(d['miss']),ms=ms))
            d['estimate']=min(35,score(row)) if floor>=.5 else 500
        self.bench.sort(key=lambda r:(-r['floor'],r['missing'],r['b']))
        return None
