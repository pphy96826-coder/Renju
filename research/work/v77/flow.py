"""Cross-opening graph of candidate decisions. Only full replay certifies an edge."""
from orient import *
from checklocks import guard,must
def pos(s):return bytes(map(pt,s.split()))
def groupfile():
    for path in sorted(OUT.glob('pass-*.json.gz'))+[OUT/'newtriangle.json.gz',OUT/'broad.json.gz']:
        if path.is_file():yield path
    for path in sorted(OUT.glob('*patch*.json.gz'))+sorted(OUT.glob('wave*.json.gz')):yield path
TABLE=[[T.index(s.translate(T[INV[i]]))for i in range(8)]for s in T]
class Flow:
    def __init__(self):
        self.options=defaultdict(dict);self.leaf={};self.tactic={};self.trials=set()
        self.gaps={};self.best={};self.good={};self.tags=Counter()
        self.cur=original()
    def opt(self,a,tag):
        self.options[colored(a[:-1])].setdefault(a,tag)
    def add(self,q,t,tag):
        k,i=canon(q)
        self.trials.add(k)
        if not t or len(q)+t[-1][1]>35 or not guard(q,t):return
        x=self.leaf.get(k)
        if x is None or (t[-1][1],len(t))<(x[1][-1][1],len(x[1])):
            self.leaf[k]=q,t,tag,i
        self.tags[tag]+=1
    def load(self):
        for q,bs in self.cur.items():
            for b in bs:self.opt(q+bytes([b]),'old')
        for p,m in E.values():
            if len(p)>3:self.opt(p,'old')
        for a in main_actions():self.opt(a,'primary')
        for path in sorted(OUT.glob('opts*.json.gz')):
            for h in read(path):self.opt(bytes.fromhex(h),path.name.split('.')[0])
        for path in groupfile():
            for h,t,*_ in read(path):self.add(bytes.fromhex(h),t,path.name.split('.')[0])
        if (OUT/'triangle.json.gz').exists():
            for h,t in read(OUT/'triangle.json.gz').items():self.add(bytes.fromhex(h),t,'triangle')
    def proof(self,q):
        k=colored(q)
        if k in self.good:return self.good[k]
        if k in self.tactic:return self.tactic[k]
        key,j=canon(q);z=self.leaf.get(key)
        if z:
            p,t,tag,i=z;rot=TABLE[i][j]
            if guard(q,t,T[rot]):
                v=(q,move_tree(t,rot),tag)
                self.tactic[k]=v;return v
        return None
    def solve(self):
        self.good.clear();self.gaps.clear()
        for k,opts in sorted(self.options.items(),key=lambda x:-len(x[0])):
            for a,tag in opts.items():
                m=reply_mask(a)
                if m is None:continue
                gap=[w for w in bits(m)if not self.proof(a+bytes([w]))]
                self.gaps[a]=gap
                if not gap and k not in self.good:self.good[k]=(a,None,tag)
        self.left={p:[w for w in bits(m)if not self.proof(p+bytes([w]))]for p,m in E.values()}
        self.left={p:v for p,v in self.left.items()if v}
    def choices(self,q):
        out=[a for a in self.options.get(colored(q),{})if a in self.gaps]
        return sorted(out,key=lambda a:len(self.gaps[a]))
    def frontier(self):
        todo=defaultdict(list);self.stats={};self.plan={}
        # The cheapest immediate edge can hide hundreds of unresolved
        # grandchildren. Select on the union of unsolved canonical boards.
        @lru_cache(None)
        def leaves(q):
            opts=self.choices(q)
            if not opts:return frozenset([canon(q)[0]])
            def score(a):
                blocks=frozenset().union(*(leaves(a+bytes([w]))for w in self.gaps[a]))
                return len(blocks),len(self.gaps[a]),a,blocks
            _,_,a,blocks=min(map(score,opts))
            self.plan[colored(q).hex()]=a.hex()
            return blocks
        for g in TAG:
            p=ROOTS[g];report=Counter()
            def walk(q,anc):
                opts=self.choices(q)
                if not opts:
                    todo[q].append(anc);report['tips']+=1;return
                leaves(q);a=bytes.fromhex(self.plan[colored(q).hex()]);ws=self.gaps[a]
                for w in ws:walk(a+bytes([w]),anc+[len(ws)])
            for w in self.left.get(p,[]):
                q=p+bytes([w]);opts=self.choices(q)
                if opts:
                    leaves(q);report[str(len(self.gaps[bytes.fromhex(self.plan[colored(q).hex()])]))]+=1
                else:report['empty']+=1
                walk(q,[])
            self.stats[g]=dict(report)
        return todo
    def report(self,name):
        frontier=self.frontier()
        print('all',len(self.left),sum(map(len,self.left.values())),len(frontier),len(self.trials),len(self.leaf),len(self.good),flush=True)
        for g in TAG:
            z=[(p,ws)for p,ws in self.left.items()if group(p)==g]
            f=[q for q in frontier if group(q)==g]
            print(g,'old',len(z),sum(len(ws)for p,ws in z),'w4',len(self.left.get(ROOTS[g],[])),self.stats[g],'tip length',dict(Counter(map(len,f))),'top single parents',[(seq(p[3:]),v) for p,v in Counter(q[:-1]for q in f).most_common(3)],flush=True)
        dump(OUT/(name+'.json.gz'),dict(plan=self.plan,left={p.hex():w for p,w in self.left.items()},root={g:ROOTS[g].hex() for g in TAG},stats=self.stats,frontier={q.hex():anc for q,anc in frontier.items()},gaps={a.hex():ws for a,ws in self.gaps.items()if ws},tags=self.tags))
def load():
    t=time.monotonic();g=Flow();g.load();print('loaded',time.monotonic()-t,flush=True);g.solve();print('solved',time.monotonic()-t,flush=True);return g
if __name__=='__main__':
    load().report(sys.argv[1] if len(sys.argv)>1 else 'progress')
