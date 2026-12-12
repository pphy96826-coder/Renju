"""Recompute replacement reachability from prior AND edges and exact witness identities."""
from collections import defaultdict
from batches53 import _read,_blob
from batches60 import _batch,_retained,_coverage
from bridge62 import _collect,_orders
from verify63 import key,key51,demand,digest,validate8,ranks

BASE='d30be2d1f27cd091998d9ea662368380d284df838ecc492d11b0e83959b37291'
FRONT='797f25b35173b7a14689aecf896cfc85e1acfe43168b22d058d74205aea60f5d'


def children(row,field='need'):
    a=bytes.fromhex(row['path'])+bytes([row['b']])
    return {w:key(a+bytes([w])) for w in row[field]}


def project(opened,previous,direct,switched):
    """An old obligation is retired only if no live predecessor still uses it."""
    seen=set()
    stack=[k for k,r in opened.items() if len(r['path'])==4]
    while stack:
        k=stack.pop()
        if k in seen:
            continue
        seen.add(k)
        if k in opened and k not in switched:
            stack.extend(children(opened[k]).values())
    demand(set(switched)<=seen&opened.keys() and set(direct)<=seen&previous.keys(),
           'unreachable or misplaced attachment')
    skipped=opened.keys()-seen
    displaced=previous.keys()-seen
    solved=set(direct)|set(switched)
    gaps={}
    for k in sorted(opened.keys()&seen,key=lambda k:-len(opened[k]['path'])):
        if k in switched:
            continue
        row=opened[k]
        missing=[w for w,child in children(row).items() if child not in solved]
        if missing:
            gaps[k]=dict(row,need=missing)
        else:
            solved.add(k)
    promoted=solved&opened.keys()
    remaining=previous.keys()-displaced-set(direct)
    return skipped,displaced,promoted,gaps,remaining


def attachments(base,profile,opened,previous):
    stage=_read(base/'stage.json')
    demand(stage['profile']==profile.hex() and stage['base']==digest(base.parent/'v63/result/delta.json')==BASE,
           'wrong transfer baseline')
    issued={}
    direct={}
    switched={}
    source_keys=defaultdict(dict)
    for x in stage['attached']:
        h=x['p'];k=key51(h);c=x['claim'];g=c['graph']
        demand(bytes(g['path']).hex()==h and h not in issued and c['nodes']==len(g['nodes'])
               and validate8(g,ranks(g),profile,35).hex()==c['digest'],'bad attachment')
        if x['kind']=='direct':
            demand(previous.get(k)==h and x['old'] is None and k not in direct,'invalid direct attachment')
            direct[k]=h
        else:
            z=g['nodes'][0]
            move=z['vcf'][0] if 'vcf' in z else z['black']
            demand(x['kind']=='replace' and k in opened and opened[k]['path']==h and
                   opened[k]['b']==x['old'] and move!=x['old'] and k not in switched,
                   'invalid parent replacement')
            switched[k]=move
        issued[h]=c
        source_keys[x['source']][k]=set()
    require_sources(base,stage,profile,source_keys)
    return stage,issued,direct,switched


def require_sources(base,stage,profile,tracks):
    """Unused experimental trees are checked internally, never added to frozen orders."""
    verified=[]
    for path in sorted((base/'attempts').glob('*.gz')):
        doc=_blob(path)
        c=doc.get('claim')
        if not c:
            continue
        g=c['graph'];p=bytes(g['path'])
        demand(doc['line'].startswith(p.hex()) and c['nodes']==len(g['nodes'])
               and validate8(g,ranks(g),profile,35).hex()==c['digest'], 'changed trial claim')
        verified.append(dict(source=path.name,path=p.hex(),digest=c['digest'],nodes=c['nodes']))
        if path.name in tracks:
            _collect(c,profile,{},tracks[path.name])
    demand(len(verified)==len(stage['verified']) and verified==stage['verified'],'inconsistent verified trial list')
    for x in stage['attached']:
        demand(x['claim']['digest'] in tracks[x['source']][key51(x['p'])],
               'no exact subtree in referenced trial')


def reconstruct(base,profile):
    prior=base.parent/'v63/result'
    before=_read(prior/'delta.json')
    opened={key51(r['path']):r for r in _read(prior/'edges.json')['open']}
    previous={key51(h):h for h in _read(prior/'frontier.json')['paths']}
    stage,issued,direct,switched=attachments(base,profile,opened,previous)
    skip,displaced,gain,gaps,left=project(opened,previous,direct,switched)
    stats=dict(remaining=len(left),parents=before['parents']+len(gain),open=len(gaps),
               bypassed=sorted(opened[k]['path'] for k in skip),direct=sorted(direct.values()),
               superseded=sorted(previous[k] for k in displaced),
               promoted=sorted(opened[k]['path'] for k in gain))
    demand(dict(stage['stats'],bypassed=sorted(stage['stats']['bypassed']))==stats and
           set(map(key51,stage['frontier']))==left and len(stage['frontier'])==len(left),
           'projection or reachability mismatch')
    print('v64 replayed attempts',len(stage['verified']),'attached',len(issued),stats,flush=True)
    return stage,issued,direct,switched,stats,opened,previous,gaps


