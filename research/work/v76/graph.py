from rules76 import *
import gc
gc.disable()
class Graph:
    def __init__(self):
        self.leaf={};self.options={};self.tried=set();self.won={};self.gaps={};self.tags=Counter()
    def leafadd(self,q,t,tag):
        if not t:return
        k=key(q)
        old=self.leaf.get(k)
        if not old or t[-1][1]<old[1][-1][1] or t[-1][1]==old[1][-1][1] and len(t)<len(old[1]):
            self.leaf[k]=(q,t,tag)
    def add(self,a):
        k=key(a[:-1])
        self.options.setdefault(k,{})[a]=None
    def pre(self):
        for j,(p,m)in E.items():
            if len(p)>3:self.add(p)
        for name in ('reuse/results','reuse/more','reuse/extra','results/speed','results/last','results/trial','results/wave','fast/extra','fast/extra2','fast/extra3','fast/extra4','fast/extra5'):
            path=HERE/(name+'.json.gz')
            if not path.exists():continue
            for j,w,t,*_ in read(path):
                if t:self.leafadd(E[j][0]+bytes([w]),t['nodes'],name)
        file=HERE/'fast/finish.json.gz'
        if file.exists():
            a=E[39476][0]+pos('C11 G11')
            self.add(a)
            for x,t,s in read(file):self.leafadd(a+bytes([x]),t['nodes'],'finish')
        for file in sorted((HERE/'switch').glob('full.json.gz')):
            for j,w,b,groups,d in read(file):
                p=E[j][0]+bytes([w,b]);self.add(p)
                for t,ws in groups:
                    for x in ws:self.leafadd(p+bytes([x]),t['nodes'],'response')
    def mat(self):
        for name in ('matrix','matrix2'):
            d=read(OUT/(name+'.json.gz'))
            act=Counter()
            for a,b,c,t,s in d:
                q=BASE+bytes([a,b,c])
                self.leafadd(q,t,name)
                act[a,b]+=1;act[c,b]+=1
            for (w,b),n in act.items():
                if n==220:self.add(BASE+bytes([w,b]))
    def extra(self):
        for path in sorted(OUT.glob('layer*.json.gz')):
            for h,group in read(path).items():
                a=bytes.fromhex(h);self.add(a)
                for w,t,s in group:
                    self.leafadd(a+bytes([w]),t,path.stem)
        for path in sorted(OUT.glob('patch1.json.gz')):
            for h,t,*_ in read(path):self.leafadd(bytes.fromhex(h),t,path.stem)
    def solve(self):
        self.won=dict(self.leaf);self.gaps={}
        for k,boards in sorted(self.options.items(),key=lambda t:-len(t[0])):
            for a in boards:
                m=required(a)
                if m is None:continue
                left=[w for w in bits(m)if key(a+bytes([w]))not in self.won]
                self.gaps[a]=left
                if not left and k not in self.won:self.won[k]=(a,None,'parent')
    def original(self):
        return {j:[w for w in bits(m) if key(p+bytes([w]))not in self.won]for j,(p,m) in E.items()}
    def show(self):
        d=self.original()
        print('uncovered',sum(map(len,d.values())),'parents',sum(map(bool,d.values())),'root',len(d[39504]),'leaves',len(self.leaf))
        for j,ws in sorted(d.items(),key=lambda x:-x[0]):
            if ws:print(j,seq(E[j][0]),len(ws),seq(ws))
    def roots(self):
        seen=set()
        for w in self.original()[39504]:
            q=BASE+bytes([w]);k=key(q)
            if k in seen:continue
            seen.add(k)
            opts=sorted((len(self.gaps[a]),a,self.gaps[a])for a in self.options[k] if a in self.gaps)
            print(cells(w),'=>',', '.join(seq(a[3:])+' '+seq(vals[:8])for _,a,vals in opts[:3]))
def load():
    g=Graph();g.pre();g.mat();g.extra();g.solve();return g
if __name__=='__main__':
    g=load();g.show();g.roots()
