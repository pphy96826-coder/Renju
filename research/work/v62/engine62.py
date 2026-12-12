"""Rank-compatible evidence pool, real board terminals, and incremental backward repair."""
from pair62 import *
from collections import defaultdict,Counter
from parallel56 import issue_group
def setup(f,u):
    actions,last=stage(f)
    w=ParallelPlan.__new__(ParallelPlan);w.f=f;w.u=u;w.positions=f.frontier();w.actions=actions
    w.claims={};w.tried=Counter();w.origins={};w.costs={};w.invalid=set();w.errors=Counter()
    w.rank={rt(bytes.fromhex(h)):(i,g['depth'],g['prefix'],s,g['gain'],len(g['paths'])) for g in read(S61/'next.json')['groups'] for h,i,s in zip(g['paths'],g['indices'],g['single'])}
    w.solve=types.MethodType(prune,w);w.filtered=set();w.cache={}
    w.previous=Counter(last)
    return w
def offer(w,a,ws,m,v):
    k=rt(a[:-1]);b=a[-1];t=w.actions.setdefault(k,{})
    if w.f.rank.get(rt(a),[])[:8]!=ws:return False
    row=[v,len(m),1,[],tuple(m)]
    if b not in t or (row[1],row[0])<(t[b][1],t[b][0]):t[b]=row
    fast55.history.setdefault(k,{})[b]=t[b][:4]
    return True
def seed(w):
    f=w.f
    stats=Counter()
    def plant(p,t):
        k=rt(p)
        if k in f.trees:return
        f.trees[k]=t;stats['inserted']+=1
        if t[0]=='g':
            for v,c in t[3].items():plant(p+bytes([t[1],v]),c)
    def load(c):
        g=c['graph'];p=bytes(g['path']);reg=required(V,g)
        if rt(p) in f.trees:stats['existing']+=1;return
        require(validate8(g,reg,repair8.profile,35).hex()==c['digest'],'malformed')
        if not all(f.rank.get((p[:2].hex(),bytes.fromhex(h)),[])[:8]==ws for h,ws in reg.items()):
            stats['conflict']+=1;return
        plant(p,V.from_json(g));stats['adopted']+=1
    def run(folder):
        for x in pack(str(folder)):
            p=bytes.fromhex(x['path']);w.previous[rt(p)]+=1
            for c in x['proofs']:load(c)
            for d in x['gaps']:
                if offer(w,bytes.fromhex(d['a']),d['ws'],d['miss'],d['value']):stats['suggestions']+=1
    for n in ['trial-0','trial-3','trial-1','trial-2']+read(HOME60/'joint.json')['inputs']+['sibling-'+str(n) for n in range(3)]:run(HOME60/n)
    for n in ('direct-61','exchange-61'):run(HOME61/n)
    for c in read(HOME60/'rebuilt.json').values():load(c)
    for x in read(HOME60/'top-3.json')['closed'].values():load(x['proof'])
    for wave in read(HOME60/'climbed.json')['waves']:
        for path in (HOME60/wave['name']).glob('*.json.gz'):
            c=json.loads(gzip.decompress(path.read_bytes()))['proof']
            if c:load(c)
    for row in read(HOME61/'priorities.json')['rows']:
        p=bytes.fromhex(row['p'])
        for opt in row['options']:
            a=p+bytes([opt['b']])
            if rt(a) not in f.rank:
                d=step(w.u,p,opt['b'])
                if not d or d.get('terminal'):continue
                supplements(f);offer(w,a,d['ws'],d['miss'],25)
            else:offer(w,a,opt['ord'],opt['miss'],25)
    print('SEED',stats,len(f.trees),len(w.actions),flush=True)
    return stats
def summaries(folder):
    doc=read(folder/'summary.json')
    return dict(**doc['stats'],seconds=doc['seconds'])
def refresh(w):
    w.filtered.clear();w.cache={}
    return w.examine()
def pack_todo(todo):return {p.hex():[q.hex() for q in qs] for p,qs in todo.items()}
def start():
    f=init()
    if not DB62.exists():copy_db(HOME61/'cross.sqlite',DB62)
    bind62(f,DB62)
    with tempfile.TemporaryDirectory(dir=HOME62) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=setup(f,u);seed(w)
            from choose62 import search
            search(w)
        finally:u.close()
if __name__=='__main__':start()
