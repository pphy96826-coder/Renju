"""Read-only restoration of the v69 E11 trial. All writable state lives in solver-v70.

Run from puyue-i7-stage as python3 -Bu .../solver-v70/src/recover70.py.
No production root, rank database or scheduler is switched by this file.
"""
from pathlib import Path
import sys
D70=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(D70.parent/'solver-v69'/'src'))
from force69 import *
import os,hashlib,forest69
DB70=D70/'ranks.sqlite'
BASE69='694d5884faee776cf32f85bf5079324806af105cc4df5a9a220cb5ec0c039617'

def live70():
    return live69() and not (D70/'STOP').exists()

def safe70():
    safe69()
    require(live70(),'v70 stopped')
    return True

@contextmanager
def local70():
    with tempfile.TemporaryDirectory(dir=D70) as td:
        u=Local8(td);u.counts=Counter()
        try:yield u
        finally:u.close()

def fingerprint69():
    h=hashlib.sha256()
    for n in ['waves.json','pivot.json','deep-pivot.json','change']+['run'+str(i) for i in range(6)]:
        path=D69/n
        files=sorted(path.glob('*.json*')) if path.is_dir() else [path]
        for file in files:
            raw=file.read_bytes()
            if file.suffix=='.gz':raw=gzip.decompress(raw)
            h.update(str(file.relative_to(D69)).encode()+b'\0'+sha(raw))
    return h.hexdigest()

def base70():
    safe70()
    require(DB69.is_file() and EXPERIMENT.is_file(),'missing rank baseline')
    if not DB70.exists():
        with tempfile.TemporaryDirectory(dir=D70) as td:
            path=Path(td)/'copy.sqlite'
            copy_db(DB69,path)
            try:os.link(path,DB70)
            except FileExistsError:pass
    require(not DB70.samefile(DB69) and DB70.resolve().parent==D70,'unisolated DB')
    f=init66()
    attach65(f,DB70)
    solve50.safe=seal51.live=live70
    repair51.HOME51=D70
    supplements(f)
    fast55.history={}
    return f

def replay_wave70(f,src,main,deep):
    """Match the v69 scheduler's in-memory grafts, not only its batch files."""
    with local70() as u:
        s=Solver(f,u,src)
        closed=[p.hex() for p,_,_ in main if not s.expand(p)]
        for p,_,_ in sorted(deep,key=lambda x:-len(x[0])):
            if p[:6].hex() not in closed:s.expand(p)
        f.trees.update(u.memo)
    return closed

def recover():
    t=time.monotonic()
    safe70()
    require(fingerprint69()==BASE69,'v69 inputs changed')
    f=base70()
    blob=BLOB.read_bytes()
    require(read(D69/'cache.json')==dict(**context(),digest=sha(blob).hex()),'wrong cache')
    edges,prior,trees=Safe(io.BytesIO(blob)).load()
    del blob
    require(len(trees)==160578 and len(prior)==1225,'unexpected v69 cache')
    src=defaultdict(dict,edges);f.trees.update(trees)
    parents()
    prev=forest69.local
    try:
        forest69.local=local70
        main=apply_scores(f,src)
        deep=apply_scores(f,src,'deep-pivot.json')
    finally:forest69.local=prev
    require({p.hex():old for p,old,_ in main}==focus(),'changed focus')
    waves=read(D69/'waves.json')
    require(waves['base']==BASE68 and len(waves['records'])==7,'changed history')
    for i,w in enumerate(waves['records']):
        safe70()
        closed=replay_wave70(f,src,main,deep)
        require(closed==w['closed'],'wave %d mismatch %r'%(i,closed))
        if i==6:break
        d=D69/('run'+str(i))
        paths=past([d])
        require(not paths&prior and len(paths)==len(read(d/'plan.json')['tasks']),'duplicate tasks')
        absorb(f,src,d);prior.update(paths)
    print('RECOVER70',len(prior),len(f.trees),closed,round(time.monotonic()-t,3),flush=True)
    return f,src,prior,t,main,deep

