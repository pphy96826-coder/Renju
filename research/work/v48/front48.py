"""Recompute the active AND front from committed witnesses. No unverified edge closes a node."""
from focus48 import *
from collections import defaultdict
active=('7060','7061')
base=['b','c','e','f','g']
def books(names):
    raw=extra(names)
    raw['H8 G9']=['G7'];raw['H8 H9']=['I9']
    seen=set();actions={p:bs[:] for p,bs in raw.items() if len(p.split())%2==0 and moves(p)[:2].hex() in active}
    tried=defaultdict(list)
    for name in ['first']+names:
        for f in sorted((J/name).glob('*.json')):
            r=read(f);q=r['q'];seen.add(q)
            if r['solved']:continue
            for row in r['left']:
                a,b=row['after'].rsplit(' ',1)
                if a==q:tried[a].append((len(row['missing']),b))
    return actions,seen,tried
def front(pair):
    names,h=pair;actions,seen,tried=books(names);vis=set();waiting=[];done={};pending={}
    with unit(bytes.fromhex(h),Forge) as u:
        def prove(p):
            s=seq(p);k=board(p)
            if k in vis:return done.get(k,False)
            vis.add(k)
            if u.already(p) or u.direct(p):
                done[k]=True
                return True
            if s not in actions:
                opts=[]
                for _,b in sorted(tried.get(s,[]),key=lambda i:i[0]):
                    if b not in opts:opts.append(b)
                waiting.append(dict(q=s,seen=s in seen,options=opts))
                return False
            rows=[]
            for b in actions[s]:
                m=moves(b)[0];order=u.expand(p,m)
                if not order:continue
                a=p+bytes([m]);missing=[]
                for w in order:
                    q=a+bytes([w])
                    if not prove(q):missing.append(co(w))
                rows.append(dict(b=b,order=list(map(co,order)),missing=missing))
                if not missing:
                    x=join(u,s,[b]);require(x[0].get('proof'),'merge')
                    done[k]=True
                    return True
            pending[s]=rows
            if not rows:waiting.append(dict(q=s,seen=s in seen,options=[]))
            return False
        root=prove(bytes.fromhex(h))
        # Discard siblings of a successful OR alternative, including their unresolved descendants.
        priority={};current={}
        def follow(s,weight):
            if board(moves(s)) in done:return
            if s not in pending or not pending[s]:
                priority[s]=max(priority.get(s,0),weight)
                return
            current[s]=pending[s]
            for i,t in enumerate(sorted(pending[s],key=lambda x:len(x['missing']))):
                for w in t['missing']:
                    follow(s+' '+t['b']+' '+w,weight/max(1,len(t['missing']))/(i+1)**2)
        follow(seq(bytes.fromhex(h)),1.)
        openq=sorted([dict(x,weight=priority[x['q']]) for x in waiting if x['q'] in priority],key=lambda x:-x['weight'])
        print('FRONT',h,root,len(openq),[(x['q'],x['options'][:1]) for x in openq[:6]],flush=True)
        return h,dict(root=root,n=len(vis),paths=openq,levels=current)
def project(names,key):
    rules()
    with mp.get_context('fork').Pool(2,maxtasksperchild=1) as pool:z=dict(pool.map(front,[(names,h) for h in active]))
    atomic(J/('front-'+key+'.json'),z)
    return z
def advance(names,key,workers,seconds):
    z=project(names,key+'-in')
    actions={};ps=[]
    for h,quota in zip(active,[workers+5,workers-5]):
        todo=0
        for x in z[h]['paths']:
            if todo>=quota:break
            if x['seen']:
                prefer={R6+' I8 J8 K7':'H7',X1+' H5 G5':'G4',X1+' H5 I10':'I7',G+' F9 F8':'E7',G+' F9 I7':'I10'}
                ops=[prefer[x['q']]] if x['q'] in prefer else x['options'][:1];actions[x['q']]=ops;todo+=3
            else:ps.append(moves(x['q']));todo+=1
    book={}
    if actions:
        with mp.get_context('fork').Pool(min(7,len(actions)),maxtasksperchild=3) as pool:
            for x,(opts,keys) in zip(actions,pool.map(prepare,actions.items(),chunksize=1),strict=True):
                if opts:book[x]=opts
                ps.extend(keys)
    atomic(J/('actions-'+key+'.json'),book)
    jobs=list(dict.fromkeys(ps));atomic(J/('jobs-'+key+'.json'),[seq(q) for q in jobs])
    print('BATCH',key,len(jobs),flush=True)
    if jobs:batch(key,jobs,min(len(jobs),workers),seconds,1.45)
    project(names+[key],key)
if __name__=='__main__':
    if len(sys.argv)==2:project(base,sys.argv[1])
    else:advance(base+sys.argv[4:],sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))


