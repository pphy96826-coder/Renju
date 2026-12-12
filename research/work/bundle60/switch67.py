"""Recompute the single J7 switch over frozen v65 without writing either version.
--project only displays the projection. --chain also verifies the v60 to v65 release chain.
"""
import argparse
from collections import defaultdict
from copy import deepcopy
from check67 import ROOT,D,S,BASE,PROFILE,read,require,seq,point,j7,unpack,ranks,validate8
from release50 import digest,key
from actual import prior_ranks,prior_state
from bridge63 import next_queue
from bridge62 import _orders
from batches60 import _retained

OLD=ROOT/'v65/result'
PATCH=D/'patch'
H='70616281'
J=bytes.fromhex(H)
K=key(J)
PROFILE_BYTES=bytes.fromhex(PROFILE)
PINS={'frontier':'bc2ed47da7dcc95c8ea439881a3c83432cbb4fc9749f1209de5c0611417ff848',
      'parent-paths':'1f719237fbf71216d62be6ebc2f6cc56b308b2e83a2003e1d9a1b7eaf2e4cff5',
      'pressure':'d042e4f1bec84f3ac66847c8e7eab279797415e773d9df36d7c2e982d19dc52c',
      'edges':'2723a2dc2ea214b7d918e8f7babbdaaafed03ea270eaca4f7278a31305a81f40',
      'extra':'ff321b7edddc516238fae031a44dc382d2daafb461e54a450dafc3884665ee3d',
      'delta':BASE}

def pos(h):return key(bytes.fromhex(h))
def chunk(folder,name):
    require(len(name)==72 and name.endswith('.json.gz') and
            all(x in 'abcdef0123456789' for x in name[:-8]) and
            digest(folder/name)==name[:-8],'corrupt receipt file')
    return unpack(folder/name)

def boundary(folder):
    meta=read(folder/'edges.json')['boundary']
    nodes=chunk(folder,meta['file'])
    indexed={key(bytes(c['graph']['path'])):c for c in nodes}
    require(len(indexed)==len(nodes)==meta['count'] and sum(c['nodes'] for c in nodes)==meta['nodes'],
            'boundary census')
    return indexed

