"""Isolated scheduling experiment. No production writes and no changes to the rank snapshot."""
from pathlib import Path
import sys
D68=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(D68.parent/'solver-v67'/'src'))
from publish67 import *
HASH67='a5d42a269b178f428ba4f95edef40e6efde9761c3d0fc19227f29689c798971a'
DB68=D68/'study.sqlite'
def live68():return ok() and not (D68/'STOP').exists() and read(D67/'current.json')['sha256']==HASH67
def check68():
    guard()
    require(live68() and sha((DEST/'delta.json').read_bytes()).hex()==HASH67,'current snapshot')
@contextmanager
def trial():
    with tempfile.TemporaryDirectory(dir=D68) as td:
        u=Local8(td);u.counts=Counter()
        try:yield u
        finally:u.close()
def start68():
    check68();t=time.monotonic()
    f=actual66()
    if not DB68.exists():
        tmp=D68/'copy.tmp';copy_db(DB67,tmp);tmp.replace(DB68)
    attach65(f,DB68);solve50.safe=live68;seal51.live=live68
    supplements(f)
    c=read(D67/'final-J7.json')['claim']
    require(c['digest']==DIGEST,'changed witness')
    install(f,c)
    require([p.hex() for p in f.frontier()]==read(DEST/'frontier.json')['paths'],'scope')
    print('INIT',round(time.monotonic()-t,2),flush=True)
    return f
def play(f,name,paths,sec=12,n=10,bot=Retry):
    check68()
    require(paths and len(set(map(rt,paths)))==len(paths),'tasks')
    out=D68/name
    solve50.Adaptive=bot
    if not (out/'summary.json').exists():
        work(f,str(out),paths,{},sec,1200,n)
    require(read(out/'summary.json')['complete'],'incomplete')
    check68();load50(f,[str(out)])
def incorporate(f,src,label):
    for doc in pack(str(D68/label)):
        for d in doc['gaps']:
            a=bytes.fromhex(d['a']);k=rt(a[:-1]);b=a[-1]
            if b not in src[k] or len(src[k][b]['miss'])>len(d['miss']):src[k][b]=d
def bootstrap(f):
    t=time.monotonic();labels=read(D67/'verification.json')['labels']
    dirs=[HOME66/n/'children' for n in read(HOME66/'complete.json')['labels']]+[D67/n for n in labels]
    load50(f,list(map(str,dirs)))
    src=actions(labels)
    for p,b,ws,best in approved():
        src[rt(p)].setdefault(b,dict(a=(p+bytes([b])).hex(),ws=ws,value=0 if best else 1,miss=ws))
    for claim in json.loads(gzip.decompress((D67/'support.json.gz').read_bytes())):
        g=claim['graph'];k=rt(bytes(g['path']))
        require(validate8(g,required(V,g),repair8.profile,35).hex()==claim['digest'],'support')
        f.trees.setdefault(k,V.from_json(g))
    parents()
    print('IMPORT',round(time.monotonic()-t,2),len(src),flush=True)
    return src
P=bytes.fromhex('704080246232')
def inspect68(f,src,tag):
    with trial() as u:
        solver=Solver(f,u,src)
        r=next(r for r in read(D67/'pivot.json')['rows'] if r['p']==P.hex())
        opts=[]
        for o in r['options']:
            if o['floor']!=max(x['floor'] for x in r['options']):continue
            b=o['b'];a=P+bytes([b])
            d=step(u,P,b);require(d['ws']==o['ws'],'rank changed')
            left={}
            for v in d['miss']:
                terms=solver.expand(a+bytes([v]))
                if terms:left[str(v)]=[x.hex() for x in terms.values()]
            d=step(u,P,b)
            require(set(d['miss'])==set(map(int,left)),'merge mismatch')
            print('ACTIVE',seq(a),[(co(int(x)),len(y)) for x,y in left.items()],flush=True)
            opts.append(dict(b=b,ws=d['ws'],left=left))
            if not d['miss']:
                t=graft(u,P,b,d['ws']);f.trees[rt(P)]=t
                parent=graft(u,P[:4],P[4],None)
                if parent:
                    c=u.issue(P[:4],parent)
                    print('COMPLETE G13',c['nodes'],c['digest'],flush=True)
                    atomic(D68/(tag+'-parent.json'),c)
            for v in o['ws']:
                if v not in d['miss']:
                    q=a+bytes([v]);t=u.lookup(q)
                    if t and not (D68/(q.hex()+'.json')).exists():
                        c=u.issue(q,t);atomic(D68/(q.hex()+'.json'),c)
        f.trees.update(u.memo)
        atomic(D68/(tag+'.json'),opts)
    return opts
def run():
    f=start68();src=bootstrap(f)
    rows=inspect68(f,src,'before')
    x=min(rows,key=lambda z:(len(z['left']),sum(map(len,z['left'].values()))))
    prior=Counter(rt(bytes.fromhex(h)) for n in read(D67/'verification.json')['labels'] for h in read(D67/n/'plan.json')['tasks'])
    tasks={}
    for w,terms in sorted(x['left'].items(),key=lambda e:len(e[1])):
        for h in terms:
            p=bytes.fromhex(h);k=rt(p)
            if len(p)<34 and not tactic.exclude(p) and not prior[k] and k not in f.trees:tasks.setdefault(k,p)
    print('UNSEEN',len(tasks),flush=True)
    if tasks:
        play(f,'target',list(tasks.values())[:36],12,10)
        incorporate(f,src,'target')
    inspect68(f,src,'after');check68()
    print('FINISHED',flush=True)
if __name__=='__main__':run()
