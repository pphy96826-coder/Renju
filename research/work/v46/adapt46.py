"""Adapt strategies by Black geometry. Only decision suggestions are shared across different White sets."""
from lift46 import *
def inventory():
    bank=collections.defaultdict(lambda:collections.defaultdict(set))
    def collect(p,t):
        if 'subs' not in t:return
        b=t['black']
        v=bank[bytes(sorted(p[::2]))][b]
        for line,_ in t['groups']:v.add(tuple(line))
        for w,u in t['subs'].items():collect(p+bytes([b,int(w)]),u)
    for w in moves('A15 H6 I6 F6 G6 F8 I10'):
        collect(P7+bytes([w]),readproof(w))
    return {k:{b:sorted(ll,key=lambda t:(len(t),t)) for b,ll in v.items()} for k,v in bank.items()}
class Flow:
    def __init__(self,b,bank):
        self.b=b;self.bank=bank;self.memo={};self.tried=set();self.spots=[]
    def go(self,p):
        k=board(p)
        if k in self.memo:return self.memo[k]
        if k in self.tried or time.monotonic()>self.dead or not live() or len(p)>34:return
        self.tried.add(k)
        opts=self.bank.get(bytes(sorted(p[::2])),{})
        pin=self.b.pins.get(k)
        for z in ([pin[0]] if pin else list(dict.fromkeys(fives(p)+list(opts)))):
            if z in p or not V.in_area(z,p):continue
            rs=check_action(C.judge,p,z)
            if rs is None:continue
            if not rs:return dict(black=z,terminal='B five')
            if len(p)>32:continue
            a=p+bytes([z]);v=self.b.block(a,offers(a)+opts.get(z,[]))
            if not v:continue
            groups,gaps=v
            if len(p)<=12:self.spots.append(dict(path=seq(a),gaps=len(gaps),after=[co(w) for w in gaps[:10]]))
            if len(gaps)>16:continue
            sub={}
            for w in sorted(gaps,key=lambda m:V.rate(m,a),reverse=True):
                c=a+bytes([w]);u=self.go(c)
                if u:sub[str(w)]=u
                else:break
            if len(sub)==len(gaps):
                result=dict(black=z,groups=groups,subs=sub)
                self.memo[k]=result;return result
    def run(self,p,seconds):
        self.dead=time.monotonic()+seconds
        return self.go(p)
def one(w):
    if not live() or w not in absent():return
    C.init();batch=Batch()
    try:
        s=Flow(batch,bank)
        t=s.run(P7+bytes([w]),9);n=0;err=None
        if t:
            try:n=store(w,t,'adapt')
            except ValueError as exc:err=str(exc)
        atomic(folder/(str(w)+'.json'),dict(w=w,coord=co(w),n=n,stats=dict(batch.count),tried=s.spots,error=err))
        print('ADAPT',co(w),n,len(s.memo),dict(batch.count),err,flush=True)
    finally:C.judge.close();batch.close()
if __name__=='__main__':
    ready();bank=inventory();folder=OUT/'adapt';folder.mkdir(exist_ok=False)
    jobs=[m for m in absent() if m not in moves('G8 H7')]
    with mp.get_context('fork').Pool(5,maxtasksperchild=1) as pool:pool.map(one,jobs,chunksize=1)
    print('END')
