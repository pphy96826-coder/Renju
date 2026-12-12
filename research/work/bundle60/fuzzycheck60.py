"""Audit the paired fuzzy-transfer trial against the independently verified v59 archive.

Run from work/ or beside sample.json. Optionally pass the baseline archive,
then the benchmark directory. No cross-arm ranking is inferred or committed.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from collections import Counter, defaultdict

HERE=Path(__file__).resolve().parent
DEFAULT_TRIAL=HERE if (HERE/'sample.json').exists() else HERE/'bench60'
ROOTS=[HERE,HERE/'bundle59',HERE.parent/'bundle59',HERE.parent/'Renju-v59']
DEFAULT_BASE=next((d for d in ROOTS if (d/'v59/result').is_dir()),HERE/'bundle59')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline',nargs='?',type=Path,default=DEFAULT_BASE)
    parser.add_argument('trial',nargs='?',type=Path,default=DEFAULT_TRIAL)
    args=parser.parse_args()
    B,T=args.baseline.resolve(),args.trial.resolve()
else:
    B,T=DEFAULT_BASE,DEFAULT_TRIAL
sys.path.insert(0,str(B))
from actual import prior_ranks
from verify51 import key, key51, group, digest, demand, ranks, validate8
from batches53 import _read, _blob, _grid, _in_area
from width49 import A

R=B/'v59/result'
BASE='d033ee45265882e4f39d218b2bbd3ebf66ada247708c546522378f5b6f1775db'
FRONT='500cf73c989dc4ba4e831719ddbb0434b8c6321b2fc4c6e4f1ef3338e60344d4'
SCOPE=_read(B/'width8/scope.json')
PROFILE=bytes.fromhex(SCOPE['id'])


def _validate(claim):
    g=claim['graph']
    reg=ranks(g)
    demand(len(g['nodes'])==claim['nodes'] and
           validate8(g,reg,PROFILE,35).hex()==claim['digest'],'changed proof or digest')
    return reg


def _action(z):
    return ('v',z['vcf'][0]) if 'vcf' in z else ('g' if 'white' in z else 't',z['black'])


def _blocks(root):
    idx=_read(root/'index.json')
    demand(idx['profile']==PROFILE.hex(),'baseline block profile')
    for part in idx['parts']:
        f=root/part['file']
        demand(digest(f)+'.json.gz'==part['file'],'baseline block hash')
        entries=_blob(f)
        demand(len(entries)==part['proofs'] and sum(x['nodes'] for x in entries)==part['nodes'],
               'baseline block size')
        yield from entries


def _donors(main, boundary, edges, frozen):
    """Find a validated witness at the exact colored position, including promoted subtrees."""
    pool=defaultdict(dict)
    def inspect(claim,wanted,origin):
        g=claim['graph']
        stack=[(bytes(g['path']),0)]
        used=set()
        matches=[]
        while stack:
            q,j=stack.pop()
            if j in used:
                continue
            used.add(j)
            z=g['nodes'][j]
            if origin=='boundary' or len(q) in lengths:
                k=key(q)
                if k in wanted and (origin!='boundary' or j==0):
                    matches.append((k,j,_action(z)))
            if origin=='main' and 'white' in z and len(q)<maximum:
                stack.extend((q+bytes([z['black'],int(w)]),child) for w,child in z['white'].items())
        if not matches:
            return
        reg=_validate(claim)
        opening=bytes(g['path'][:2]).hex()
        demand(all(frozen[opening,k]==ws for k,ws in reg.items()),'unbound donor order')
        for k,j,action in matches:
            pool[k].setdefault(action,(g['nodes'],j,origin,claim['digest']))

    lengths={len(bytes.fromhex(k[1]))-1 for k in main}
    maximum=max(lengths,default=0)
    edgefile=R/edges['boundary']['file']
    demand(digest(edgefile)+'.json.gz'==edgefile.name,'boundary hash')
    for claim in _blob(edgefile):
        if key(bytes(claim['graph']['path'])) in boundary:
            inspect(claim,boundary,'boundary')
    previous=_read(R/'delta.json')
    active=set(previous['reused'])
    scanned=set()
    roots=[R]
    for i in range(58,49,-1):
        d=B/f'v{i}'
        roots.append(d/_read(d/'current.json')['release'])
    roots.extend(B/'width8'/label for label in ('fold4','fold3','fold2','fold1','base'))
    for root in roots:
        for claim in _blocks(root):
            stamp=claim['digest']
            if root==R:
                demand(stamp not in active,'duplicate v59 receipt')
                active.add(stamp)
            if stamp in active and stamp not in scanned:
                scanned.add(stamp)
                inspect(claim,main,'main')
        if scanned==active:
            break
    demand(len(active)==previous['roots'] and scanned==active and
           set(pool)==main|boundary,'missing certified first-four source')
    return pool


def _runtime(donors,frozen):
    """Bind the exported search-time graphs to the same exact archived positions and actions."""
    recorded=_blob(T/'donors.json.gz')
    demand(set(recorded)==set(donors),'missing runtime source group')
    unique=set()
    equivalent=0
    for h,rows in recorded.items():
        demand(len(rows)==len(donors[h]),'runtime source count')
        for ix,entry in enumerate(rows):
            q,nodes,index,rank=donors[h][ix]
            g=entry['graph']
            demand(entry['rank']==rank and g['path']==list(q) and
                   _action(nodes[index])==_action(g['nodes'][0]),'wrong donor position or Black move')
            reg=_validate(dict(entry,nodes=len(g['nodes'])))
            demand(all(frozen[q[:2].hex(),k]==ws for k,ws in reg.items()),'unbound runtime donor')
            unique.add(entry['digest'])
            seen=set()
            def equal(i,j):
                if (i,j) in seen:
                    return True
                seen.add((i,j))
                a,b=nodes[i],g['nodes'][j]
                if 'white' not in a or 'white' not in b:
                    return a==b
                return a['black']==b['black'] and a['order']==b['order'] and all(
                    equal(child,b['white'][w]) for w,child in a['white'].items())
            equivalent+=int(equal(index,0))
            donors[h][ix]=(q,g['nodes'],0,rank)
    demand(equivalent==sum(map(len,recorded.values())),'different runtime and archived descendants')
    return dict(verified=sum(map(len,recorded.values())),distinct_digests=len(unique),
                identical_descendant_strategies=equivalent)


def cohort():
    sample=_read(T/'sample.json')
    demand(sample['base']==digest(R/'delta.json')==BASE==_read(R.parent/'current.json')['sha256']
           and digest(R/'frontier.json')==FRONT and sample['profile']==PROFILE.hex(),
           'wrong benchmark lineage')
    frozen,_=prior_ranks(SCOPE,R)
    edges=_read(R/'edges.json')
    gaps={key51(row['path']):row for row in edges['open']}
    certified=set(map(key51,_read(R/'parent-paths.json')))
    front=set(_read(R/'frontier.json')['paths'])
    schedule={h:i for row in _read(R/'next.json')['groups']
              for h,i in zip(row['paths'],row['indices'])}
    demand(front==set(schedule),'wrong v59 queue')
    weak={h:i for h,i in schedule.items() if i>=4}
    order=sorted(weak,key=lambda h:hashlib.sha256(b'borrow-60'+bytes.fromhex(h)).digest())
    demand(len(weak)==len(set(map(key51,weak)))==80 and len(sample['parts'])==2 and
           [[z['p'] for z in half] for half in sample['parts']]==[order[::2],order[1::2]],
           'wrong sample size, order or pairing')
    main,boundary=set(),set()
    candidates={}
    for row in sum(sample['parts'],[]):
        h=row['p']
        p=bytes.fromhex(h)
        parent=gaps[key(p[:-2])]
        a=p[:-1]
        ws=frozen[key(a)]
        demand(parent['b']==p[-2] and parent['order']==ws and p[-1] in parent['need']
               and ws.index(p[-1])==weak[h]==row['rank']-1,'wrong parent or destination')
        expected=[(i+1,w) for i,w in enumerate(ws[:4]) if w not in parent['need']]
        demand([(z['rank'],z['white']) for z in row['sources']]==expected,
               'source is unproved, omitted, or not a first-four sibling')
        candidates[h]=row
        for i,w in expected:
            k=key(a+bytes([w]))
            (main if k in certified else boundary).add(k)
    witnesses=_donors(main,boundary,edges,frozen)
    donors={}
    origins=Counter()
    for h,row in candidates.items():
        p=bytes.fromhex(h)
        donors[h]=[]
        for z in row['sources']:
            q=p[:-1]+bytes([z['white']])
            src=witnesses[key(q)]
            action=(z['kind'],z['black'])
            demand(action in src,'first-four Black move disagrees with actual certificate '+h)
            nodes,j,origin,stamp=src[action]
            donors[h].append((q,nodes,j,z['rank']))
            origins[origin]+=1
    return sample,frozen,donors,dict(targets=len(donors),sources=sum(origins.values()),
        by_origin=dict(origins),distinct_main=len(main),distinct_boundary=len(boundary),
        targets_by_source_count=dict(Counter(len(x) for x in donors.values())))


def _raw_tree(tree,q,merge):
    nodes=[]
    seen={}
    def go(t,p):
        k=key(p)
        if merge and k in seen:
            return seen[k]
        i=len(nodes)
        nodes.append(None)
        seen[k]=i
        if t[0]=='g':
            _,b,order,children=t
            demand(set(children)==set(map(str,order)),'raw donor children')
            z=dict(black=b,order=order,white={str(w):go(children[str(w)],p+bytes([b,w])) for w in order})
        elif t[0]=='v':
            z=dict(vcf=t[1])
        else:
            demand(t[0]=='t','unknown raw donor leaf')
            z=dict(black=t[1],terminal='B five')
        nodes[i]=z
        return i
    go(tree,q)
    return dict(path=list(q),nodes=nodes)



def _preserve_transpositions(donors,frozen):
    # Position deduplication preserves a winning witness but may discard a
    # second Black action reached by another path. The in-memory source carries
    # both. Rebuild both forms and check the archived graph before use.
    h='7061627e546f535142718152'
    raw=_blob(T/'raw-one.json.gz')
    demand(set(raw)=={str(row[3]) for row in donors[h]},'missing raw search tree')
    for ix,(q,nodes,j,rank) in enumerate(donors[h]):
        merged=_raw_tree(raw[str(rank)],q,True)
        demand(j==0 and merged['nodes']==nodes,'changed runtime graph after transposition merge')
        original=_raw_tree(raw[str(rank)],q,False)
        reg=ranks(original)
        demand(all(frozen[q[:2].hex(),k]==ws for k,ws in reg.items()),'wrong pre-merge reply order')
        validate8(original,reg,PROFILE,35)
        donors[h][ix]=(q,original['nodes'],0,rank)


def _transfer_checker(p,pool):
    """Recover possible donors along each recorded Black attack, after at most two White edits."""
    cache={p:pool}
    def proposals(a):
        x,b=a[:-1],a[-1]
        origins=children(x)
        demand(any(_action(ns[j])[1]==b for q,ns,j,i in origins),
               'attack not proposed by a reachable donor '+a.hex())
        return [(q,ns,j,i) for q,ns,j,i in origins if _action(ns[j])[1]==b]
    def children(x):
        if x in cache:
            return cache[x]
        b,w=x[-2:]
        rows=[]
        for q,ns,j,i in proposals(x[:-1]):
            z=ns[j]
            for pos,v in enumerate(z.get('order',())):
                origin=q+bytes([b,v])
                demand(set(origin[::2])==set(x[::2]),'different Black board')
                diff=len(set(x[1::2])-set(origin[1::2]))
                if diff<=2:
                    d=max(abs(w%15-v%15),abs(w//15-v//15))
                    rows.append(((diff,v!=w,d,pos,i),(origin,ns,z['white'][str(v)],i)))
        rows.sort(key=lambda v:v[0])
        cache[x]=[v for _,v in rows[:10]]
        return cache[x]
    return proposals


def _depth(g):
    """Number of regular AND levels, excluding the forced winning sequence at each leaf."""
    levels={}
    def walk(j):
        if j not in levels:
            ws=g['nodes'][j].get('white',{})
            levels[j]=1+max(map(walk,ws.values())) if ws else 0
        return levels[j]
    return walk(0)


def _task(h,x,donors,borrow,frozen,extension):
    p=bytes.fromhex(h)
    demand(x['path']==h==p.hex() and x['profile']==PROFILE.hex() and type(x['closed']) is bool
           and math.isfinite(x['seconds']) and x['seconds']>=0,'task identity or timing')
    c=x['counts']
    demand(all(type(n) is int and n>=0 for n in c.values()),'bad counters')
    route=_transfer_checker(p,donors)
    if borrow:
        demand(c.get('available',0)==len(donors) and
               c.get('root_attempt',0)+c.get('continued',0)<=48 and
               c.get('root_attempt',0)<=len({ _action(ns[j])[1] for _,ns,j,_ in donors }),
               'invalid fuzzy attempt count')
    def bind(k,ws):
        demand(extension.get(k,frozen.get(k))==ws,'rank changed within a trial')
    root={}
    gap_depth=0
    gaps={}
    for z in x['gaps']:
        a=bytes.fromhex(z['a'])
        ws=z['ws']
        demand(a.startswith(p) and len(a)%2==1 and len(a)<=33 and a not in gaps and _grid(a)
               and _in_area(a[-1],a[:-1]) and len(ws)==8 and _grid(ws) and not set(a)&set(ws)
               and all(_in_area(w,a) for w in ws) and z['miss']==[w for w in ws if w in z['miss']],
               'malformed White residual list')
        gaps[a]=z
        bind(key(a),ws)
        gap_depth=max(gap_depth,(len(a)-len(p)-1)//2)
        if borrow:
            demand(gap_depth<=11,'fuzzy continuation depth')
            route(a)
        if a[:-1]==p:
            root[a[-1]]=(tuple(ws),frozenset(z['miss']))
    if x['closed']:
        demand(len(x['proofs'])==1 and x['proofs'][0]['graph']['path']==list(p)
               and not x['gaps'],'invalid full proof')
    ids={}
    levels=Counter()
    subtree_levels=Counter()
    nodes=0
    for claim in x['proofs']:
        g=claim['graph']
        q=bytes(g['path'])
        demand(q.startswith(p) and (x['closed'] or len(q)>len(p)) and key(q) not in ids,
               'duplicate or unrelated proof')
        reg=_validate(claim)
        for a,ws in reg.items():
            bind((h[:4],a),ws)
        if x['closed']:
            z=g['nodes'][0]
            if borrow:
                route(p+bytes([_action(z)[1]]))
            root[_action(z)[1]]=(tuple(z.get('order',())),frozenset())
        else:
            parent=gaps.get(q[:-1])
            demand(parent and q[-1] in parent['ws'] and q[-1] not in parent['miss'] and
                   'white' in g['nodes'][0],'unattached positive subproof')
        levels[(len(q)-len(p))//2]+=1
        subtree_levels[_depth(g)]+=1
        ids[key(q)]=claim['digest']
        nodes+=claim['nodes']
    # Closed intermediate actions can be absent from the residual log. The
    # separate arm-specific rank table must nevertheless contain their ranks.
    prefixes=set()
    for a in list(gaps)+[bytes(claim['graph']['path']) for claim in x['proofs']]:
        for j in range(3,len(a),2):
            prefixes.add((key(a[:j]),a[j]))
    if borrow:
        demand(len(root)<=c.get('root_attempt',0) and len(gaps)-len(root)<=c.get('continued',0),
               'unrecorded fuzzy attack')
    best=min((len(v) for _,v in root.values()),default=None)
    return dict(full=x['closed'],partial=not x['closed'] and bool(ids),nodes=nodes,levels=levels,
                subtree_levels=subtree_levels,certs=ids,root=root,best=best,counts=c,
                gap_depth=gap_depth if gaps else None,
                attempts=len(gaps),sources=len(donors),prefixes=prefixes)


def _pair(a,b):
    return dict(common=len(a&b),borrow_only=len(a-b),tape_only=len(b-a),union=len(a|b))


def _comparison(a,b):
    demand(set(a)==set(b),'unmatched tasks')
    pairs={}
    for flag in ('full','partial','certs'):
        pairs[flag]=_pair({h for h,t in a.items() if t[flag]}, {h for h,t in b.items() if t[flag]})
    for label,selector in (
        ('subproof_boards',lambda h,v:set(v['certs'])),
        ('exact_receipts',lambda h,v:set(v['certs'].values())),
        ('direct_root_subproofs',lambda h,v:{q for q in v['certs'] if len(bytes.fromhex(q[1]))==len(bytes.fromhex(h))+3})):
        sets=[]
        for items in (a,b):
            s=set()
            for h,v in items.items():
                if v['partial']:
                    s.update(selector(h,v))
            sets.append(s)
        pairs[label]=_pair(*sets)
    gap,coincident=Counter(),Counter()
    equal_parent=Counter()
    for h,trial in a.items():
        other=b[h]
        x,y=trial['best'],other['best']
        if x is None or y is None:
            gap['both_absent' if x is y else 'borrow_absent' if x is None else 'tape_absent']+=1
        else:
            gap['borrow_fewer' if x<y else 'tape_fewer' if x>y else 'equal']+=1
            gap['comparable']+=1
            gap['borrow_missing']+=x
            gap['tape_missing']+=y
            equal_parent[y-x]+=1
        for move in trial['root'].keys() & other['root'].keys():
            left,right=trial['root'][move],other['root'][move]
            if left[0]!=right[0]:
                coincident['rank_mismatch']+=1
                continue
            l,r=left[1],right[1]
            coincident['same_move_and_order']+=1
            coincident['borrow_only_covered_replies']+=len(r-l)
            coincident['tape_only_covered_replies']+=len(l-r)
            coincident['borrow_fewer' if len(l)<len(r) else 'tape_fewer' if len(l)>len(r) else 'equal']+=1
    return dict(paired=pairs,best_root_paired=dict(gap),
                tape_minus_borrow_missing_histogram=dict(sorted(equal_parent.items())),
                same_move=dict(coincident))


def _summarize(items,seconds):
    counts,levels,sublevels=Counter(),Counter(),Counter()
    depth=Counter()
    missing=Counter()
    for v in items.values():
        counts.update(v['counts'])
        levels.update(v['levels'])
        sublevels.update(v['subtree_levels'])
        if v['gap_depth'] is not None:
            depth[v['gap_depth']]+=1
        if v['best'] is not None:
            missing[v['best']]+=1
    return dict(tasks=len(items),full=sum(x['full'] for x in items.values()),
                full_paths=[h for h,v in items.items() if v['full']],
                partial=sum(x['partial'] for x in items.values()),
                no_positive=sum(not v['certs'] for v in items.values()),nodes=sum(x['nodes'] for x in items.values()),
                certificates=sum(levels.values()),seconds=round(seconds,5),black_queries=counts['black'],
                certificate_distance_in_move_pairs=dict(sorted(levels.items())),
                subtree_and_depth=dict(sorted(sublevels.items())),deepest_recorded_gap=dict(sorted(depth.items())),
                best_root_missing_histogram=dict(sorted(missing.items())),
                no_recorded_root=len(items)-sum(missing.values()),counters=dict(counts),
                recorded_attack_rows=sum(v['attempts'] for v in items.values()))


def _stamps(claim):
    """Recompute the width-eight receipt hash at every internal board, including leaves."""
    g=claim['graph']
    _validate(claim)
    nodes={}
    groups=set()
    leaves=set()
    boards=set()
    def walk(q,j):
        if j in nodes:
            return nodes[j]
        z=g['nodes'][j]
        data=z
        if 'white' in z:
            b=z['black']
            data=dict(black=b,order=z['order'],children={
                str(w):walk(q+bytes([b,w]),z['white'][str(w)]) for w in z['order']})
            boards.add(key(q))
        stamp=A.digest(PROFILE+A.pos(q)+A.js(data)).hex()
        nodes[j]=stamp
        (groups if 'white' in z else leaves).add(stamp)
        return stamp
    demand(walk(bytes(g['path']),0)==claim['digest'],'inconsistent per-node receipt')
    return dict(roots={claim['digest']},branches=groups,leaves=leaves,boards=boards)


def _combine(total, stamps):
    for k,v in stamps.items():
        total.setdefault(k,set()).update(v)


def _hits(source,target):
    return dict(receipt_roots=len(source['roots']&target.get('branches',set())),
                exact_branch_nodes=len(source['branches']&target.get('branches',set())),
                exact_leaf_nodes=len(source['leaves']&target.get('leaves',set())),
                same_boards=len(source['boards']&target.get('boards',set())))


def _trace(arms,frozen,extras):
    """Count exact inclusions in later receipts, distinct from picking the same move."""
    merged=dict(frozen)
    source={'borrow':{},'tape':{}}
    report={}
    expected={}
    overlap={}
    for j in (0,3,1,2):
        stem=f'trial-{j}'
        d=T/stem
        ext=extras[j]
        overlap[stem+'.sqlite']=[sum(k not in merged for k in ext),
                               sum(k in merged and merged[k]!=ws for k,ws in ext.items())]
        for k,ws in ext.items():
            merged.setdefault(k,ws)
        method='borrow' if j in (0,3) else 'tape'
        used=Counter()
        full={}
        for h in _read(d/'plan.json')['tasks']:
            x=_blob(d/(h+'.json.gz'))
            for claim in x['proofs']:
                index=_stamps(claim)
                _combine(source[method],index)
                g=claim['graph']
                q=bytes(g['path'])
                demand(all(q[i] in merged[key(q[:i])] for i in range(3,len(q),2)) and
                       all(merged[(h[:4],k)]==ws for k,ws in ranks(g).items()),
                       'replay required after changed merge rank')
                if x['closed']:
                    full[h]=claim['digest']
                used['used']+=1
        expected[stem]=dict(accepted=full,changed={},counters=dict(used))
    if (T/'overlay.json').exists():
        demand(_read(T/'overlay.json')==overlap,'overlay counts')
    if (T/'rebound.json').exists():
        demand(_read(T/'rebound.json')==dict(profile=PROFILE.hex(),base=BASE,arms=expected)
               and not _read(T/'rebuilt.json'),'changed trial bindings')
    report['unique_source_nodes']={k:{a:len(s) for a,s in v.items()} for k,v in source.items()}
    report['borrow_in_tape']=_hits(source['borrow'],source['tape'])
    report['tape_in_borrow']=_hits(source['tape'],source['borrow'])
    report['patch_stages']=[]
    parent_roots=set(_read(R/'frontier.json')['paths'])
    prior={}
    stamped={}
    info={}
    work_stamps={}
    via=set()
    def batch(folder,issued):
        plan=_read(folder/'plan.json')
        summary=_read(folder/'summary.json')
        tasks=plan['tasks']
        demand(plan['profile']==PROFILE.hex() and len(set(map(key51,tasks)))==len(tasks)
               and summary['complete'] is True,'incomplete patch batch')
        stats=Counter()
        rows={}
        for h in tasks:
            p=bytes.fromhex(h)
            x=_blob(folder/(p.hex()+'.json.gz'))
            demand(h==x['path'] and x['profile']==PROFILE.hex() and type(x['closed']) is bool,
                   'wrong patch identity')
            if issued:
                demand(h in parent_roots and x['closed'],'invalid promoted root')
            if x['closed']:
                demand(len(x['proofs'])==1 and x['proofs'][0]['graph']['path']==list(p),
                       'bad patch attachment')
            stats.update(tasks=1,solved=int(x['closed']),certificates=len(x['proofs']),
                         queries=x['counts'].get('black',0))
            for claim in x['proofs']:
                stats['nodes']+=claim['nodes']
                g=claim['graph']
                q=bytes(g['path'])
                demand(q.startswith(p) and (x['closed'] or len(q)>len(p)), 'unrelated patch proof')
                if issued:
                    rows[h]=claim
                    if h in prior:
                        demand(prior[h]==claim,'changed issued claim')
                        continue
                marks=_stamps(claim)
                for k,ws in ranks(g).items():
                    demand(merged.setdefault((h[:4],k),ws)==ws,'unfrozen patch receipt')
                if issued:
                    stamped[h]=marks
                    b=_action(g['nodes'][0])[1]
                    root=arms['borrow'].get(h,{}).get('root',{}).get(b)
                    info[h]=dict(first_issued=stage,black=group([b]),
                        original_borrow_missing=sorted(root[1]) if root else None,
                        hits={k:_hits(s,marks) for k,s in source.items()})
                else:
                    _combine(work_stamps,marks)
        demand(+stats==Counter(summary['stats']),'invalid patch totals')
        return rows

    for stage in range(1000):
        folder=T/f'patch-issued{stage}'
        if not (folder/'summary.json').exists():
            break
        if stage:
            work=T/f'patch-work{stage-1}'
            if (work/'summary.json').exists():
                batch(work,False)
        current=batch(folder,True)
        demand(set(prior)<=set(current),'missing cumulative patch')
        state=T/f'repair-{stage}.json'
        if state.exists():
            repaired=_read(state)
            selected=set(repaired['completed'])
            demand(via<=selected<=set(current) and len(selected)==len(repaired['completed']),
                   'invalid patched route')
            for h in selected-via:
                demand(h not in prior and info[h]['original_borrow_missing'] is not None and
                       len(info[h]['original_borrow_missing'])<=4,'wrong borrowed move')
            via=selected
        cumulative={}
        for item in stamped.values():
            _combine(cumulative,item)
        report['patch_stages'].append(dict(stage=stage,issued=len(current),added=len(current)-len(prior),
             via_borrow=len(via),hits={k:_hits(s,cumulative) for k,s in source.items()},
             borrow_in_work=_hits(source['borrow'],work_stamps)))
        prior=current
    report['patch_roots']=info
    report['repair_paths']=sorted(via)
    return report


def audit():
    sample,frozen,donors,report=cohort()
    report['runtime_donors']=_runtime(donors,frozen)
    _preserve_transpositions(donors,frozen)
    arms={'borrow':{},'tape':{}}
    seconds=Counter()
    extras={}
    for j,method in enumerate(('borrow','tape','tape','borrow')):
        folder=T/f'trial-{j}'
        plan=_read(folder/'plan.json')
        s=_read(folder/'summary.json')
        tasks=[r['p'] for r in sample['parts'][j//2]]
        demand(plan==dict(tasks=tasks,secs=8,ms=450,workers=12,profile=PROFILE.hex())
               and s['complete'] is True and math.isfinite(s['seconds']) and s['seconds']>0 and
               {f.name for f in folder.glob('*.json.gz')}=={h+'.json.gz' for h in tasks},
               'wrong crossed arm or incomplete data')
        extra=_read(folder/'ranks.json')
        extension={}
        for h,ws in extra:
            q=bytes.fromhex(h)
            k=key(q)
            demand(k not in extension and frozen.get(k,ws)==ws and _grid(q) and
                   len(q)%2==1 and len(q)<=33 and len(ws)==8 and _grid(ws) and
                   not set(q)&set(ws),'malformed rank extension')
            extension[k]=ws
        extras[j]=extension
        before=len(extension)
        stats=Counter()
        for h in tasks:
            row=_blob(folder/(h+'.json.gz'))
            v=_task(h,row,donors[h],method=='borrow',frozen,extension)
            stats.update(tasks=1,solved=int(v['full']),nodes=v['nodes'],certificates=len(v['certs']),
                         queries=v['counts'].get('black',0))
            demand(h not in arms[method],'repeated arm task')
            arms[method][h]=v
        demand(+stats==Counter(s['stats']),'incorrect trial totals '+folder.name)
        seconds[method]+=s['seconds']
        demand(len(extension)==before,'missing certificate rank')
        for h in tasks:
            for k,w in arms[method][h]['prefixes']:
                ws=extension.get(k,frozen.get(k))
                demand(ws is not None and w in ws,'prefix outside recorded ranking')
        report.setdefault('new_ranks',{})[folder.name]=len(extension)
    result=dict(cohort=report)
    for name,items in arms.items():
        result[name]=_summarize(items,seconds[name])
    result.update(_comparison(arms['borrow'],arms['tape']))
    result['inclusion']=_trace(arms,frozen,extras)
    return result


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))