def prepare(root,meta,profile,prior_roots):
    state=reconstruct(root.parent,profile)
    stage,issued,direct,switched,stats,old,previous,gaps=state
    demand(meta['switches']=={old[k]['path']:b for k,b in switched.items()}
           and meta['bypassed']==len(stats['bypassed']) and sorted(meta['discarded'])==stats['bypassed']
           and meta['closed']==stats['direct'] and meta['replaced']==stats['superseded']
           and all(not meta[k] for k in ('alternatives','offset','stage','attached')),
           'v64 incompatible parent or leaf changes')
    for k,b in switched.items():
        z=issued[old[k]['path']]['graph']['nodes'][0]
        prior_roots[k]=dict(b=b,order=z.get('order'))
    return state


def evidence64(root,meta,profile,r8,proof,prefix,previous_rank_keys,extra,state,certified,registered,gaps):
    stage,issued,direct,switched,stats,old,previous,expected=state
    prior=root.parent.parent/'v63/result'
    demand(gaps==expected and registered==certified|set(map(key51,stats['promoted'])),
           'v64 changed parent closure')
    demand(sorted(stage['frontier'])==sorted(_read(root/'frontier.json')['paths']) and
           stage['cover']==_read(root/'coverage.json') and
           stage['pressure']['rows']==_read(root/'pressure.json')['rows'],'v64 changed staged outcome')
    joint=_read(root.parent/'joint.json')
    demand(joint['base']==BASE and joint['profile']==profile.hex() and
           joint['labels']==meta['labels']==['joint-issued'] and
           joint['inputs']==joint['summary']==[], 'v64 release source')
    demand(_read(root/'support.json')==dict(base=BASE,profile=profile.hex(),
           labels={'joint-issued':stats['direct']}), 'v64 changed direct support')
    left=set(map(key51,stage['frontier']))
    prior_todo=_read(prior.parent/'joint.json')['todo']
    demand(len(joint['todo'])==len(left) and set(map(key51,joint['todo']))==left and
           joint['todo']=={h:v for h,v in prior_todo.items() if key51(h) in left},
           'v64 displaced or changed continuation')
    issued_only,_=_batch(root.parent/'joint-issued',profile,r8,prefix,proof,previous)
    demand(issued_only=={h:issued[h] for h in direct.values()} and
           _coverage(issued_only,previous)==stats['direct'], 'unexpected direct attachment')
    for h,x in issued.items():
        demand(proof(x).hex()==h,'invalid attached path')
    t,n,a=_orders(prior,previous_rank_keys,extra,issued,r8,strict=True)
    _retained(prior,root)
    oldfile=_read(prior/'edges.json')['boundary']['file']
    kept=set(_read(root/'retained.json')['reused'])
    dropped={key(bytes(x['graph']['path'])):x['digest'] for x in _blob(prior/oldfile)
             if bytes(x['graph']['path']).hex() not in kept}
    def slots(keys):
        return {c for k in keys for c in children(old[k],'order').values()}
    removed=set(switched)|set(map(key51,stats['bypassed']))
    released=slots(removed)-slots(old.keys()-removed)
    tracked={k:set() for k in set(map(key51,issued))|dropped.keys()}
    stable={k:r for k,r in old.items() if k not in removed}
    for part in _read(root/'index.json')['parts']:
        for x in _blob(root/part['file']):
            _collect(x,profile,stable,tracked)
    for x in _blob(root/_read(root/'edges.json')['boundary']['file']):
        if bytes(x['graph']['path']).hex() not in kept:
            _collect(x,profile,stable,tracked)
    demand(all(x['digest'] in tracked[key51(h)] for h,x in issued.items()),
           'missing exact adopted subtree in publication')
    demand(all(k in released or stamp in tracked[k] for k,stamp in dropped.items()),
           'unjustified lost existing boundary proof')
    print('v64 used/new/appended ranks',t,n,a,'direct',len(direct),'switched',len(switched),
          'superseded',len(stats['superseded']),'old boundary retained',len(kept),
          'promoted',sum(v in tracked[k] for k,v in dropped.items()),
          'retired',sum(v not in tracked[k] for k,v in dropped.items()),flush=True)
