"""OR policies are hints. AND coverage always comes from the same eight ranked actions."""
from drive74 import *
import branch74,longfeed74,spine74,hunt74,issue74,gpurank74,share74,floorplus74,openplus74,verifypara74,failures74,fair74,pressure74,sweep74,transfer_more,harvestplus74
from horizon74 import Bound,c_foul
from prefetch74 import confirm33
def shape_key(p):return (p[:2],board(p))
def coverage(f,qs,done):
    data=read(DEST/'edges.json')['open']
    parents={rt(bytes.fromhex(row['path'])):row for row in data}
    need={rt(p):p for p in qs}
    below={}
    def walk(p):
        k=rt(p)
        if k in done:return set()
        if k in need:return {k}
        d=parents.get(k)
        if not d:return set()
        a=p+bytes([d['b']])
        result=set()
        for w in d['need']:result.update(walk(a+bytes([w])))
        below[d['path']]=result
        return result
    for x in data:
        if len(x['path'])==4:walk(bytes.fromhex(x['path']))
    above=defaultdict(list)
    for p,items in below.items():
        for k in items:above[k].append(p)
    return below,above

def hydrate(f):
    with sqlite3.connect(DB74.as_uri()+'?mode=ro',uri=True) as db:
        for h,k,v in db.execute("select h,a,ord from extra where length(path)>=27"):
            r=f.rank.get((h,k),[])
            if len(r)>=8:continue
            ws=list(v)
            require(ws[:len(r)]==r and len(ws)==len(set(ws))==8,'rank conflict')
            f.rank[h,k]=ws

