"""Rank unresolved continuations by marginal reuse and pass the strongest sibling into the root attack."""
from pathlib import Path
import sys
HOME57=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME57.parent/'solver-v56'/'src'))
from reload56 import *
from parallel56 import ParallelPlan
from near56 import previous as history56
from collections import Counter,defaultdict
HASH56='d544a9a9c97e7c2ef7fdc69bff06972021dc8ff273b7087d91efc043d72f6507'
S56=HOME56/'result'
DB57=HOME57/'order.sqlite'
def live57():return live56() and not (HOME57/'STOP').exists()
def guard57():
    guard56()
    require(live57() and read(HOME56/'current.json')['sha256']==HASH56 and sha((S56/'delta.json').read_bytes()).hex()==HASH56,'wrong prior')
    require(sha((S56/'frontier.json').read_bytes()).hex()=='3ad08c55d228cedc643302d5676779c4371c59ae0808135a027d49ebf765fd8e','bad frontier')
def restore57():
    guard57()
    f=resume56()
    if not DB57.exists():copy_db(DB56,DB57)
    repair8.STORE=seed50.stitch8.STORE=DB57;supplements(f)
    repair51.HOME51=HOME57;seal51.live=live57;solve50.safe=live57
    return f
class Shared(Sprint):
    def solve(self,p,end):
        # Use only an action proposal. tryaction() still ranks the actual children,
        # direct() checks threats, and issue() replays each positive graph.
        if len(p)<4:return super().solve(p,end)
        a=p[:-1];ws=self.rank8(p[:-2],p[-2])
        require(p[-1] in ws,'child is not in the frozen list')
        donor=None
        for w in ws[:ws.index(p[-1])]:
            z=self.lookup(a+bytes([w]))
            if z and z[0]=='g' and z[1] not in p and V.in_area(z[1],p):
                donor=z;self.counts['strong_pick']+=1;break
        return self.visit(p,end,donor,[],0)
def dispatch(w,todo,cap,turn):
    shared=Counter(rt(q) for group in todo.values() for q in group)
    feedback=defaultdict(int)
    for p in todo:
        for q in todo[p]:feedback[rt(q[:-1])]+=1
    tasks={};selected=[]
    def priority(p):
        i,depth,prefix,single,gain,group=w.rank[rt(p)]
        terms=todo[p]
        value=1+1.45*single+.65*gain/group+.35*(i>=4)+.5*(depth>=10)
        price=sum((1+1.3*w.tried[rt(t)])/(shared[rt(t)]*(1+.1*min(3,feedback[rt(t[:-1])]-1))) for t in terms)
        return (price/value,-single,group,i,-len(p),p)
    for p in sorted(todo,key=priority):
        qs=todo[p]
        if any(len(q)>=34 or w.tried[rt(q)]>=2 for q in qs):continue
        remaining=[q for q in qs if rt(q) not in tasks]
        if len(tasks)+len(remaining)>cap:continue
        for q in remaining:tasks[rt(q)]=q
        selected.append(p)
    # A continuation with a failed critical child is skipped above. Reserve the
    # residual headroom to test fresh Black variations on the original board.
    supplement=0
    for p in sorted(todo,key=priority):
        if len(tasks)>=cap+8:break
        if w.tried[rt(p)] or rt(p) in tasks or p in selected:continue
        if turn<2 and w.rank[rt(p)][0]<4:continue
        tasks[rt(p)]=p;supplement+=1
    def order(q):
        a=rt(q[:-1]);row=w.f.rank[a]
        return (-shared[rt(q)],-feedback[a],row.index(q[-1]),q)
    print('SCHEDULE',turn,len(selected),len(tasks),supplement,flush=True)
    return sorted(tasks.values(),key=order)
def run():
    f=restore57();grow(f)
    with tempfile.TemporaryDirectory(dir=HOME57) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=ParallelPlan(f,u);history56(f,w)
            for label in read(HOME56/'joint.json')['inputs']:w.ingest(str(HOME56/label))
            w.rank={rt(bytes.fromhex(h)):(i,g['depth'],g['prefix'],s,g['gain'],len(g['paths'])) for g in read(S56/'next.json')['groups'] for h,i,s in zip(g['paths'],g['indices'],g['single'])}
            w.tried.clear();labels=[];summary=[]
            # Separate task targets and original proof claims, retain exact successes after each wave.
            plan=[(5,103),(6,101),(6,94),(7,92),(7,90),(8,88),(8,88),(9,82)]
            for j in range(len(plan)+1):
                guard57();todo=w.examine()
                name='share-issued'+str(j)
                repair51.receipt(w.claims,name)
                print('SCORE',j,len(w.claims),sum(w.rank[k][0]>=4 for k in w.claims),len(todo),sum(map(len,todo.values())),flush=True)
                record=dict(base=HASH56,profile=ident8(),inputs=list(labels),labels=[name],summary=summary,
                        todo={p.hex():[q.hex() for q in ts] for p,ts in todo.items()})
                atomic(HOME57/'share.json',record)
                if not todo or j==len(plan):break
                sec,cap=plan[j];tasks=dispatch(w,todo,cap,j)
                if not tasks:break
                tag='share-work'+str(j);root=HOME57/tag
                if not (root/'summary.json').exists():
                    solve50.Adaptive=Shared
                    work(f,str(root),tasks,{},sec,450,12)
                require(read(root/'plan.json')['tasks']==[p.hex() for p in tasks],'drift')
                w.ingest(str(root));labels.append(tag)
                stats=Counter()
                for x in pack(str(root)):
                    b=x['counts']
                    stats.update(tasks=1,solved=int(x['closed']),picks=b.get('strong_pick',0),sibling=b.get('root_sibling',0))
                summary.append(dict(stats));print('SIBLINGS',tag,stats,flush=True)
            require(not (HOME57/'joint.json').exists(),'release exists')
            guard57();repair51.receipt(w.claims,'joint-issued')
            record['labels']=['joint-issued'];atomic(HOME57/'joint.json',record)
            print('END SHARE',len(w.claims),flush=True)
        finally:u.close()
if __name__=='__main__':run()