def derive(claim):
    oldstamp=read(OLD.parent/'current.json')
    require(oldstamp==read(OLD.parent/'sealed-result.json') and oldstamp['release']=='result' and
            oldstamp['sha256']==BASE and all(digest(OLD/(k+'.json'))==v for k,v in PINS.items()),
            'wrong v65 reference')
    g=claim['graph'];head=g['nodes'][0]
    require(bytes(g['path'])==J and head['black']==113 and claim['nodes']==len(g['nodes'])
            and validate8(g,ranks(g),PROFILE_BYTES,35).hex()==claim['digest'],'invalid J7 proof')
    old=read(OLD/'edges.json')['open']
    prior={pos(r['path']):r for r in old}
    require(prior[K]['b']==81 and prior[K]['path']==H,'unexpected previous Black 5')
    certified={pos(h) for h in read(OLD/'parent-paths.json')}
    require(not certified&set(prior),'open parent already signed')
    certified.add(K);evidence=boundary(OLD)
    needs={};used=set();queue=defaultdict(list);children={}
    # Test all eight children at every old AND node, including its formerly solved replies.
    for k,r in prior.items():
        if k==K:continue
        a=bytes.fromhex(r['path'])+bytes([r['b']]);left=[];children[k]={}
        for w in r['order']:
            q=a+bytes([w]);t=key(q)
            if t in certified:continue
            if t in evidence:used.add(t);continue
            left.append(w);children[k][w]=t
        require(left,'unexpected secondary closure')
        needs[k]=dict(r,need=left)
        for w,t in children[k].items():
            if t not in prior:queue[t].append((len(left),len(a),a+bytes([w])))
    frontier=[min(queue[t])[2].hex() for t in sorted(queue,key=lambda k:(
        min(x[0] for x in queue[k]),-len(queue[k]),min(x[1] for x in queue[k]),k))]
    oldfr=read(OLD/'frontier.json')
    retired=[h for h in oldfr['paths'] if pos(h) not in queue]
    require(set(map(pos,oldfr['paths']))==set(queue)|{pos(h) for h in retired}
            and all(h.startswith(H+'51') for h in retired),'changed unrelated obligations')
    def trace(p):
        stack=[p];expanded=set();waiting={}
        while stack:
            q=stack.pop();k=key(q)
            if k in certified or k in evidence:continue
            if k not in needs:waiting[k]=q;continue
            if k in expanded:continue
            expanded.add(k);r=needs[k]
            stack.extend(q+bytes([r['b'],w]) for w in r['need'])
        return expanded,waiting
    report=read(OLD/'pressure.json');rows=report['rows']
    top=read(ROOT/'width8/top.json')['roots'];reached=set();pending=set();solved=[]
    require(len(top)==len(rows)==8,'opening census')
    stats=deepcopy(oldfr['stats'])
    for start,row in zip(top,rows):
        h=start['p'];p=bytes.fromhex(h);a=p+bytes([start['b']]);k=key(p)
        require(row['h']==h and row['white']==point(p[1]) and row['black']==point(start['b'])
                and len(row['white4'])==8,'opening identity')
        seen,wait=trace(p);reached.update(seen);pending.update(wait)
        st=stats[h];st['closed']=sum(t[0]==h for t in certified)
        local=[r for t,r in needs.items() if t[0]==h]
        if local:
            st.update(open=len(local),holes=sum(len(r['need']) for r in local),
                      one=sum(len(r['need'])==1 for r in local))
        row.update(missing=seq(needs[k]['need']) if k in needs else '',blocked=len(seen),
                   pending=len(wait),closed=st['closed'],one=st.get('one',0),verified=k in certified)
        for w,t in zip(start['ord'],row['white4']):
            q=a+bytes([w]);ck=key(q);sub,due=trace(q)
            require(t['white']==point(w),'White 4 order')
            active=head if ck==K else needs.get(ck)
            if active:
                t.update(black=point(active['black'] if ck==K else active['b']),order=seq(active['order']))
            if ck in certified:solved.append(seq(q))
            t.update(missing=seq(needs[ck]['need']) if ck in needs else '',blocked=len(sub),
                     pending=len(due),sample=seq(min(due.values(),key=lambda v:(len(v),v))) if due else '',
                     solved=ck in certified)
    require(reached==set(needs) and pending==set(queue),'orphaned parent or frontier')
    report.update(open=len(needs),pending=len(queue),verified=sum(r['verified'] for r in rows))
    report.pop('utc')
    print('J7',seq(J),'G10 -> I8, switched proof',claim['nodes'],'nodes')
    print('retired gaps',list(map(lambda h:seq(bytes.fromhex(h)),retired)),'direct closures 0')
    print('frontier',len(frontier),'open parents',len(needs),'certified parents',len(certified),
          'boundary',len(used),'White 4 complete',len(solved),'White 2 complete',report['verified'])
    print('openings',[(r['white'],r['pending'],r['blocked']) for r in rows])
    return dict(frontier=frontier,retired=retired,gaps=needs,ready=certified,stats=stats,
                boundary={k:evidence[k] for k in used},pressure=report,all4=sorted(solved))

STAMP='62e8f5f948162e6dcddf09e7b17bf4885f730eefdff14507d6c63f036220622a'

def verify_ranks(folder,projection,claim,index):
    scope=read(ROOT/'width8/scope.json')
    require(scope['id']==PROFILE and scope['spec']['width']==8 and scope['spec']['cap']==35,'wrong profile')
    frozen,prior=prior_ranks(scope,OLD);before=set(frozen)
    extra=read(folder/'extra.json')
    for h,ws,_ in extra:
        a=bytes.fromhex(h);k=key(a)
        require(len(a)%2 and len(a)<=33 and len(set(a))==len(a) and max(a)<225 and
                a[0]==112 and a[1] in scope['order'] and len(ws)==len(set(ws))==8 and
                all(type(w) is int and 0<=w<225 and w not in a for w in ws),'illegal rank or reply')
        prefix=prior.get(k,[])[:8]
        require(frozen.setdefault(k,ws)==ws and ws[:len(prefix)]==prefix,'rank drift')
    need,added,count=_orders(OLD,before,extra,{H:claim},frozen,True)
    require(need==added==count==721 and index['ranked']==len(frozen.keys()|prior.keys()),'rank total')
    for k,r in projection['gaps'].items():
        p=bytes.fromhex(r['path']);a=p+bytes([r['b']])
        require(frozen[key(a)]==r['order'],'changed open node order')
        for i in range(3,len(p),2):require(p[i] in frozen[key(p[:i])],'invalid parent prefix')
    for c in projection['boundary'].values():
        g=c['graph'];q=bytes(g['path']);reg=ranks(g)
        require(c['nodes']==len(g['nodes']) and validate8(g,reg,PROFILE_BYTES,35).hex()==c['digest']
                and all(frozen[(q[:2].hex(),h)]==ws for h,ws in reg.items()),'boundary replay')
    next_queue(folder,PROFILE_BYTES,frozen,scope['order'],projection['gaps'],projection['frontier'])
    print('new frozen orders',added,'total ranked positions',index['ranked'])
    return len(extra)

