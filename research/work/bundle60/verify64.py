"""Replay one ranked release. The caller authenticates its predecessor and carries receipts forward."""
import gzip
import hashlib
import json
from release50 import D, key, digest, demand, group, ranks, validate8


def key51(h):
    return key(bytes.fromhex(h))


def expect_paths(profile,scope,parents,prev,r8,certified,active,by_digest,V,ref,pins,
                 version,snapshot,previous_sha,previous_frontier):
    demand(version>=61 and snapshot in ('current.json','sealed-result.json'),'unexpected snapshot')
    root=D/f'v{version}'/'result'
    previous=D/f'v{version-1}'/'result'
    def load(file):return json.loads((root/file).read_bytes())
    meta=load('delta.json');index=load('index.json');report=load('pressure.json');edge=load('edges.json')
    demand(all(x['profile']==profile.hex() for x in [meta,index,report,edge]),'wrong profile')
    base=json.loads((previous.parent/'current.json').read_bytes())
    snap=json.loads((root.parent/snapshot).read_bytes())
    sealed=json.loads((root.parent/'sealed-result.json').read_bytes())
    demand(sealed==snap and base==json.loads((previous.parent/'sealed-result.json').read_bytes()),
           f'v{version} activated and sealed releases disagree')
    demand(base['release']==snap['release']=='result' and
           digest(previous/'delta.json')==base['sha256']==snap['base']==meta['previous']==previous_sha
           and digest(previous/'frontier.json')==previous_frontier
           and digest(root/'delta.json')==snap['sha256'],f'v{version} lineage')
    if version!=64:
        inherited=json.loads((D/'v64/result/delta.json').read_bytes())['discarded'] if version>64 else []
        carried=(meta['bypassed']==len(inherited) and
                 sorted(meta.get('discarded',inherited))==sorted(inherited))
        demand(all(not meta[k] for k in ('alternatives','offset','stage','switches','attached','replaced'))
               and (carried or (meta['bypassed']==0 and not meta.get('discarded'))),
               f'v{version} unexpected strategy change')
        demand(not set(map(key51,inherited))&parents,'retired parent reappeared')
    prior_open={key51(x['path']):x for x in json.loads((previous/'edges.json').read_bytes())['open']}
    demand(set(prior_open)==parents-certified,f'v{version-1} unresolved parents')
    # A complete White-2 root has no pending edges in the preceding snapshot.
    # Preserve its actual Black-3 choice and its frozen order across releases.
    prior_roots=dict(prior_open)
    coords={group([v]):v for v in range(225)}
    for row in json.loads((previous/'pressure.json').read_bytes())['rows']:
        if not row['verified']:continue
        q=bytes.fromhex(row['h']); k=key(q)
        b=coords[row['black']];ws=[coords[x['white']] for x in row['white4']]
        demand(k in certified and k not in prior_roots and r8[key(q+bytes([b]))]==ws,
               'prior opening proof missing')
        prior_roots[k]=dict(b=b,order=ws)
    discarded=set()
    if version==64:
        from bridge64 import prepare,evidence64
        state=prepare(root,meta,profile,prior_roots)
        discarded=set(map(key51,meta['discarded']))
        parents=parents-discarded
    rank_keys=set()
    prior_rank_keys=set(r8)
    extra=load('extra.json')
    demand(len(extra)==meta['extra'],'supplement size')
    for h,ws,_ in extra:
        a=bytes.fromhex(h);k=key(a);prior=prev.get(k,[])[:8]
        demand(a[0]==112 and a[1] in scope['order'] and len(a)%2 and len(set(a))==len(a) and max(a)<225,'rank prefix')
        demand(len(ws)==len(set(ws))==8 and all(type(w)==int and 0<=w<225 and w not in a for w in ws),'order bounds')
        demand(k not in rank_keys and len(a)<=33,'duplicate or long rank')
        rank_keys.add(k)
        demand(ws==r8.get(k,ws) and ws[:len(prior)]==prior,'rank drift');r8[k]=ws
    def prefix(p):
        demand(p[0]==112 and len(p)%2==0 and p[1] in scope['order'] and len(p)==len(set(p))<=34 and max(p)<225,'prefix shape')
        for i in range(2,len(p),2):
            demand(p[i+1] in r8[key(p[:i+1])],'prefix rank')
            if V:
                k=V.board(p[:i])
                demand((k not in pins or pins[k][0]==p[i]) and V.in_area(p[i],p[:i]) and V.in_area(p[i+1],p[:i+1]) and p[i+1] in (V.check_action(ref,p[:i],p[i]) or []),'illegal line')
    def proof(x):
        g=x['graph'];p=bytes(g['path']);prefix(p);r=ranks(g)
        demand(all(r8[(p[:2].hex(),k)]==ws for k,ws in r.items()),'unfrozen')
        demand(x['nodes']==len(g['nodes']) and validate8(g,r,profile,35).hex()==x['digest'],'changed proof')
        if V:demand(V.verify_phase(ref,g,p,8,r,pins,max_ply=35)==x['nodes'],'bad replay')
        return p
    def block(name):
        demand(len(name)==72 and name.endswith('.json.gz') and
               all(c in '0123456789abcdef' for c in name[:64]), 'incorrect receipt name')
        blob=(root/name).read_bytes()
        demand(hashlib.sha256(blob).hexdigest()+'.json.gz'==name,'receipt hash')
        return json.loads(gzip.decompress(blob))
    retained=set(meta['reused']);demand(len(retained)==len(meta['reused']) and retained<=active,'unknown receipt')
    registered=set().union(*(by_digest[h] for h in retained));added=set();nodes=0;rootproof={}
    for part in index['parts']:
        rows=block(part['file'])
        demand(len(rows)==part['proofs'] and sum(x['nodes'] for x in rows)==part['nodes'],'chunk size')
        for x in rows:
            p=proof(x);k=key(p);g=x['graph'];seen=set();inside=set()
            demand(k in parents and k not in added and x['digest'] not in retained,'duplicate or unexpected proof')
            added.add(k);nodes+=x['nodes'];rootproof[p.hex()]=x['digest']
            def visit(q,j):
                if j in seen:return
                seen.add(j);z=g['nodes'][j]
                if 'white' not in z:return
                if key(q) in prior_roots:
                    old=prior_roots[key(q)]
                    demand(z['black']==old['b'] and z['order']==old['order'],'switched parent')
                if key(q) in parents:registered.add(key(q));inside.add(key(q))
                for w,i in z['white'].items():visit(q+bytes([z['black'],int(w)]),i)
            visit(p,0);by_digest[x["digest"]]=inside
    demand(len(added)==index['roots']==meta['new'] and len(added)+len(retained)==meta['roots'] and nodes==index['nodes'],'proof counts')
    demand(certified<=registered and len(registered)==meta['parents']==index['expanded'] and registered==set(map(key51,load('parent-paths.json'))),'parent records')
    seal=edge['boundary'];rows=block(seal['file']);siblings=set()
    for x in rows:
        q=proof(x);k=key(q)
        demand(k not in parents and k not in siblings,'duplicate boundary witness');siblings.add(k)
    demand(len(rows)==seal['count'] and sum(x['nodes'] for x in rows)==seal['nodes'],'edge witnesses')
    gaps={key51(x['path']):x for x in edge['open']}
    demand(len(gaps)==len(edge['open'])==meta['open']==report['open']==index['pending'] and not gaps.keys()&registered,'duplicate parent')
    demand(set(gaps)|registered==parents,'unaccounted parents')
    used=set();below={};waiting=set()
    for k,x in gaps.items():
        p=bytes.fromhex(x['path']);prefix(p);b=x['b'];a=p+bytes([b])
        demand(b==prior_open[k]['b'] and x['order']==prior_open[k]['order'],'changed open strategy')
        demand(b not in p and b<225 and r8[key(a)]==x['order'],'unknown action')
        if V:
            pin=pins.get(V.board(p));rr=V.check_action(ref,p,b)
            demand((not pin or pin[0]==b) and V.in_area(b,p) and rr and all(w in rr and V.in_area(w,a) for w in x['order']),'invalid pending node')
        missing=[]
        for w in x['order']:
            child=key(a+bytes([w]))
            if child in siblings:used.add(child)
            elif child not in registered:
                missing.append(w)
                if child not in gaps:waiting.add(child)
        demand(missing and missing==x['need'],'incorrect pending edge')
        below[k]=[key(a+bytes([w])) for w in missing]
    demand(used==siblings,'unattached boundary witness')
    frontier=load('frontier.json')['paths']
    demand(waiting==set(map(key51,frontier)) and len(waiting)==len(frontier)==meta['missing']==report['pending']==index['frontier'],'frontier coverage')
    for h in frontier:prefix(bytes.fromhex(h))
    def trace(k):
        seen=set();todo=set();stack=[k]
        while stack:
            j=stack.pop()
            if j in registered or j in seen:continue
            if j in gaps:seen.add(j);stack.extend(below[j])
            else:todo.add(j)
        return seen,todo
    seen=set();solved=[];allwait=set()
    demand(len(report['rows'])==len(scope['order'])==8,'opening count')
    for w,r in zip(scope['order'],report['rows']):
        q=bytes([112,w]);k=key(q);h=q.hex()
        done=k in registered
        start=prior_roots[k] if done else gaps[k]
        a=q+bytes([start['b']])
        inside,todo=trace(k);seen.update(inside);allwait.update(todo)
        demand(h==r['h'] and group([w])==r['white'] and r['black']==group(a[-1:]) and r['missing']==group([] if done else start['need']),'opening moves')
        demand(len(inside)==r['blocked'] and len(todo)==r['pending'] and r['verified']==done and len(r['white4'])==8,'opening state')
        demand(sum(z[0]==h for z in registered)==r['closed'] and sum(z[0]==h and len(gaps[z]['need'])==1 for z in gaps)==r['one'],'parent counts')
        for v,x in zip(start['order'],r['white4']):
            p=a+bytes([v]);ck=key(p);sub,t=trace(ck)
            demand(x['white']==group([v]) and x['solved']==(ck in registered) and x['pending']==len(t) and x['blocked']==len(sub),'white four')
            demand(not done or ck in registered,'unproved White 4 under closed opening')
            if ck in registered:demand(not x['missing'],'missing replies on solved row')
            if ck in registered:solved.append(group(p))
            else:
                z=gaps[ck];demand(x['black']==group([z['b']]) and x['order']==group(z['order']) and x['missing']==group(z['need']),'white six')
    demand(seen==set(gaps) and allwait==waiting and sorted(solved)==meta['all4'] and report['verified']==sum(r['verified'] for r in report['rows']),'unreachable gap')

    prior_paths=json.loads((previous/'frontier.json').read_bytes())['paths']
    prevset=set(map(key51,prior_paths))
    closed=set(map(key51,meta['closed']))
    removed=set(map(key51,meta['replaced']))
    demand(len(prevset)==len(prior_paths) and len(closed)==len(meta['closed']) and
           len(removed)==len(meta['replaced']) and (closed or removed or meta['switches'])
           and not waiting&(closed|removed) and not removed&closed and prevset==waiting|closed|removed,
           'missing, extra or unchanged frontier')
    if version==64:
        from bridge63 import next_queue
        next_queue(root,profile,r8,scope['order'],gaps,frontier)
        evidence64(root,meta,profile,r8,proof,prefix,prior_rank_keys,extra,state,certified,registered,gaps)
    elif version==61:
        from bridge61 import evidence61, next61
        next61(root,profile,r8,scope['order'],gaps,frontier)
        evidence61(root,meta,profile,r8,proof,prefix,prior_rank_keys,extra)
    else:
        from bridge63 import evidence, next_queue
        next_queue(root,profile,r8,scope['order'],gaps,frontier)
        evidence(root,meta,profile,r8,proof,prefix,prior_rank_keys,extra,version)
    print(f'v{version} verified',len(registered),'parents',len(gaps),'open',len(siblings),
          'links',len(waiting),'pending',len(solved),'white4',flush=True)
    current=retained|set(rootproof.values())
    demand(len(current)==meta['roots'], 'duplicate receipt root')
    return registered,current,{k:by_digest[k] for k in current},snap['sha256'],digest(root/'frontier.json'),parents
