"""Offline v51–v62 verifier. Reconstruct the AND boundary from receipts and rewalk from all eight roots."""
from release50 import *
E=D/'v51'
LAST_VERSION=62
def read51(name):return json.loads((E/name).read_bytes())
def latest():return E/read51('current.json')['release']
def key51(h):return key(bytes.fromhex(h))
def expect_paths(profile,scope,parents,prev,r8,certified,active,by_digest,V,ref,pins,version=51,snapshot='current.json',until=LAST_VERSION,regression=False):
    demand(snapshot=='current.json' or (version in (58,59,60,61,62) and snapshot=='sealed-result.json'),'unexpected snapshot')
    root=latest() if version==51 else D/f'v{version}'/json.loads((D/f'v{version}'/snapshot).read_bytes())['release']
    if version>=57:demand(root==D/f'v{version}'/'result','unexpected release path')
    def load(file):return json.loads((root/file).read_bytes())
    meta=load('delta.json');index=load('index.json');report=load('pressure.json');edge=load('edges.json')
    demand(all(x['profile']==profile.hex() for x in [meta,index,report,edge]),'wrong profile')
    if version>=54:
        old_label='integrated' if version==55 else 'result'
        new_label='integrated' if version==54 else 'result'
        previous=D/f'v{version-1}'/old_label
        base=json.loads((previous.parent/'current.json').read_bytes())
        snap=json.loads((root.parent/snapshot).read_bytes())
        if version>=58:
            sealed=json.loads((root.parent/'sealed-result.json').read_bytes())
            demand(sealed==snap,f'v{version} current and sealed releases disagree')
        demand(base['release']==old_label and snap['release']==new_label and
               digest(previous/'delta.json')==base['sha256']==snap['base']==meta['previous']
               and digest(root/'delta.json')==snap['sha256'],f'v{version} lineage')
        demand(all(not meta[k] for k in ('alternatives','offset','stage','switches','attached','replaced','bypassed')),
               f'v{version} strategy change')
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
        rank_keys=set()
    elif version==53:
        from cases52 import current52
        snap=json.loads((D/'v53/current.json').read_bytes())
        demand(meta['previous']==digest(current52()/'delta.json')==snap['base'] and digest(root/'delta.json')==snap['sha256'],'v53 base')
        demand(not meta['alternatives'] and not meta['offset'],'unexpected overwrite')
    elif version==52:
        demand(meta['previous']==digest(latest()/'delta.json')==json.loads((D/'v52/current.json').read_bytes())['base'],'wrong base')
        demand(digest(root/'delta.json')==json.loads((D/'v52/current.json').read_bytes())['sha256'],'unsealed')
    else:demand(meta['previous']==digest(folder()/'delta.json')==read51('before.json')['base'],'previous release')
    prior_rank_keys=set(r8) if version>=61 or regression else None
    extra=load('extra.json')
    demand(len(extra)==meta['extra'],'supplement size')
    for h,ws,_ in extra:
        a=bytes.fromhex(h);k=key(a);prior=prev.get(k,[])[:8]
        demand(a[0]==112 and a[1] in scope['order'] and len(a)%2 and len(set(a))==len(a) and max(a)<225,'rank prefix')
        demand(len(ws)==len(set(ws))==8 and all(type(w)==int and 0<=w<225 and w not in a for w in ws),'order bounds')
        if version>=54:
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
                if version>=54 and key(q) in prior_roots:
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
        demand(k not in parents|siblings,'duplicate boundary witness');siblings.add(k)
    demand(len(rows)==seal['count'] and sum(x['nodes'] for x in rows)==seal['nodes'],'edge witnesses')
    gaps={key51(x['path']):x for x in edge['open']}
    demand(len(gaps)==len(edge['open'])==meta['open']==report['open']==index['pending'] and not gaps.keys()&registered,'duplicate parent')
    demand(set(gaps)|registered==parents and not meta['bypassed'],'unaccounted parents')
    used=set();below={};waiting=set()
    for k,x in gaps.items():
        p=bytes.fromhex(x['path']);prefix(p);b=x['b'];a=p+bytes([b])
        if version>=54:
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
        done=version>=54 and k in registered
        start=prior_roots[k] if done else gaps[k]
        a=q+bytes([start['b']])
        inside,todo=trace(k);seen.update(inside);allwait.update(todo)
        demand(h==r['h'] and group([w])==r['white'] and r['black']==group(a[-1:]) and r['missing']==group([] if done else start['need']),'opening moves')
        demand(len(inside)==r['blocked'] and len(todo)==r['pending'] and r['verified']==done and len(r['white4'])==8,'opening state')
        demand(sum(z[0]==h for z in registered)==r['closed'] and sum(z[0]==h and len(gaps[z]['need'])==1 for z in gaps)==r['one'],'parent counts')
        for v,x in zip(start['order'],r['white4']):
            p=a+bytes([v]);ck=key(p);sub,t=trace(ck)
            demand(x['white']==group([v]) and x['solved']==(ck in registered) and x['pending']==len(t) and x['blocked']==len(sub),'white four')
            if version>=54:
                demand(not done or ck in registered,'unproved White 4 under closed opening')
                if ck in registered:demand(not x['missing'],'missing replies on solved row')
            if ck in registered:solved.append(group(p))
            else:
                z=gaps[ck];demand(x['black']==group([z['b']]) and x['order']==group(z['order']) and x['missing']==group(z['need']),'white six')
    demand(seen==set(gaps) and allwait==waiting and sorted(solved)==meta['all4'] and report['verified']==sum(r['verified'] for r in report['rows']),'unreachable gap')
    prevset=set(map(key51,(read50('release3/frontier.json') if version==51 else read51('mapped/frontier.json') if version==52 else json.loads(((previous if version>=54 else current52())/'frontier.json').read_bytes()))['paths']))
    closed=set(map(key51,meta['closed']));changed=set(map(key51,meta['replaced']))
    demand(not waiting&closed and not changed&(waiting|closed) and prevset==waiting|closed|changed,'leaf accounting')
    shifted=set()
    for h,a in meta.get('alternatives',{}).items():
        q=bytes.fromhex(h);demand(key(q) in registered-certified,'switch not proved')
        old=next(x for x in read51('result/edges.json' if version==51 else 'mapped/edges.json')['open'] if key51(x['path'])==key(q))
        demand(a['was']==old['b'] and set(map(key51,a['removed']))=={key51(old['path']+bytes([old['b'],w]).hex()) for w in old['need']}-closed,'unjustified displacement')
        shifted.update(map(key51,a['removed']))
    demand(all(h[:8] in meta['attached'] or key51(h) in shifted for h in meta['replaced']),'unbacked change')
    demand(all(key51(h) in registered-certified for h in meta['attached']),'unbacked subtree')
    if version>=62:
        demand(version==62,'unregistered batch format')
        from bridge62 import evidence62, next62
        next62(root,profile,r8,scope['order'],gaps,frontier)
        evidence62(root,meta,profile,r8,proof,prefix,prior_rank_keys,extra)
    elif version==61:
        from bridge61 import evidence61, next61
        next61(root,profile,r8,scope['order'],gaps,frontier)
        evidence61(root,meta,profile,r8,proof,prefix,prior_rank_keys,extra)
    elif version==60:
        from batches60 import evidence60, next60
        next60(root,profile,r8,scope['order'],gaps,frontier)
        evidence60(root,meta,profile,r8,proof,prefix)
    elif version==59:
        from batches59 import evidence59, next59
        next59(root,profile,r8,scope['order'],gaps,frontier)
        evidence59(root,meta,profile,r8,proof,prefix)
    elif version==58:
        from batches58 import evidence58, next58
        next58(root,profile,r8,scope['order'],gaps,frontier)
        evidence58(root,meta,profile,r8,proof,prefix)
    elif version==57:
        # A new release must opt into its own source policy. Never silently
        # accept a new folder as evidence for an existing publication.
        from batches57 import evidence57, next57
        next57(root,profile,r8,scope['order'],gaps,frontier)
        evidence57(root,meta,profile,r8,proof,prefix)
    elif version==56:
        from batches56 import evidence56, next56
        next56(root,profile,r8,scope['order'],gaps,frontier)
        evidence56(root,meta,profile,r8,proof,prefix)
    elif version==55:
        from batches55 import evidence55, next55
        next55(root,profile,r8,scope['order'],gaps,frontier)
        evidence55(root,meta,profile,r8,proof,prefix)
    elif version==54:
        from batches54 import evidence54
        evidence54(root,meta,profile,r8,proof,prefix)
    elif version==53:
        from batches53 import evidence53
        evidence53(root,meta,profile,r8,rootproof,V,ref,pins)
    elif version==52:
        from batches52 import evidence52
        evidence52(root,meta,profile,r8,rootproof,V,ref,pins)
    elif meta.get('stage'):
        from batches51 import evidence51
        evidence51(meta,profile,r8,rootproof,V,ref,pins)
    if regression and version==until:
        demand(version in (60,61), 'unsupported test release')
        from bridge62 import evidence62
        evidence62(root,meta,profile,r8,proof,prefix,prior_rank_keys,extra,version)
    print('v%d verified'%version,len(registered),'parents',len(gaps),'open',len(siblings),'links',len(waiting),'pending',len(solved),'white4',flush=True)
    if version<until and (D/f'v{version+1}/current.json').exists():
        expect_paths(profile,scope,parents,prev,r8,registered,retained|set(rootproof.values()),by_digest,V,ref,pins,version+1,until=until,regression=regression)

