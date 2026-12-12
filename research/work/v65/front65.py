"""Test L12 on both move orders, and transfer only exact, verified subtrees."""
from pathlib import Path
import sys
HOME65=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME65.parent/'solver-v64'/'src'))
from reload64 import *
from live64 import EarlyBlack
from bench64 import warm64
from collections import Counter,defaultdict
S64=HOME64/'result'
DB65=HOME65/'search.sqlite'
AA=bytes.fromhex('7061627e546f5351')
BB=bytes.fromhex('7061627e5471517d')
TARGETS=[(AA,70),(BB,70),(BB,83),(BB,99),(AA,96)]
def live65():return live64() and not (HOME65/'STOP').exists()
def attach65(f,db):
    use(f,db);solve50.safe=live65;repair51.HOME51=HOME65;seal51.live=live65
def prepare65():
    locked64();require(live65(),'stopped')
    f=load64(False);attach65(f,DB64);supplements(f)
    install64(f)
    require(cover_actual(f)==read(S64/'coverage.json') and obligations(f)==read(S64/'edges.json')['open'],'join mismatch')
    if not DB65.exists():copy_db(STORE64,DB65)
    attach65(f,DB65);supplements(f)
    return f
def collect65(f,u):
    w=warm64(f,u);w.tried.clear()
    w.rank={rt(bytes.fromhex(h)):(i,g['depth'],g['prefix'],s,g['gain'],len(g['paths'])) for g in read(S64/'next.json')['groups'] for h,i,s in zip(g['paths'],g['indices'],g['single'])}
    pos=set(map(rt,w.positions));require(set(w.rank)==pos,'wrong rank keys')
    w.retested=set()
    for r in read(HOME64/'complete.json')['rows']:
        if r['category']=='active' and r['event']:
            k=rt(bytes.fromhex(r['p']));b=r['b'];w.invalid.add((k,b));w.retired[k].add(b)
    stats=Counter()
    for folder in ('jumps','redirect','pool'):
        for row in read(HOME64/(folder+'.json'))[{'jumps':'rows','redirect':'queue','pool':'trials'}[folder]]:
            p=bytes.fromhex(row['p'])
            for o in row['options']:
                if o.get('state','tested')!='tested' or 'ws' not in o:continue
                a=p+bytes([o['move']])
                if offer(w,a,o['ws'],o['miss'],score(o)):stats['imported']+=1
    for k,bs in w.retired.items():
        for b in bs:fast55.history.get(k,{}).pop(b,None)
    risk63.retired=w.retired;print('PREPARED',stats,len(f.trees),len(w.positions),flush=True)
    return w
def focus(w):
    reports=[]
    for p,b in TARGETS:
        a=p+bytes([b]);d=step(w.u,p,b)
        require(d and not d.get('terminal'),'missing opening')
        pending={}
        for v in d['miss']:
            q=a+bytes([v]);pending[str(v)]=[r.hex() for r in w.solve(q)]
        d=step(w.u,p,b)
        if not d['miss']:
            t=('g',b,tuple(d['ws']),{v:w.u.lookup(a+bytes([v])) for v in d['ws']})
            require(all(t[3].values()),'missing child')
            if not w.u.lookup(p):w.u.memo[rt(p)]=t
        reports.append(dict(p=p.hex(),b=b,ws=d['ws'],miss=d['miss'],tasks=pending))
        print('FOCUS',seq(a),seq(d['miss']),{k:len(z) for k,z in pending.items()},flush=True)
    return reports
def seedjobs(w,rows):
    orders=[];tasks={};todo={}
    for r in rows:
        p=bytes.fromhex(r['p']);b=r['b']
        for v in r['miss']:
            q=p+bytes([b,v]);todo[rt(q)]=q
    for q in todo.values():
        d=measure(w.u,q,1650,2)
        for x in d:
            b=x['move'];a=q+bytes([b]);z=step(w.u,q,b)
            if not z or z.get('terminal'):continue
            x.update(ws=z['ws'],miss=z['miss'])
            for v in z['miss']:tasks[rt(a+bytes([v]))]=a+bytes([v])
        orders.append(dict(p=q.hex(),options=d))
        print('ANALYZE',seq(q),[(seq([x['move']]),x['eval'],len(x.get('miss',[])))for x in d],flush=True)
    supplements(w.f)
    for l in orders:
        p=bytes.fromhex(l['p'])
        for x in l['options']:
            if 'ws' not in x:continue
            a=p+bytes([x['move']])
            require(offer(w,a,x['ws'],x['miss'],score(x)),'unranked')
    atomic(HOME65/'first.json',orders)
    # Keep the two L12 variations and I10/H10 together. Add secondary variations after the two main attacks.
    first=list(todo.values())[:3];select={rt(t):t for t in first}
    for x in orders[:3]:
        for o in x['options']:
            for v in o.get('miss',[]):q=bytes.fromhex(x['p'])+bytes([o['move'],v]);select.setdefault(rt(q),q)
    for t in list(todo.values())[3:]+list(tasks.values()):
        if len(select)>=61:break
        select.setdefault(rt(t),t)
    return list(select.values())
def start65():
    f=prepare65()
    with tempfile.TemporaryDirectory(dir=HOME65) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=collect65(f,u);rows=focus(w)
            tasks=seedjobs(w,rows);locked64()
            name='paired0';root=HOME65/name
            solve50.Adaptive=EarlyBlack
            if not (root/'summary.json').exists():work(f,str(root),tasks,{},12,1200,12)
            w.ingest(str(root));w.filtered.clear();w.cache={}
            more=focus(w);pending=refresh(w)
            print('PROVED',len(w.claims),'tasks',sum(map(len,pending.values())),flush=True)
            atomic(HOME65/'trace0.json',dict(focus=more,todo=pack_todo(pending)))
            repair51.receipt(w.claims,'receipts0')
            print('END FIRST',flush=True)
        finally:u.close()
if __name__=='__main__':start65()
