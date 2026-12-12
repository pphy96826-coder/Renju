"""Create an immutable transfer file for each remaining branch.
All solved white children linked to an active parent are replayed by the consumer."""
from front48 import *
from seal48 import RAW,merge,C48,SEA,END12
DECK=J/'deck';R13=J/'r13'
def capture(task):
    key,h=task
    z=read(J/('front-'+key+'.json'))[h];live=read(MAIN/(h+'-progress.json'))['ranks']
    if h=='7060' and (J/'third.json').exists():
        root=read(J/'third.json');g=root['graph'];keys=required(V,g)
        require(root['ranks']==keys and root['profile']==corekey().hex() and root['digest']==validate(g,keys,corekey(),35).hex(),'bad third root')
        require(bytes(g['path'])==bytes.fromhex(h) and root['nodes']==len(g['nodes']),'third anchor')
        staged,added=merge(live,keys)
        root.pop('ranks')
        obj=dict(h=h,profile=corekey().hex(),key='third',plans=[root],rank=keys,added=len(added),parents=[],todo=[])
        atomic(DECK/(h+'.json'),obj)
        print('ROOT',h,root['nodes'],len(added),flush=True)
        return
    require(not z['root'],'already solved')
    rank={};plans=[];owned=set();parents=[]
    with unit(bytes.fromhex(h),Forge) as u:
        def extend(keys):
            for k,ws in keys.items():
                require(rank.get(k,ws)==ws,'duplicate order')
                rank[k]=ws
        for text,rows in z['levels'].items():
            p=moves(text)
            require(u.admissible(p),'parent reachability')
            for row in rows:
                b=moves(row['b'])[0];ws=u.expand(p,b);a=p+bytes([b])
                require(ws and list(map(co,ws))==row['order'],'child order')
                extend({board(a).hex():ws});parents.append(dict(after=seq(a),missing=row['missing']))
                for w in ws:
                    if co(w) in row['missing']:continue
                    q=a+bytes([w]);k=board(q)
                    if k in owned:continue
                    t=u.already(q) or u.direct(q)
                    require(t,'missing child '+seq(q))
                    g=V.plan_json(q,t);req=required(V,g)
                    if seq(q)=='H8 G9 G7 I9 F7 F9':
                        require(len(g['nodes'])==7490,'archive F9')
                        continue
                    extend(req);owned.add(k)
                    plans.append(dict(path=seq(q),nodes=len(g['nodes']),graph=g,digest=validate(g,req,u.g.id,35).hex()))
        merged,added=merge(live,rank)
        for row in z['paths']:
            q=moves(row['q'])
            require(all(q[i] in merged[board(q[:i]).hex()][:4] for i in range(3,len(q),2)),'unranked leaf')
        obj=dict(h=h,profile=u.g.id.hex(),key=key,plans=plans,rank=rank,added=len(added),parents=parents,todo=z['paths'])
        atomic(DECK/(h+'.json'),obj)
        print('TRANSFER',h,len(plans),sum(t['nodes'] for t in plans),len(rank),len(added),len(z['paths']),flush=True)
def ready():
    rules();m=read(MAIN/'manifest.json')
    require(next43.can_resume(read(C48.STATE),m,12) and m==read(SEA/'after.json') and C48.allowed(),'stage')
    require(read(SEA/'installed.json')['after']==read(C48.STATE) and C48.stats()['closed']==2,'counts')
    for h in active:require((MAIN/(h+'-progress.json')).read_bytes()==(RAW/(h+'-progress.json')).read_bytes(),'open branch changed')
if __name__=='__main__':
    ready();DECK.mkdir(exist_ok=True)
    with mp.get_context('fork').Pool(2) as pool:pool.map(capture,[(sys.argv[1],h) for h in active])


