"""Rank frozen one-gap tasks by incremental effect on the whole AND/OR DAG.
Every suggestion still needs board replay, rank checking, and a positive certificate to publish."""
import fan47,rank47
from rank47 import *
import statistics
def build(h):
    tic=time.perf_counter
    out=analyze(h);paths=out['paths'];prior=set(out['prior']).intersection(paths)
    edges=[(k,b,ws,kids) for k,items in out['options'].items() for b,ws,kids in items]
    r=Referee();pins=V.proof_pins(True)
    try:
        # Check all alternatives used for joining a known or one-gap parent.
        banned=set();checks=0
        while True:
            g=fan47.Fan(row for row in edges if row[:2] not in banned)
            g.add(prior)
            invalid=[]
            for i,(k,b,ws,kids) in enumerate(g.arcs):
                if g.solved[i]<3:continue
                p=paths[k];a=p+bytes([b]);checks+=1
                replies=check_action(r,p,b)
                if not replies or not all(w in replies and V.in_area(w,a) for w in ws):invalid.append((k,b))
            if not invalid:break
            banned.update(invalid);require(len(banned)<500,'blocked candidate overflow')
        require(g.closed==g.rebuild(prior),'initial closure')
        keys=sorted(g.options());flags={};recent=set()
        if (HOME47/'r11'/('gaps-'+h+'.json')).exists():
            recent={board(moves(x['path'])) for x in read(HOME47/'r11'/('gaps-'+h+'.json'))['jobs'] if not x['verified']}
        n0=len(g.closed)
        cases=sorted(keys,key=sha)[:min(15,len(keys))]
        start=tic();slow=[g.rebuild(prior|{item}) for item in cases];naive=tic()-start
        start=tic();fast=[g.impact(item) for item in cases];incremental=tic()-start
        for item,y,t in zip(cases,slow,fast,strict=True):
            require(y==g.closed|{item}|{k for k,_ in t},'fan drift')
        require(len(g.closed)==n0,'mutated cache')
        rows=[]
        for c in keys:
            require(go(),'stop')
            q=paths[c]
            if c in recent or not reachable(q,r,pins):continue
            parents=g.impact(c)
            if not parents:continue
            links=[]
            for p,i in parents:
                _,b,ws,kids=g.arcs[i]
                a=paths[p]+bytes([b]);links.append(dict(after=seq(a),order=list(map(co,ws)),children=[k.hex() for k in kids]))
            size=out['cost'].get(c,1)
            rows.append(dict(path=seq(q),key=c.hex(),plies=len(q),count=len(parents),best=min(len(p)-1 for p,i in parents),links=links,estimate=size))
        rows.sort(key=lambda z:(z['best']-min(z['count']-1,8)*2,z['estimate'],z['plies'],z['key']))
        res=dict(tag=h,round=int(END.name.split('-')[-1]),initial=len(prior),reachable=len(paths),arcs=len(g.arcs),potential=len(g.closed)-len(prior),
                 excluded=len(banned),checked=checks,tests=len(cases),naive=naive,incremental=incremental,rows=rows,scope='advisory only')
        atomic(HOME47/(f"impact-{res['round']}-"+h+'.json'),res)
        print(h,'OK',len(g.arcs),n0-len(prior),len(banned),len(rows),max((t['count'] for t in rows),default=0),naive,incremental,flush=True)
    finally:r.close()
if __name__=='__main__':
    fan47.exercise()
    if '--end11' in sys.argv:
        END=HOME47/'end-11'
        require((END/'graph.sqlite3').is_file() and read(END/'audit.json')['round']==11,'checkpoint')
        rank47.END=END
    with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:pool.map(build,ROOTS)

