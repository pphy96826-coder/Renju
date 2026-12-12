"""Depth-first stitching over validated historical suffixes. A hint never closes a White edge."""
from index55 import *
from bench55 import batch
from transfer50 import move
def ranked(v,n):
    score,m,reps,_=v
    return (score>35-n, min(55,score)+min(12,1.8*m),m,-min(reps,6))
def prepare(f):
    global history
    t=time.monotonic();grow(f);history,certs=loadindex()
    for k,v in certs.items():f.trees.setdefault(k,v)
    print('ADVICE',len(history),len(certs),round(time.monotonic()-t,3),flush=True)
class Sprint(DeepChoices):
    def task50(self,p,sec,ms):
        self.visited=set();self.calls=0
        return super().task50(p,sec,ms)
    def solve(self,p,end):
        return self.visit(p,end,None,[],0)
    def probe(self,p,ms):
        start=time.monotonic()
        hits=Local8.query(self,p,ms,1)
        self.counts['query_ms']+=round(1000*(time.monotonic()-start))
        if not hits:return []
        return sorted(self.native.last_rows,key=score)
    def visit(self,p,end,donor,pv,depth):
        k=rt(p);known=self.lookup(p)
        if known:return known
        if time.monotonic()>=end or len(p)>34 or V.extends_white_five(p):return
        n=len(p);remaining=35-n;pin=self.pins.get(board(p))
        tested=set();self.calls+=1
        options=history.get(k,{})
        if self.calls%50==0:require(live55(),'stopped')
        def attempt(b,value,variation,via,kind,deadline):
            if b in tested or b in p or time.monotonic()>=deadline or (pin and pin[0]!=b):return
            tested.add(b)
            if (k,b) in self.visited:return
            self.visited.add((k,b));self.counts[kind+'_probe']+=1
            d=self.tryaction(p,b,value)
            if not d:return
            if d.get('terminal'):proof=('t',b)
            else:
                kids={};a=p+bytes([b]);current=None
                for w in d['ws']:
                    q=a+bytes([w]);t=self.lookup(q)
                    if not t:
                        if time.monotonic()>=deadline:return
                        subpv=variation[2:] if len(variation)>1 and variation[0]==b and variation[1]==w else []
                        hint=current
                        if via and via[0]=='g' and via[1]==b and w in via[3]:hint=via[3][w]
                        t=self.visit(q,deadline,hint,subpv,depth+1)
                    if not t:return
                    kids[w]=t
                    if t[0]=='g':current=t
                proof=('g',b,tuple(d['ws']),kids)
            self.memo[k]=proof;self.counts[kind+'_ok']+=1
            if not depth:self.counts['root_'+kind]+=1
            return proof
        if pin:return attempt(pin[0],0,[],None,'pin',end)
        if n>=34:return self.direct(p)
        past=sorted(options,key=lambda b:ranked(options[b],n))
        if past:
            b=past[0];v,m,reps,line=options[b]
            if v<=remaining or m<=2 or not depth:
                limit=end if depth or v<=remaining else time.monotonic()+.55*max(0,end-time.monotonic())
                z=attempt(b,v,line or pv,donor,'history',limit)
                if z:return z
        if pv:
            z=attempt(pv[0],remaining,pv,donor,'pv',end)
            if z:return z
        if donor and donor[0]=='g' and donor[1] not in tested:
            limit=min(end,time.monotonic()+.38)
            z=attempt(donor[1],remaining,[],donor,'sibling',limit)
            if z:return z
        if time.monotonic()+.025>=end:return
        # Avoid the old forced 1s re-probe where the surrounding proof is already known.
        budget=min(345 if depth<=1 else 155 if depth<=4 else 75,int((end-time.monotonic())*720))
        if budget<25:return
        for row in self.probe(p,budget):
            z=attempt(row['move'],score(row),row.get('pv') or [],None,'probe',end)
            if z:return z
        for b in past[:2]:
            z=attempt(b,options[b][0],options[b][3],None,'backup',end)
            if z:return z
        if time.monotonic()+.35<end and depth<=2 and len(tested)<3:
            for row in self.probe(p,400):
                z=attempt(row['move'],score(row),row.get('pv') or [],None,'retry',end)
                if z:return z
def run():
    f=restore55();prepare(f)
    for idx in map(int,sys.argv[1:]):batch(f,'sprint',idx,Sprint)
if __name__=='__main__':run()
