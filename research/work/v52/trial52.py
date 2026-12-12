"""Try a locally aligned Black move, then rebuild on the actual board and its frozen replies."""
from base52 import *
import trial51
from trial51 import Try,record,kind,buildbook
from lines52 import Lines,tests52
def explain(h):
    r=record(h)
    r.update(axes=list(h[-1][2:4]),contacts=h[-1][4],force=h[-1][5],common=h[-1][6],outside_difference=h[-1][7])
    return r
class Cross(Try):
    def solve(self,p,end):
        # Bound failed descendants so the first suggestion cannot consume all attempts.
        for hint in self.plan:
            self.remaining=8
            t=self.walk(p,end,[hint],0)
            if t:return t
            if time.monotonic()>end:break
def run():
    tests52();f=restore52()
    trial51.Book=Lines;trial51.record=explain
    lib=trial51.book=buildbook(f)
    avoid=defaultdict(set)
    for name in ['transforms','local-windows']:
        for h,opts in read(HOME51/(name+'.json'))['candidates'].items():
            avoid[bytes.fromhex(h)].update(x['move'] for x in opts)
    parents=[]
    for k,ws in f.gaps.items():
        q=f.paths[k];m=f.actions[k]
        if len(q)<6 or any(rt(q+bytes([m,w])) in f.paths for w in ws):continue
        parents.append(q);avoid[q].add(m)
    lib.ignored=avoid
    todo=f.frontier()+parents
    options=trial51.options={}
    for j,p in enumerate(todo):
        options[rt(p)]=lib.propose(p,4)
        if j%150==149:print('MAPPED',j+1,flush=True)
    matched=sorted([q for q in todo if options[rt(q)]],key=lambda q:(-len(q),q not in parents,q))
    doc=dict(base=BASE,profile=ident8(),parents=[p.hex() for p in parents],candidates={p.hex():list(map(explain,options[rt(p)])) for p in todo})
    atomic(HOME52/'cross.json',doc)
    print('CANDIDATES',len(matched),len(todo),Counter(kind(options[rt(p)][0][1]) for p in matched),flush=True)
    solve50.Adaptive=Cross
    for name,subset in [('deep',[p for p in matched if len(p)>=10]),('early',[p for p in matched if len(p)<10])]:
        label=str(HOME52/('axes-'+name))
        if not (Path(label)/'summary.json').exists():work(f,label,subset,{},2.6,800,7)
        print('DONE',name,[(seq(bytes.fromhex(x['path'])),x['witness']['kind']) for x in pack(label) if x['closed']],flush=True)
if __name__=='__main__':run()