def check(sealed=False,project=False,chain=False):
    if chain:
        from actual64 import check as historical
        require(historical(version=65,chain=True)[1]==BASE,'v65 chain mismatch')
    trial=read(D/'final-J7.json')
    if project and not trial.get('claim'):trial=read(D/'converted-J7.json')
    claim=trial['claim']
    require(claim and claim['digest']==STAMP and claim['nodes']==5736,'no complete J7 witness')
    projection=derive(claim)
    if project:return projection
    j7(trial,unpack(D/'support-J7.json.gz'))
    if (D/'ready.json').exists():
        checked=read(D/'ready.json')
        require(checked['parent']==STAMP and checked['base']==BASE and
                checked['verified']==digest(D/'verification.json'),'missing trial verification')
    sealed_doc=dict(release='patch',base=BASE,sha256=digest(PATCH/'delta.json'))
    require(read(D/'sealed-result.json')==sealed_doc and (sealed or read(D/'current.json')==sealed_doc),
            'wrong patch pointer or digest')
    delta=read(PATCH/'delta.json');old=read(OLD/'delta.json')
    require(read(PATCH/'support.json')==dict(profile=PROFILE,base=BASE,labels={},attached={H:STAMP}),
            'attachment mismatch')
    goals=projection['ready'];gaps=projection['gaps'];fr=projection['frontier']
    require(sorted(read(OLD/'parent-paths.json')+[H])==sorted(read(PATCH/'parent-paths.json')) and
            set(map(pos,read(PATCH/'parent-paths.json')))==goals,'incorrect parent registry')
    require(read(PATCH/'coverage.json')==read(OLD/'coverage.json'),'unexpected folding changes')
    front=read(PATCH/'frontier.json')
    require(front==dict(paths=fr,stats=projection['stats'],missing=len(fr)),'changed frontier or folded counts')
    pressure=read(PATCH/'pressure.json');pressure.pop('utc',None)
    require(pressure==projection['pressure'],'unrelated branch, wrong counts or wrong strategy')
    edge=read(PATCH/'edges.json')
    require(edge['profile']==PROFILE and edge['open']==sorted(gaps.values(),key=lambda r:r['path']),
            'changed unresolved edges')
    require(boundary(PATCH)==projection['boundary'],'unexpected boundary certificate')
    _retained(OLD,PATCH)
    index=read(PATCH/'index.json')
    require(index['stats']==front['stats'] and index['profile']==PROFILE and
            index['expanded']==len(goals) and index['pending']==len(gaps) and index['frontier']==len(fr) and
            index['roots']==len(index['parts'])==1 and index['nodes']==claim['nodes'],'index count mismatch')
    part,=index['parts']
    require(part['index']==0 and part['proofs']==1 and part['nodes']==claim['nodes'] and
            chunk(PATCH,part['file'])==[claim],'replacement differs from J7 trial')
    extra=verify_ranks(PATCH,projection,claim,index)
    require(not old['new'] and len(set(old['reused']))==len(old['reused'])==old['roots'] and
            sorted(delta['reused'])==sorted(old['reused']) and STAMP not in delta['reused'],'root retention')
    expected=dict(profile=PROFILE,previous=BASE,parents=len(goals),open=len(gaps),roots=old['roots']+1,
        missing=len(fr),bypassed=old['bypassed'],discarded=old['discarded'],labels=[],reused=delta['reused'],
        new=1,extra=extra,closed=[],replaced=sorted(projection['retired']),offset=None,
        alternatives={},stage=[],switches={H:113},attached=[H],all4=projection['all4'])
    require(delta==expected,'changed delta, bypass accounting or extraneous action')
    print('verified v65 -> v67/patch', 'sealed' if sealed else 'current',
          'retained roots',old['roots'],'new receipts 1, retained boundary',len(projection['boundary']),
          'nodes',sum(c['nodes'] for c in projection['boundary'].values()))
    return projection

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--chain',action='store_true')
    cli.add_argument('--project',action='store_true')
    cli.add_argument('--sealed',action='store_true')
    opts=cli.parse_args()
    check(opts.sealed,opts.project,opts.chain)
