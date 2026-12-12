"""Split stalled decisions by the first Black move. No worker can publish."""
from drive74 import *
import splitworker74,gpurank74,hunt74,longfeed74,branch74,traceback
from collections import Counter
LAST={};loaded=set();running=None
S=D74/'alternatives'
def collect(f,book):
    global running
    if running and not running.is_alive():
        running.join()
        if running.exitcode:print('SPLIT_INCOMPLETE',running.exitcode,flush=True)
        running=None
    if not S.is_dir():return
    for folder in sorted(S.glob('run[0-9]*'),key=lambda x:int(x.name[3:])):
        if folder in loaded or not (folder/'complete.json').is_file():continue
        m=read(folder/'complete.json');plan=read(folder/'plan.json')
        require(m['profile']==ident8() and len(m['entries'])==len(plan),'unfinished split')
        count=Counter();before=len(f.trees);wins=0
        for j,(h,b,digest) in enumerate(m['entries']):
            require(plan[j][:2]==[h,b],'subjob drift')
            group=folder/str(j)
            doc,=packrapid(group)
            require(doc['p']==h and doc['split_b']==b and splitworker74.fingerprint(doc)==digest,'changed split result')
            LAST[rt(bytes.fromhex(h)),b]=int(folder.name[3:])
            wins+=doc['closed']
        for j in range(len(plan)):
            absorb74(f,book,count,folder/str(j))
        loaded.add(folder)
        print('SPLIT_MERGED',folder.name,len(count),len(plan),'trees',len(f.trees)-before,'won',wins,flush=True)
def execute(folder,plan):
    start=time.monotonic();entries=[];n=min(16,len(plan))
    with mp.get_context('fork').Pool(n,initializer=splitworker74.init) as pool:
        tasks=pool.imap(splitworker74.run,plan,chunksize=1)
        for j,(h,b,budget,shallow) in enumerate(plan):
            d=tasks.next(timeout=60)
            require(d['p']==h and d['split_b']==b and live74(),'bad task')
            group=folder/str(j)
            group.mkdir(exist_ok=True)
            atomic(group/'jobs.json',[[h,budget]])
            (group/(h+'.gz')).write_bytes(gzip.compress(js(d).encode(),compresslevel=3,mtime=0))
            entries.append([h,b,splitworker74.fingerprint(d)])
    cost=round(time.monotonic()-start,3)
    atomic(folder/'complete.json',dict(profile=ident8(),workers=n,seconds=cost,entries=entries))
    print('SPLIT_FINISHED',folder.name,n,len(entries),cost,flush=True)
def propose(f,book,i,groups,pins,jobs):
    # Prefer a shared decision just behind a difficult leaf, avoid single legal replies.
    byroot={};positions={};seen=set()
    for price,p,ts,nclose,age in sorted(groups,key=lambda x:(-x[3],len(x[2]),x[0])):
        if len(p)%2 or not ts:continue
        hits=Counter()
        for q in ts:
            if not q.startswith(p):continue
            for l in range(len(p),min(26,len(q))+1,2):
                y=q[:l]
                if rt(y) in f.trees:continue
                hits[y]+=1
        if not hits:hits[p]=1
        def score(y):
            k=rt(y);tried=sum(i-LAST.get((k,b),-20)<6 for b in book.get(k,{}))
            return (-hits[y]/(1+tried),k in jobs,-len(y))
        paths=[]
        for y in sorted(hits,key=score):
            k=rt(y)
            if k in seen or k in f.trees or board(y) in pins or tactic.block(y) is not None:continue
            if len(y)<6 or len(y)>26:continue
            paths.append(y);positions[k]=y
            if len(paths)>=10:break
        if paths:byroot[p]=paths
    attack=gpurank74.rank(list(positions.values()))
    plan=[];who={}
    for p,paths in byroot.items():
        for y in paths:
            k=rt(y)
            if k in seen:continue
            info=hunt74.hints.get(k,{})
            known=book.get(k,{})
            paid=[]
            for b,d in known.items():
                a=y+bytes([b]);ws=f.rank.get(rt(a),[])[:8]
                if len(ws)!=8 or d.get('ws') and d['ws']!=ws:continue
                unresolved=[a+bytes([w]) for w in ws if rt(a+bytes([w])) not in f.trees]
                if not unresolved or len(unresolved)>4:continue
                floor=branch74.floors.get(k,{}).get(b,(None,))[0]
                if floor is not None and floor<.5:continue
                if all(rt(q) in jobs for q in unresolved):continue
                paid.append((-(floor or .5),len(unresolved),b))
            prefer=[b for _,__,b in sorted(paid)]
            suggested=([longfeed74.hints[k]] if k in longfeed74.hints else [])
            suggested+=(info.get('short',[]) if isinstance(info,dict) else info)
            suggested+=[b for b,t,c,m in attack.get(k,())]
            novel=[b for b in suggested if b not in known]
            moves=[]
            for b in dict.fromkeys(prefer[:1]+novel[:3]+prefer[1:]+novel[3:]):
                if i-LAST.get((k,b),-20)<7 or not (0<=b<225) or b in y or not V.in_area(b,y):continue
                moves.append(b)
                if len(moves)>=4:break
            if len(moves)<2:continue
            seen.add(k)
            who[p.hex()]=[y.hex(),moves]
            for b in moves:plan.append([y.hex(),b,5.0,False])
            break
        if len(plan)>=32:break
    return plan,who
def dispatch(f,book,i,groups,pins,jobs):
    global running
    if running is not None or (D74/'NO_SPLIT').exists() or not jobs:return
    folder=S/('run%03d'%i)
    if folder.exists():return
    plan,who=propose(f,book,i,groups,pins,jobs)
    if not plan:return
    require(len(plan)==len({(rt(bytes.fromhex(h)),b) for h,b,*_ in plan}),'duplicate split')
    folder.mkdir(parents=True)
    atomic(folder/'plan.json',plan);atomic(folder/'owners.json',who)
    running=mp.get_context('fork').Process(target=execute,args=(folder,plan))
    running.start()
    print('SPLIT_START',i,len(who),len(plan),running.pid,flush=True)
