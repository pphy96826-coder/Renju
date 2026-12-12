"""Target-anchored subtree replay. No donor verdict or donor White order is copied."""
from audit50 import *
from transfer50 import D4,REV,move
library=None
class Guided(DeepChoices):
    guide_only=False
    tries=24
    seconds=2.75
    def solve(self,p,end):
        if len(p)==self.depth:
            self.left=self.tries;self.visited=set()
            self.stop=min(end,time.monotonic()+self.seconds)
            t=self.replay(p,None,0)
            if t:
                self.counts['before_engine']+=1
                return t
            if self.guide_only:return
        return super().solve(p,end)
    def replay(self,p,via,depth):
        if len(p)>34 or V.extends_white_five(p):return
        k=rt(p);proof=self.lookup(p)
        if proof:return proof
        if self.left<=0 or time.monotonic()>=self.stop:return
        order=self.rank8(p[:-2],p[-2])
        if p[-1] not in order:return
        opts=library.proposals(p,order,5 if depth==0 else 2)
        if via:opts.insert(0,via)
        tried=set()
        for kind,i,b,src,t in opts:
            if self.left<=0 or time.monotonic()>=self.stop:break
            if b in p or not V.in_area(b,p):continue
            pin=self.pins.get(board(p))
            if pin and b!=pin[0]:continue
            inv=D4[REV[i]]
            if t[0]=='v':
                line=list(bytes(t[1]).translate(inv))
                if admissible(p,line,self.pins):
                    self.counts['line_test']+=1
                    result=self.r.ask(p,lines=[line],search=False).get('vcf')
                    if result and admissible(p,result,self.pins) and V.vcf_within(self.r,p,result,35):
                        z=('v',tuple(result));self.memo[k]=z;self.counts['line_ok']+=1
                        if not depth:self.mark(kind,i,src)
                        return z
            if b in tried or (k,b) in self.visited:continue
            tried.add(b);self.visited.add((k,b));self.left-=1
            self.counts['proposed_'+kind]+=1
            if i:self.counts['rotated']+=1
            d=self.tryaction(p,b,101)
            if not d:continue
            if d.get('terminal'):z=('t',b)
            else:
                a=p+bytes([b]);children={}
                # Only the target order is authoritative, even for a D4 match.
                for w in d['ws']:
                    q=a+bytes([w]);child=self.lookup(q)
                    if not child:
                        hint=None
                        if t[0]=='g':
                            corresponding=D4[i][w];source=corresponding
                            if source not in t[3]:source=t[2][0]
                            sub=t[3][source]
                            hint=('child',i,inv[move(sub)],inv[source],sub)
                        child=self.replay(q,hint,depth+1)
                    if not child:break
                    children[w]=child
                if len(children)!=8:continue
                z=('g',b,tuple(d['ws']),children)
            self.memo[k]=z;self.counts['rebuilt']+=1
            if not depth:self.mark(kind,i,src)
            return z
    def mark(self,kind,i,src):
        self.counts['won_'+kind]+=1
        if i:self.counts['won_rotated']+=1
        if src>=0:self.counts['donor']=src
def select50():
    rows=read(U/'transfer.json')['rows']
    eligible=[x for x in rows if x['hints'] and len(x['q'])>=24]
    eligible.sort(key=lambda x:(x['hints'][0][0]!='sym',x['tried'],-x['closure'],-len(x['q']),x['r'],x['q']))
    sample=eligible[:64]
    require(len(sample)==64 and len({x['q'] for x in sample})==64,'sampling')
    return [[bytes.fromhex(x['q']) for x in sample[i::2]] for i in range(2)]
def trial():
    global library
    prefer();f=faster();t=time.monotonic();library=Library(f.trees)
    a,b=select50()
    if not (U/'compare.json').exists():atomic(U/'compare.json',dict(profile=ident8(),build=time.monotonic()-t,parts=[[q.hex() for q in g] for g in (a,b)]))
    for name,group,cl in [('base-a',a,DeepChoices),('guided-a',a,Guided),('guided-b',b,Guided),('base-b',b,DeepChoices)]:
        checks();solve50.Adaptive=cl
        if not (U/name/'summary.json').exists():work(f,name,group,{},10,1500,12)
        counts=Counter()
        for r in pack(name):counts.update(r['counts'])
        print('TEST',name,counts,flush=True)
if __name__=='__main__':trial()