def priority(f,qs,book,counter,alt,i):
    if not getattr(fair74,"frozen",False):
        gc.collect();gc.freeze();fair74.frozen=True
    hydrate(f)
    import split74
    split74.collect(f,book)
    import elastic74
    elastic74.collect(f,book,counter)
    branch74.restore(f)
    branch74.progress(f,i)
    paused=failures74.recent(i)
    import commit74
    commit74.install()
    done=commit74.pending()|commit74.signed_keys()
    todo={rt(p):p for p in qs}
    below,above=coverage(f,qs,done)
    prior=read(D74/('q%03d.json'%(i-1))) if i else {}
    ages={p:prior.get('ages',{}).get(p,0)+1 if prior.get('left',{}).get(p)==len(v) else 0 for p,v in below.items() if v}
    import memo74
    with local70() as u:
        openplus74.extend(f,alt,u)
        transfer_more.transfer(f,u,book)
        harvestplus74.patch(f,u,book)
        longfeed74.absorb(f,book,u,i)
        f.trees.update(u.memo)
        pins=u.pins
    branch74.better=spine74.prefer
    upstream,lookback=branch74.upstream(f,book,below,ages,pins,i)
    def expansion():
        done=set(signed_keys);redirected=set();closed=[];needs=[];plans={}
        below,above=coverage(f,qs,done)
        with local70() as u:
            s=Explorer(f,u,book);s.visits.update(counter)
            if not hasattr(tactic, 'old74'):tactic.old74=tactic.exclude
            def unsound_or_cooling(q):
                if tactic.old74(q) or (len(q)==32 and s.bound.dead(q)):return True
                k=rt(q)
                if k not in f.trees and (k in paused or (k in s.stuck and tactic.block(q) is not None) or
                        (len(q)>=30 and failures74.losing[k] and i-failures74.last.get(k,-10)<=8)):
                    redirected.add(k);return True
                return False
            tactic.exclude=unsound_or_cooling
            for k,p in todo.items():
                if k in done or not above[k]:continue
                left=s.expand(p)
                if not left:closed.append((p,u.lookup(p)))
                else:plans[k]=(p,left)
            for p,t in closed:done.add(rt(p))
            below,above=coverage(f,qs,done)
            for k,(p,left) in plans.items():
                if above[k]:needs.append((p,left,0))
            for p,rows in list(alt.items())+list(upstream.items()):
                if not below.get(p.hex()) or rt(p) in done or any(q.startswith(p) or p.startswith(q) for q,_ in closed):continue
                for b,ws,v in rows:
                    a=p+bytes([b]);left={}
                    for w in ws:left.update(s.expand(a+bytes([w])))
                    if not left:
                        t=graft(u,p,b,ws)
                        if t:closed.append((p,t));done.add(rt(p));break
                    else:needs.append((a,left,v))
            s.watch=spine74.guide(f,s,book,plans,above,done,closed,needs,qs,coverage,i)
            f.trees.update(u.memo)
            tactic.exclude=tactic.old74
        return closed,needs,plans,s,redirected
    signed_keys=done.copy()
    closed,needs,plans,s,redirected=memo74.evaluate(expansion,i)
    done.update(rt(p) for p,t in closed)
    fan=Counter()
    print("BACKTRACK",len(paused),len(redirected),len(s.stuck),flush=True)
    below,above=coverage(f,qs,done)
    for p,v in below.items():
        if len(v)!=prior.get('left',{}).get(p):ages[p]=0
    for p,left,_ in needs:
        fan.update(k for k in left if k not in f.trees)
    probes={k:q for p,left,v in needs for k,q in left.items() if k not in f.trees and len(q)<=32}
    tactics=gpurank74.rank(list(probes.values()))
    def cost(q):
        k=rt(q);t=counter[k];n=len(q)
        top=tactics.get(k)
        discount=(.28 if top[0][1]>=4 else .68 if top[0][1]==3 and top[0][2]<2 else 1.) if top else 1.
        if k in paused:discount*=3.
        return discount*(1+2.2*t*t)*(.58 if n>=14 else 1.)/max(fan[k],1)
    groups=[];history={};recheck=[];floors={};missing=0
    for p,left,v in needs:
        k=rt(p);is_alt=len(p)%2;a=(p[:-1] if is_alt else p[:4]).hex()
        if is_alt and not below.get(a) or not is_alt and not above[k]:continue
        ts=[q for j,q in left.items() if j not in f.trees and len(q)<=32 and not tactic.exclude(q)]
        if not ts:missing+=1;continue
        history[p.hex()]=[q.hex() for q in ts]
        gain=(len(below[a]) if is_alt else 1)
        nclose=(1 if is_alt else sum(len(below[par])==1 for par in above[k]))
        age=ages.get(a,0)
        score=(sum(cost(q) for q in ts)+0.035*min(50,v))/(gain*(1+3*nclose))
        if is_alt and age<2:score*=1.8
        groups.append((score,p,ts,nclose,age))
    preferred=floorplus74.choose(f,below,plans,groups,cost,i)
    weighted=[]
    for v,p,ts,n,age in groups:
        picked=preferred.get(p[:4].hex(),p[4])
        if picked!=p[4]:v*=2.65 if age>=2 else 1.5
        # At equal floor prefer the least expensive current graph. Still allow
        # work on a cheaper partial branch of an older supported route.
        weighted.append((v,p,ts,n,age))
    groups=weighted
    # If a branch didn't reduce its upper frontier for two rounds, compare earlier moves again.
    for score,p,ts,nclose,age in sorted(groups):
        if len(p)%2 or age<2 or age%2 or len(ts)<2:continue
        for q in sorted(ts,key=lambda q:-counter[rt(q)])[:3]:
            for n in range(max(len(p),len(q)-2),max(4,len(p)-2,len(q)-10),-2):
                y=q[:n];k=rt(y)
                if k in f.trees or not book.get(k) or tactic.block(y) is not None:continue
                if len(book[k])>=6 or board(y) in pins:continue
                recheck.append(y);break
    ordered=sorted(groups,key=lambda g:(g[0],-g[3],g[1]))
    print('PLAN',i,'ready',len(closed),'remaining',len(plans),'leaves',len(fan),'unassigned',missing,'one_parent',sum(len(v)==1 for v in below.values()),'pivots',len(recheck),flush=True)
    commit74.dispatch(f,closed)
    jobs={};chosen=[];limit=216;pivots=set()
    # Give the closest still-open White 2 a separate, bounded part of each wave.
    roots=sorted((len(v),p) for p,v in below.items() if len(p)==4 and v)
    focus=roots[0][1] if roots else ''
    comparisons=pressure74.groups(ordered,f,book,focus,ages,pins,i)
    print('COMPARE',len(comparisons),flush=True)
    for h,meta in lookback.items():
        if below.get(h):comparisons[h]=meta
    print('PIVOT',len(upstream),len(lookback),'minima',len(s.decisions),flush=True)
    for h in comparisons:
        y=bytes.fromhex(h);pivots.add(y);jobs[rt(y)]=(y,13)
    extras=longfeed74.targets(f,below,i,jobs)
    jobs.update(extras)
    extra2,lines=spine74.reserve(s.watch,f,counter,above,jobs,paused,i)
    jobs.update(extra2)
    top_by_path={}
    for score,p,ts,nclose,age in ordered:
        h=p[:4].hex()
        if not focus or not h.startswith(focus) or preferred.get(h,p[4])!=p[4]:continue
        top_by_path.setdefault(h,(score,p,ts,nclose,age))
    cap=64//max(1,len(top_by_path))
    for h,(score,p,ts,nclose,age) in top_by_path.items():
        emitted=0
        for q in sorted(ts,key=cost):
            k=rt(q)
            if k in jobs:continue
            jobs[k]=(q,10 if counter[k]==0 else 14);emitted+=1
            if emitted>=cap:break
        if emitted:chosen.append([p.hex(),len(ts),nclose,round(score,3),age,emitted])
    focus_picks=len(jobs)-len(comparisons)-len(extras)-len(extra2)
    print('FOCUS',focus,focus_picks,'of',len(top_by_path),'routes',flush=True)
    import tips74
    reported=tips74.proposals(f,book,ordered,pins,i)
    for k,(p,b,d) in list(reported.items()):
        if p in pivots or k in longfeed74.hints:
            del reported[k];continue
        jobs.setdefault(k,(p,14))
    for q in recheck:
        if rt(q) in paused:continue
        if len(pivots)>=23+len(comparisons):break
        if rt(q) in jobs:continue
        pivots.add(q);jobs[rt(q)]=(q,10)
    aged=fair74.aged(ordered,i)
    oldslots=0
    for p,ts,nclose,score,age in aged:
        if oldslots>=52:break
        emitted=0
        for q in sorted(ts,key=cost):
            k=rt(q)
            if k in jobs or k in paused:continue
            jobs[k]=(q,9 if counter[k]==0 else 14);emitted+=1;oldslots+=1
            if oldslots>=52 or emitted>=12:break
        if emitted:chosen.append([p.hex(),len(ts),nclose,round(score,3),age,emitted])
    print('AGED',len(aged),oldslots,flush=True)
    for score,p,ts,nclose,age in ordered:
        emitted=0
        for q in sorted(ts,key=cost):
            k=rt(q)
            if len(jobs)>=limit:break
            if k in jobs:continue
            jobs[k]=(q,9 if counter[k]==0 else 13);emitted+=1
            if emitted>=32:break
        if emitted:chosen.append([p.hex(),len(ts),nclose,round(score,3),age,emitted])
        if len(jobs)>=limit:break
    for k,(q,sec) in jobs.items():
        if k in s.stuck and book.get(k) and tactic.block(q) is None and not board(q) in pins:
            pivots.add(q)
    survey=sweep74.proposals(ordered,jobs,f,book,pins,i)
    attacks=gpurank74.rank(survey)
    import replyscan74
    scan=replyscan74.candidates(survey,[set(book.get(rt(q),{})) for q in survey],i)
    for q in survey:
        k=rt(q)
        if k in jobs or k not in attacks:continue
        jobs[k]=(q,3.2);pivots.add(q)
    print('SURVEY',len(survey),flush=True)
    atomic(D74/('q%03d.json'%i),dict(i=i,reported={p.hex():[b,d] for k,(p,b,d) in reported.items()},strong_lines=lines,deep=[p.hex() for p,s in extras.values()],mid_choices=s.decisions,upstream={p.hex():[r[0] for r in v] for p,v in upstream.items()},setup_scan={q.hex():row for q,row in scan.items()},survey=[p.hex() for p in survey],comparisons=comparisons,paused=len(paused),redirected=len(redirected),frontier=history,chosen=chosen,ages=ages,focus=focus,focus_jobs=focus_picks,aged=oldslots,
        left={p:len(v) for p,v in below.items()},pivots=[q.hex() for q in sorted(pivots)],unassigned=missing))
    hunt74.init(f,book,counter,jobs,pivots)
    for h,meta in comparisons.items():
        if meta.get('upstream'):hunt74.avoid[rt(bytes.fromhex(h))]=set(meta['prev'])
    hunt74.hints={k:[b for b,t,c,m in tactics.get(k,()) if t>=3 and c<2] for k in jobs}
    print('TACTICAL',sum(bool(x) for x in hunt74.hints.values()),flush=True)
    references=share74.advise(f,[p for p,_ in jobs.values()],i)
    import shareplus74
    references,ref_groups=shareplus74.details(references,i)
    for k,hints in references.items():
        tactical=hunt74.hints[k]
        if (D74/'use_reference').exists():
            hunt74.hints[k]=dict(short=list(dict.fromkeys(tactical[:1]+hints+tactical[1:])),refs=ref_groups.get(k,[]))
        else:hunt74.hints[k]=list(dict.fromkeys(tactical[:1]+hints+tactical[1:]))
    for h in comparisons:
        k=rt(bytes.fromhex(h))
        v=hunt74.hints.get(k,[])
        if isinstance(v,list):v=dict(short=v,refs=[])
        v['compare']=True;hunt74.hints[k]=v
    for p in survey:
        k=rt(p)
        if k not in attacks:continue
        v=hunt74.hints.get(k,[])
        if isinstance(v,list):v=dict(short=v,refs=[])
        v['sweep']=list(dict.fromkeys(v['short'][:1]+scan.get(p,[])[:8]+v['short'][1:]+[b for b,t,c,m in attacks[k] if t>0]))
        hunt74.hints[k]=v
    for k,move in longfeed74.hints.items():
        if k not in jobs or move in hunt74.avoid.get(k,()):continue
        v=hunt74.hints.get(k,[])
        if isinstance(v,list):v=dict(short=v,refs=[])
        v['short']=[move]+v['short'];v['long_move']=move
        hunt74.hints[k]=v
    for k,(p,b,d) in reported.items():
        if b in hunt74.avoid.get(k,()):continue
        v=hunt74.hints.get(k,[])
        if isinstance(v,list):v=dict(short=v,refs=[])
        v['short']=[b]+v['short'];v['long_move']=b
        hunt74.hints[k]=v
    if not jobs:
        try:commit74.finish(f,qs)
        except commit74.Incomplete as exc:
            if not exc.paths:raise
            # No positive verdict is implied by a scheduler with no remaining jobs.
            for j in exc.paths:
                jobs[rt(j)]=(j,17)
            hunt74.init(f,book,counter,jobs,set(exc.paths))
    return elastic74.prepare(f,book,i,groups,pins,jobs,cost,paused)
class Explorer(branch74.Select,Reach):
    def __init__(self,*args):
        super().__init__(*args)
        self.decisions=[]
        self.bound=Bound(lambda a:self.f.rank.get(rt(a),[])[:8],c_foul(mate.lib),must_block=True)
    def expand(self,q):
        k=rt(q)
        if k in self.f.trees:return {}
        if k not in self.cache and len(q)==32:
            d=self.bound.last3(q)
            if d['state']=='candidate' and d.get('b') is not None:
                b=d['b'];a=q+bytes([b]);x=step(self.u,q,b)
                if x and x.get('ws') and not x['miss']:
                    tree=graft(self.u,q,b,x['ws'])
                    if tree:
                        self.f.trees[k]=tree;return {}
        return super().expand(q)
