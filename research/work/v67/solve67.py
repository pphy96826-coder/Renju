"""Break off only the refuted Black move. All retained subtrees must match the full position and frozen ranks."""
from pathlib import Path
import sys
D67=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(D67.parent/'solver-v66'/'src'))
from maxproof66 import *
from patch60 import Focus
import counter63,fastdead59 as tactic
from collections import defaultdict,Counter
from contextlib import contextmanager
import json,gzip
STEM=bytes.fromhex('704080')
DB67=D67/'tested.sqlite'
INPUTS={'nested.json':'d90bc5d655515c5e68bd0f26b778894fe55cb2ce291e0938cf96c3a241438873','second/tested.json':'3a105e42f0eea429192fd441ac28fa455c85d9a6e09a355ae63bc8d5c8e4f848','complete.json':'b0187a028d56c39bc6363e00ceceb851c02e659a24446af30f52cf580390c4ab'}
def ok():return live66() and not (D67/'STOP').exists()
def guard():
    check66()
    require(ok() and all(sha((HOME66/k).read_bytes()).hex()==v for k,v in INPUTS.items()),'snapshot altered')
def begin():
    guard();f=actual66()
    if not DB67.exists():
        tmp=D67/'db-tmp'
        copy_db(EXPERIMENT,tmp);tmp.replace(DB67)
    attach65(f,DB67);solve50.safe=ok
    load50(f,[str(HOME66/n/'children') for n in read(HOME66/'complete.json')['labels']])
    return f
@contextmanager
def engine():
    with tempfile.TemporaryDirectory(dir=D67) as td:
        u=Local8(td);u.counts=Counter()
        try:yield u
        finally:u.close()
def choices():
    doc=read(HOME66/'nested.json')
    group=[r for r in doc['rows'] if r['p'].startswith(STEM.hex())]
    require(len(group)==8 and {o['floor'] for r in group for o in r['options'] if o['b']==r['best']}=={1},'bad input')
    return group
def rows67():
    for r in choices():
        p=bytes.fromhex(r['p'])
        for o in r['options']:
            if o['floor']<1:continue
            require(o['mean']==1 and not o['shadow'] and len(o['ws'])==len(set(o['ws']))==len(o['after'])==8,'tie criterion')
            for w,z in zip(o['ws'],o['after']):
                q=p+bytes([o['b'],w])
                require(rt(q)==rt(bytes.fromhex(z['q'])) and z['value']['rate']==1,'wrong hint')
                yield r,o,q,z['value']
def rank5(o):
    l=[score(x['value']) for x in o['after']]
    return (max(l),sum(l),o['b'])
def initial():
    bag={};active=set()
    for r,o,q,z in rows67():
        k=rt(q)
        if o['b']==r['best']:active.add(k)
        prev=bag.get(k)
        if not prev or (o['b']==r['best'], -score(z))>prev[0]:bag[k]=((o['b']==r['best'],-score(z)),q,z)
    return bag,active
seed={}
class Retry(Focus):
    def solve(self,p,end):
        t=self.direct(p)
        if t:return t
        row=seed.get(rt(p),{})
        pv=row.get('pv') or []
        if pv:self.counts['prior_pv']+=1
        return self.visit(p,end,None,pv,0)
    def tryaction(self,p,b,v):
        d=super().tryaction(p,b,v)
        if not d:
            if p+bytes([b]) in self.edges:self.counts['local_refusal']+=1
            return
        if not d.get('terminal') and d['miss'] and counter63.cut(p,b,d['ws'],lambda q,c:repair8.forest.rank.get(rt(q+bytes([c])),[])[:8]):
            self.counts['local_refusal']+=1;return
        return d
    def probe(self,p,ms):
        remaining=self.end-time.monotonic()
        limit=min(int(remaining*620),1180 if len(p)==self.depth else 360 if len(p)<=self.depth+2 else 145 if len(p)<=self.depth+6 else 75)
        if limit<24:return []
        rows=fast55.Sprint.probe(self,p,limit)
        if rows and str(rows[0].get('eval','')).startswith('-'):
            self.counts['low']+=1;return []
        return rows
    def task50(self,p,sec,ms):
        self.end=time.monotonic()+sec
        return super().task50(p,sec,ms)
def runbatch(f,label,paths,sec,workers=12,bot=Retry):
    guard()
    dest=D67/label
    plan=dest/'plan.json'
    if plan.exists():paths=[bytes.fromhex(x) for x in read(plan)['tasks']]
    require(len(paths)==len(set(map(rt,paths)))>0,'empty or duplicate')
    solve50.Adaptive=bot
    for i in range(4):
        if (dest/'summary.json').exists():break
        try:work(f,str(dest),paths,{},sec,1200,workers)
        except (RuntimeError,TimeoutError,BrokenPipeError) as e:
            print('RETRY',str(e)[:90],flush=True)
            guard();time.sleep(1)
    require(read(dest/'summary.json')['complete'],'failed queue')
    guard();load50(f,[str(dest)])
def first(f):
    bag,active=initial()
    for k,(_,q,z) in bag.items():seed[k]=z
    with engine() as u:
        wait=[q for k,(_,q,z) in bag.items() if k in active and not u.direct(q)]
        print('TARGETS',len(bag),len(active),len(wait),flush=True)
        require(len(wait)==21,'v66 drift')
    runbatch(f,'retry',sorted(wait,key=lambda q:(q[3]!=36,-score(seed[rt(q)]),q)),17,11)
    tasks={};picks=[]
    with engine() as u:
        for r in choices():
            p=bytes.fromhex(r['p'])
            opts=[o for o in r['options'] if o['floor']==1 and o['b']!=r['best']]
            if not opts:continue
            o=min(opts,key=rank5)
            a=p+bytes([o['b']]);d=step(u,p,o['b'])
            require(d['ws']==o['ws'],'wrong rank')
            picks.append(dict(a=a.hex(),ws=d['ws'],missing=d['miss']))
            print('SWITCH',seq(a),rank5(o),len(d['miss']),flush=True)
            for w in d['miss']:
                q=a+bytes([w]);tasks.setdefault(rt(q),q)
    atomic(D67/'alternates.json',picks)
    runbatch(f,'safety',list(tasks.values()),13,12)
def report(f,label):
    out=[];claims=[]
    with engine() as u:
        for r in choices():
            p=bytes.fromhex(r['p'])
            for o in r['options']:
                if o['floor']!=1:continue
                b=o['b'];a=p+bytes([b])
                d=step(u,p,b);require(d and d['ws']==o['ws'],'bad rank')
                claim=None
                if not d['miss']:
                    tree=('g',b,tuple(d['ws']),{w:u.lookup(a+bytes([w])) for w in d['ws']})
                    c=u.issue(p,tree);claim=c['digest'];claims.append(c)
                out.append(dict(p=r['p'],b=b,ws=d['ws'],left=d['miss'],claim=claim))
                if b==r['best'] or len(d['miss'])<=3:print('CHECK',seq(a),seq(d['miss']),claim and c['nodes'],flush=True)
        atomic(D67/(label+'.json'),dict(base=HASH65,profile=ident8(),inputs=INPUTS,rows=out))
        (D67/(label+'.json.gz')).write_bytes(gzip.compress(js(claims).encode(),mtime=0))
        print('ISSUED',len(claims),flush=True)
    return out
if __name__=='__main__':
    f=begin();first(f);report(f,'initial');guard()
    print('END PHASE 1',flush=True)
