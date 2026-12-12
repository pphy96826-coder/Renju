"""Test a narrow forcing spine. Deferred siblings must all get explicit wins."""
from target import *
sys.path.insert(0,str(D.parent))
from model import Model
from hints import rank
from explore import probes
class Search:
    def __init__(self):
        self.policy=Model()
        self.leaf={};self.miss={};self.cache={}
        self.visited=0;self.cost=0
        self.clock=time.monotonic()
    def direct(self,q,cap):
        if q in self.leaf:return self.leaf[q]
        if self.miss.get(q,0)>=cap:return
        t,z=query(q,min(19,35-len(q)),cap,8)
        self.cost+=z
        if t:self.leaf[q]=t;return t
        self.miss[q]=cap
    def forced(self,q,k):
        if time.monotonic()-self.clock>135 or self.visited>=100:return
        if q in self.cache:return self.cache[q]
        self.cache[q]=None
        self.visited+=1
        if self.visited%5==1:print(seq(q[9:]),self.visited,self.cost,round(time.monotonic()-self.clock,2),flush=True)
        if len(q)>=32:return
        moves=list(dict.fromkeys([*rank(q,self.policy(q),6)[:4],*gate(q,6)[:6]]))
        opts=[]
        for b in moves:
            a=q+bytes([b]);m=reply_mask(a)
            if m is None:continue
            bad=[];ws=list(bits(m));pr=probes(a,ws)
            for w in pr:
                u=a+bytes([w])
                if not self.direct(u,5500):bad.append(u)
                if len(bad)>=3:break
            if len(bad)<3:
                opts.append((len(bad),int(len(ws)==1),b,a,ws,bad))
        opts.sort(key=lambda x:x[:2])
        for fail,cut,b,a,ws,bad in opts[:4]:
            if k>0 and fail>1:continue
            if k==0:print('ROOT',seq(a[3:]),'initial',seq(u[-1]for u in bad),flush=True)
            trail=[]
            for u in bad:
                if self.direct(u,65000):continue
                if k>7:break
                got=self.forced(u,k+1)
                if not got:break
                trail.extend(got)
            else:
                rows=[[a.hex(),'action'],*trail]
                for w in ws:
                    u=a+bytes([w])
                    if u not in self.leaf and u in bad:continue
                    t=self.direct(u,8500)or self.direct(u,95000)
                    if not t:break
                    rows.append([u.hex(),t])
                else:
                    print('closed',seq(a[3:]),len(rows),flush=True)
                    self.cache[q]=rows;return rows
def explore(job):
    name,q=job
    x=Search();t=x.forced(q,0)
    if t:dump(D/(name+'.json.gz'),t)
    print('search',name,bool(t),x.visited,x.cost,time.monotonic()-x.clock,flush=True)
if __name__=='__main__':
    qs=[('parallel1',p('J9 H6 K8 I7 K9 J6 K5')),('parallel2',p('J9 H6 K8 I7 K9 H9 H7')),('parallel3',p('J9 H6 K8 H7 H9 G5 K9'))]
    with mp.get_context('fork').Pool(3)as pool:pool.map(explore,qs)