def verify70(f,src,dest=None,workers=8):
    """Certify the selected eight Black-5 lines and each resolved original focal White-6."""
    safe70()
    require(fingerprint69()==BASE69 and repair8.STORE==DB70,'baseline/DB changed')
    begin=time.monotonic()
    dest=Path(dest) if dest is not None else D70
    dest.mkdir(exist_ok=True)
    claimdir=dest/'claims';claimdir.mkdir(exist_ok=True)
    state=read(D68/'session.json')['history'][-1]
    refs=focus()
    todo={};prior={};pending={};closed=[];order={};parents_done=[]
    def add(p,t):
        require(t is not None and reachable8(p,u.r,u.pins),'missing proof or prefix '+p.hex())
        todo[p.hex()]=(p,t)
    with local70() as u:
        s=Solver(f,u,src)
        white4=u.rank8(STEM[:-1],STEM[-1])
        require([bytes.fromhex(h)[3] for h in state['selected']]==white4 and len(set(white4))==8,'root order')
        order[STEM.hex()]=white4
        for h in refs:
            p=bytes.fromhex(h)
            terms=s.expand(p)
            if terms:pending[h]=sorted(q.hex() for q in terms.values())
            else:
                add(p,u.lookup(p))
                closed.append(h)
        require(set(read(D69/'waves.json')['records'][-1]['closed'])<=set(closed),'lost v69 progress')
        for h in state['selected']:
            a=bytes.fromhex(h);p=a[:-1];b=a[-1]
            row=next(z for z in state['choices'] if z['a']==h)
            ws=row['ws']
            require(a[:3]==STEM and len(a)==5 and u.rank8(p,b)==ws and len(set(ws))==8,'chosen order')
            order[h]=ws
            qs=[a+bytes([w]) for w in ws]
            require(all((q.hex() in refs)==(q[-1] in row['left']) for q in qs),'focus mismatch')
            if p.hex() in state['claims']:
                c=read(D68/'claims'/(p.hex()+'.json'))
                require(c['digest']==state['claims'][p.hex()],'old claim replaced')
                prior[p.hex()]=c
                add(p,V.from_json(c['graph']))
            elif not any(q.hex() in pending for q in qs):
                add(p,graft(u,p,b,ws))
            else:
                for q in qs:
                    if q.hex() not in pending:add(q,u.direct(q))
                continue
            t=todo[p.hex()][1]
            require(t[0]=='g' and t[1]==b and list(t[2])==ws,'wrong parent')
            parents_done.append(p.hex())
        if len(parents_done)==8:
            add(STEM[:-1],('g',STEM[-1],tuple(white4),{v:todo[(STEM+bytes([v])).hex()][1] for v in white4}))
        f.trees.update(u.memo)
    supplements(f);seal51.book=f.rank;seal51.live=live70
    print('REPLAY70',len(todo),'jobs',len(closed),'closed',list(pending),'pending',flush=True)
    with mp.get_context('fork').Pool(min(workers,len(todo))) as pool:
        results=pool.map(seal51.link_chunk,[[pair] for pair in todo.values()],chunksize=1)
    claims={};counts={};ranks={}
    def bind(q,ws):
        require(f.rank[rt(q)][:8]==ws and len(set(ws))==8,'rank drift')
        ranks.setdefault(rt(q),(q.hex(),ws))
    for h,ws in order.items():bind(bytes.fromhex(h),ws)
    for h,(c,) in zip(todo,results):
        g=c['graph'];p=bytes.fromhex(h)
        require(bytes(g['path'])==p and len(g['nodes'])==c['nodes'] and
            validate8(g,required(V,g),repair8.profile,35).hex()==c['digest'],'wrong replay')
        if h in prior:require(prior[h]==c,'old proof altered')
        stack=[(p,0)];seen=set()
        while stack:
            q,i=stack.pop()
            if i in seen:continue
            seen.add(i)
            node=g['nodes'][i]
            if 'white' not in node:continue
            a=q+bytes([node['black']]);bind(a,node['order'])
            stack.extend((a+bytes([w]),node['white'][str(w)]) for w in node['order'])
        require(len(seen)==c['nodes'],'unused nodes')
        claims[h]=c['digest'];counts[h]=c['nodes']
        atomic(claimdir/(h+'.json'),c)
    coverage=0
    for h in state['selected']:
        if h[:-2] in claims:coverage+=8
        else:coverage+=sum((h+bytes([w]).hex()) in claims for w in order[h])
    require(coverage==state['coverage']+len(closed)==64-len(pending),'coverage')
    require(set(closed)<=claims.keys() and not pending.keys()&claims.keys(),'unreplayed focus')
    safe70()
    atomic(dest/'ranks.json',sorted(ranks.values()))
    doc=dict(base=HASH67,trial=BASE68,waves=BASE69,profile=ident8(),stem=STEM.hex(),order=order,
        closed=closed,pending=pending,coverage=coverage,parents=parents_done,claims=claims,nodes=counts,
        ranks=sha((dest/'ranks.json').read_bytes()).hex(),orders=len(ranks),seconds=round(time.monotonic()-begin,3))
    atomic(dest/'verified.json',doc)
    print('VERIFIED70',coverage,len(parents_done),len(claims),len(ranks),doc['seconds'],flush=True)
    return doc

if __name__=='__main__':
    f,src,prior,t,main,deep=recover()
    verify70(f,src)
