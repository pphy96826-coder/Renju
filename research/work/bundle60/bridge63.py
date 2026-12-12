"""Validate work receipts separately from the merged proof obligations."""
from collections import Counter, defaultdict
from math import isfinite
from pathlib import Path
from batches53 import _read, _grid, _principal
from batches60 import _batch, _coverage, _reconstruct, _retained
from bridge62 import _orders, _links
from verify63 import key, key51, demand


def next_queue(root, profile, r8, order, gaps, frontier):
    """Reconstruct canonical missing edges, frozen ranks and the full dependency closure."""
    nxt = _read(root/'next.json')
    demand(nxt['profile'] == profile.hex(), 'queue profile')
    uses, children, direct = defaultdict(set), {}, defaultdict(list)
    for parent, edge in gaps.items():
        a = bytes.fromhex(edge['path']) + bytes([edge['b']])
        children[parent] = set()
        for w in edge['need']:
            q = a + bytes([w])
            child = key(q)
            children[parent].add(child)
            uses[child].add(parent)
            if child not in gaps:
                direct[child].append((len(edge['need']), q))

    # At a transposition, choose the parent with fewer missing replies and
    # break ties by the recorded sequence, not by the first DFS visit.
    chosen = {k: min(candidates)[1] for k, candidates in direct.items()}
    demand(len(frontier) == len(chosen) and set(frontier) == {p.hex() for p in chosen.values()},
           'canonical frontier')
    grouped = defaultdict(list)
    for p in chosen.values():
        grouped[key(p[:-1])].append(p)

    def closure(paths):
        solved = set(map(key, paths))
        stack = list(solved)
        added = set()
        while stack:
            for parent in uses[stack.pop()]:
                if parent not in solved and children[parent] <= solved:
                    solved.add(parent)
                    added.add(parent)
                    stack.append(parent)
        return added

    rows = nxt['groups']
    demand(len(rows) == len(grouped), 'group count')
    selected = set()
    strata = Counter()
    for row in rows:
        demand(row['paths'], 'empty group')
        first = bytes.fromhex(row['paths'][0])
        k = key(first[:-1])
        demand(k in grouped and k not in selected, 'duplicate or unknown group')
        selected.add(k)
        ranks = r8[k]
        paths = sorted(grouped[k], key=lambda p:ranks.index(p[-1]))
        indices = [ranks.index(p[-1]) for p in paths]
        prefix = [order.index(first[1])]
        prefix.extend(r8[key(first[:j])].index(first[j]) for j in range(3, len(first)-1, 2))
        demand(row['paths'] == [p.hex() for p in paths] and row['depth'] == len(first) and
               row['indices'] == indices and row['prefix'] == prefix and
               all(type(v) is int for v in row['indices'] + row['prefix']),
               'wrong representative, order or rank')
        gained = closure(paths)
        demand(row['links'] == sum(len(uses[key(p)]) for p in paths) and
               row['gain'] == len(gained) and
               row['single'] == [len(closure([p])) for p in paths] and
               row['earliest'] == min((len(bytes.fromhex(gaps[x]['path'])) for x in gained),
                                      default=len(first)), 'dependency counts')
        strata.update(indices)
    demand(selected == set(grouped) and sum(strata.values()) == len(frontier), 'queue coverage')
    print(root.parent.name,'frontier by rank', [strata[i] for i in range(8)], len(rows), 'groups', flush=True)


def _summary(base,names,summaries):
    """The search log is not a substitute for an attached full certificate."""
    demand(isinstance(names,list) and isinstance(summaries,list) and
           len(names)==len(summaries) and all(isinstance(n,str) and n for n in names)
           and len(names)==len(set(names)), 'unknown, duplicate or missing batch')
    files=set()
    totals=Counter()
    source=base.resolve()
    for name,stats in zip(names,summaries):
        relative=Path(name)
        demand(not relative.is_absolute() and relative.as_posix()==name and
               relative.parts and '..' not in relative.parts and
               relative.parts[0] not in ('joint-issued','result'), 'invalid work batch '+name)
        path=(base/relative/'summary.json').resolve()
        demand(source in path.parents and path.is_file() and path.relative_to(source).parts[0]
               not in ('joint-issued','result'), 'missing or out-of-scope receipt '+name)
        st=path.stat()
        identity=(st.st_dev,st.st_ino)
        demand(identity not in files, 'duplicate physical work receipt '+name)
        files.add(identity)
        raw=_read(path)
        demand(isinstance(raw,dict) and raw.get('complete') is True and
               isinstance(raw.get('stats'),dict) and 'seconds' not in raw['stats'] and
               isinstance(stats,dict) and stats==dict(raw['stats'],seconds=raw.get('seconds')),
               'unfinished or changed work receipt '+name)
        for row in (stats,dict(raw['stats'],seconds=raw['seconds'])):
            seconds=row['seconds']
            demand(type(seconds) in (int,float) and isfinite(seconds) and seconds>=0 and
                   all(type(v) is int and v>=0 for k,v in row.items() if k!='seconds')
                   and 'tasks' in row and row.get('solved',0)<=row['tasks'],
                   'invalid work statistics '+name)
        totals.update(stats)
    print(base.name,'work receipts',len(files),'tasks',totals['tasks'],'solved',totals['solved'],
          'queries',totals['queries'],'batch seconds',round(totals['seconds'],3),flush=True)
    return totals


def _source(base,meta,profile,previous,issued,resolved):
    joint=_read(base/'joint.json')
    demand(joint['base']==meta['previous'] and joint['profile']==profile.hex()
           and joint['labels']==meta['labels']==['joint-issued'], 'wrong source or label')
    demand(_read(base/'result/support.json')==dict(profile=profile.hex(),base=meta['previous'],
           labels={'joint-issued':resolved}), 'wrong release support')
    _summary(base,joint['inputs'],joint['summary'])
    # Routes on the work queue can use exploratory rankings. They must be
    # consistent extensions of old roots, but are never considered positive.
    todo=joint['todo']
    demand(isinstance(todo,dict) and len(todo)==len(previous)-len(resolved) and
           set(map(key51,todo))==set(previous)-set(map(key51,resolved)), 'unaccounted continuation')
    for h,tails in todo.items():
        p=bytes.fromhex(h)
        demand(previous.get(key(p))==h and isinstance(tails,list) and tails
               and len(tails)==len(set(map(key51,tails))), 'duplicate or noncanonical work item')
        for tail in tails:
            q=bytes.fromhex(tail)
            demand(_grid(q) and len(q)%2==0 and len(q)<=34 and q[:2]==p[:2]
                   and set(p[::2])<=set(q[::2]) and set(p[1::2])<=set(q[1::2]), 'unrelated work item')
    if 'digests' in joint:
        demand(joint['digests']=={h:x['digest'] for h,x in issued.items()},'changed joint digest')


def evidence(root,meta,profile,r8,proof,prefix,previous_rank_keys,extra,version):
    base=root.parent
    prior=base.parent/f'v{version-1}/result'
    demand(version>=62 and root==base.parent/f'v{version}/result', 'wrong archive')
    previous={key51(h):h for h in _read(prior/'frontier.json')['paths']}
    before=_read(prior/'delta.json')
    issued,_=_batch(base/'joint-issued',profile,r8,prefix,proof,previous)
    resolved=_coverage(issued,previous)
    demand(issued and meta['closed']==resolved and
           len(previous)==before['missing']==meta['missing']+len(resolved), 'unjustified frontier delta')
    _source(base,meta,profile,previous,issued,resolved)
    t,n,a=_orders(prior,previous_rank_keys,extra,issued,r8,strict=True)
    gained=_reconstruct(prior,root,resolved)
    demand(gained==before['open']-meta['open']==meta['parents']-before['parents'] and
           set(before['all4'])<=set(meta['all4']), 'wrong parent or White 4 delta')
    old=_principal(prior)
    new=_principal(root)
    demand(set(old)==set(new) and all(new[h]['black']==z['black'] and new[h]['order']==z['order']
           and (not z['solved'] or new[h]['solved']) for h,z in old.items()),'opening strategy changed')
    _retained(prior,root)
    links=_links(prior,root,profile,resolved,issued)
    counts=Counter(r8[key51(h[:-2])].index(int(h[-2:],16)) for h in resolved)
    print(f'v{version} direct proofs',len(issued),'nodes',sum(x['nodes'] for x in issued.values()),
          'distinct closed', len(resolved),'by rank',[counts[i] for i in range(8)],
          'orders used/new/appended',t,n,a,'attachments',links,'parents closed',gained,
          'pending',before['missing'],'->',meta['missing'],flush=True)
