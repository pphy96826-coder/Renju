"""Reconstruct v59 gains and the rank-indexed search queue from independent records."""
from collections import Counter, defaultdict
import hashlib
import math
import json

from batches53 import _read, _blob, _grid, _in_area, _principal
from verify51 import key, key51, demand, digest, ranks, validate8


def next59(root, profile, r8, order, gaps, frontier):
    """Reconstruct canonical missing edges, frozen ranks and the full dependency closure."""
    nxt = _read(root/'next.json')
    demand(nxt['profile'] == profile.hex(), 'v59 queue profile')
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
           'v59 canonical frontier')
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
    demand(len(rows) == len(grouped), 'v59 group count')
    selected = set()
    strata = Counter()
    for row in rows:
        demand(row['paths'], 'empty v59 group')
        first = bytes.fromhex(row['paths'][0])
        k = key(first[:-1])
        demand(k in grouped and k not in selected, 'duplicate or unknown v59 group')
        selected.add(k)
        ranks = r8[k]
        paths = sorted(grouped[k], key=lambda p:ranks.index(p[-1]))
        indices = [ranks.index(p[-1]) for p in paths]
        prefix = [order.index(first[1])]
        prefix.extend(r8[key(first[:j])].index(first[j]) for j in range(3, len(first)-1, 2))
        demand(row['paths'] == [p.hex() for p in paths] and row['depth'] == len(first) and
               row['indices'] == indices and row['prefix'] == prefix and
               all(type(v) is int for v in row['indices'] + row['prefix']),
               'v59 wrong representative, order or rank')
        gained = closure(paths)
        demand(row['links'] == sum(len(uses[key(p)]) for p in paths) and
               row['gain'] == len(gained) and
               row['single'] == [len(closure([p])) for p in paths] and
               row['earliest'] == min((len(bytes.fromhex(gaps[x]['path'])) for x in gained),
                                      default=len(first)), 'v59 dependency counts')
        strata.update(indices)
    demand(selected == set(grouped) and sum(strata.values()) == len(frontier), 'v59 queue coverage')
    print('v59 frontier by rank', [strata[i] for i in range(8)], len(rows), 'groups', flush=True)


# Time and task limits used in prior59.propose and prior59.run.
WAVES = ((5,108),(5,108),(6,108),(6,108),(7,98),(7,98),(7,90),(8,90))
BASE = '0e648841d581232acb3fad532ea4fa971bad21f968c9d58e6e729b98925eff7c'
FRONT = 'eb3ba92b44b45f1f97e308f52e99b615b8e119f8165a5223552a62e037b8e941'


def _sources(base, meta, profile):
    """Recover the two parallel records of the final experiment, including all checkpoints."""
    joint, focus = _read(base/'joint.json'), _read(base/'focus.json')
    names = ['focus-work'+str(i) for i in range(len(WAVES))]
    issued = ['focus-issued'+str(i) for i in range(len(names)+1)]
    demand(joint['base'] == meta['previous'] and joint['profile'] == profile.hex(),
           'v59 source lineage')
    demand(joint['labels'] == meta['labels'] == ['joint-issued'] and joint['inputs'] == names,
           'v59 unexpected or missing source')
    demand(focus == dict(joint, labels=[issued[-1]]), 'v59 inconsistent focus and joint records')
    demand({p.name for p in base.glob('focus-*') if p.is_dir()} == set(names+issued),
           'v59 missing or unexpected wave')
    demand(len(joint['summary']) == len(names) and isinstance(joint['todo'],dict),
           'v59 incomplete wave records')
    return names, issued, joint


def _tally(row, p, r8):
    """Validate ordering signals. They never constitute evidence that a child was solved."""
    counts = row['counts']
    picks, sibling = counts.get('strong_pick', 0), counts.get('root_sibling', 0)
    replan, alt = counts.get('replan',0), counts.get('alt',0)
    demand(type(replan) is int and replan in (0,1) and type(alt) is int and
           0 <= alt <= 2*replan, 'v59 invalid replanning counters')
    # Replan may call the sibling-guided solver twice. A solved replan
    # need not have tried a new action (the recorded alt count can be 0).
    demand(type(picks) is int and type(sibling) is int and 0 <= sibling <= 1 and
           sibling <= picks <= 1+replan and
           (not sibling or row['closed']) and
           (not picks or r8[key(p[:-1])].index(p[-1]) > 0), 'v59 impossible sibling signal')
    tape=counts.get('tape_offer',0)
    demand(type(tape) is int and tape>=0,'v59 invalid hint count')
    return Counter(tasks=1, solved=int(row['closed']), picks=picks, sibling=sibling, tape=tape,
                   replan=replan, switched=alt, alt_closed=int(replan and row['closed']))


def _batch(folder, profile, r8, prefix, proof, previous, wave=None, tried=None, pending=None):
    """Replay a single work batch or complete bundle of issued certificates."""
    plan, summary = _read(folder/'plan.json'), _read(folder/'summary.json')
    paths = plan['tasks']
    demand(plan['profile'] == profile.hex() and summary['complete'] is True and
           len(paths) == len(set(map(key51, paths))) and
           {x.name for x in folder.glob('*.json.gz')} == {h+'.json.gz' for h in paths},
           'v59 incomplete or duplicate tasks '+folder.name)
    if wave is None:
        demand(plan['method'] == 'exact sibling recombination' and
               all(previous.get(key51(h)) == h for h in paths), 'v59 wrong issued frontier')
    else:
        seconds, cap = WAVES[wave]
        demand((plan['secs'], plan['ms'], plan['workers']) == (seconds,450,12)
               and 0 < len(paths) <= cap, 'v59 budget mismatch')
    totals, signals, issued = Counter(), Counter(), {}
    for h in paths:
        p = bytes.fromhex(h)
        prefix(p)
        for i in range(2, len(p), 2):
            a = p[:i+1]
            demand(_in_area(p[i], p[:i]) and _grid(r8[key(a)]) and
                   all(_in_area(w, a) for w in r8[key(a)]), 'v59 task rank area')
        x = _blob(folder/(p.hex()+'.json.gz'))
        demand(h == p.hex() == x['path'] and x['profile'] == profile.hex() and
               type(x['closed']) is bool, 'v59 task identity')
        if x['closed']:
            demand(len(x['proofs']) == 1 and x['proofs'][0]['graph']['path'] == list(p),
                   'v59 wrong closed task root')
        if wave is None:
            demand(x['closed'] and not x['counts'] and not x['gaps'], 'v59 incomplete issued task')
            issued[h] = x['proofs'][0]
        else:
            tally=_tally(x,p,r8)
            signals.update(tally)
            if tally['replan']:
                demand(previous.get(key(p))==h and len(p)<34 and
                       (tried is None or key(p) not in tried),'v59 wrong replan target')
                if tally['alt_closed'] and pending is not None:
                    pending[h]=x['proofs'][0]
            if tried is not None:
                tried.add(key(p))
        for gap in x['gaps']:
            a = bytes.fromhex(gap['a'])
            ws = gap['ws']
            demand(a.startswith(p) and len(a)%2 == 1 and len(a) <= 33 and _grid(a)
                   and len(ws) == 8 and _grid(ws) and ws == r8[key(a)]
                   and _in_area(a[-1], a[:-1]) and all(_in_area(w,a) for w in ws)
                   and [w for w in ws if w in gap['miss']] == gap['miss'],
                   'v59 unbound residual list')
        totals.update(tasks=1, solved=int(x['closed']), certificates=len(x['proofs']),
                      queries=x['counts'].get('black',0))
        for claim in x['proofs']:
            q = proof(claim)
            demand(q.startswith(p) and (x['closed'] or len(q) > len(p)), 'v59 unrelated claim')
            totals['nodes'] += claim['nodes']
    demand(+totals == Counter(summary['stats']), 'v59 task totals '+folder.name)
    return issued, dict(signals)


def _advance(old, current, final=False):
    demand(all(current.get(h)==x for h,x in old.items()), 'v59 lost or changed certificate')
    if final:
        demand(set(old)==set(current), 'v59 extra final certificate')


def _coverage(issued, previous):
    """Count prior-frontier positions once, whether roots or internal positives."""
    found = set()
    for h, claim in issued.items():
        graph = claim['graph']
        stack, seen = [(bytes.fromhex(h),0)], set()
        while stack:
            p, i = stack.pop()
            if i in seen:
                continue
            seen.add(i)
            k = key(p)
            if k in previous:
                found.add(previous[k])
            node = graph['nodes'][i]
            for w, child in node.get('white', {}).items():
                stack.append((p+bytes([node['black'],int(w)]),child))
    return sorted(found)


def _retained(prior, root):
    def boundary(folder):
        f = _read(folder/'edges.json')['boundary']['file']
        demand(digest(folder/f)+'.json.gz' == f, 'v59 boundary digest')
        rows = _blob(folder/f)
        entries = {bytes(x['graph']['path']).hex():x for x in rows}
        demand(len(entries)==len(rows), 'v59 duplicate boundary')
        return f, entries
    source, old = boundary(prior)
    _, current = boundary(root)
    keep = _read(root/'retained.json')
    reused = sorted(h for h,v in current.items() if old.get(h)==v)
    demand(source == keep['source'] and sorted(keep['reused']) == reused and
           keep['replayed'] == len(current)-len(reused), 'v59 boundary reuse accounting')


def _reconstruct(prior, root, resolved):
    """Propagate only the newly proved leaves through the prior graph, longest paths first."""
    old = _read(prior/'edges.json')['open']
    solved = set(map(key51, resolved))
    still_open = {}
    for r in sorted(old, key=lambda x: -len(x['path'])):
        p = bytes.fromhex(r['path'])
        a = p+bytes([r['b']])
        remaining = [w for w in r['need'] if key(a+bytes([w])) not in solved]
        if remaining:
            still_open[key(p)] = dict(r, need=remaining)
        else:
            solved.add(key(p))
    current = _read(root/'edges.json')['open']
    demand(len(still_open)==len(current) and
           all(still_open.get(key51(r['path']))==r for r in current), 'v59 parent propagation')
    return len(old)-len(still_open)


def evidence59(root, meta, profile, r8, proof, prefix):
    base, prior = root.parent, root.parent.parent/'v58'/'result'
    demand(meta['previous']==digest(prior/'delta.json')==BASE and digest(prior/'frontier.json')==FRONT,
           'v59 wrong predecessor or frontier')
    previous = {key51(h): h for h in _read(prior/'frontier.json')['paths']}
    before, now = _principal(prior), _principal(root)
    demand(set(before) == set(now) and all(
        now[h]['black'] == z['black'] and now[h]['order'] == z['order']
        and (not z['solved'] or now[h]['solved']) for h,z in before.items()),
        'v59 opening strategy drift')
    names, checkpoints, record = _sources(base, meta, profile)
    support = _read(root/'support.json')
    demand(support['base']==meta['previous'] and support['profile']==profile.hex()
           and set(support['labels'])=={'joint-issued'}, 'v59 unbound support')

    # Check a repeated positive once. The cache key covers the complete
    # serialized certificate rather than its claimed digest or root alone.
    cache = {}
    def checked(claim):
        stamp = hashlib.sha256(json.dumps(claim,sort_keys=True,separators=(',',':')).encode()).digest()
        if stamp not in cache:
            cache[stamp] = proof(claim)
        return cache[stamp]

    tried = _rebound(base, profile, r8, checked, prefix)
    pending = {}
    args = profile, r8, prefix, checked, previous
    old, sizes, signals = {}, [], Counter()
    for j, name in enumerate(checkpoints):
        current, _ = _batch(base/name,*args)
        _advance(old,current)
        _promoted(old,current,pending)
        pending.clear()
        sizes.append(len(current))
        old = current
        if j < len(names):
            _, stats = _batch(base/names[j],*args,wave=j,tried=tried,pending=pending)
            demand(stats == record['summary'][j], 'v59 wave statistics '+names[j])
            signals.update(stats)
    demand(not pending,'v59 unresolved replan receipts')
    final, _ = _batch(base/'joint-issued',*args)
    _advance(old,final,final=True)
    resolved = _coverage(final,previous)
    demand(sorted(meta['closed'])==resolved==sorted(support['labels']['joint-issued']),
           'v59 publication support mismatch')
    demand(set(record['todo']) == set(previous.values())-set(final), 'v59 unresolved task accounting')
    for h, tails in record['todo'].items():
        demand(tails and len(tails)==len(set(map(key51,tails))), 'v59 repeated or empty task tails')
        p = bytes.fromhex(h)
        for ticket in tails:
            q = bytes.fromhex(ticket)
            prefix(q)
            demand(q[:2]==p[:2] and set(p[::2])<=set(q[::2]) and set(p[1::2])<=set(q[1::2]),
                   'v59 unrelated continuation')
    gained = _reconstruct(prior,root,resolved)
    _retained(prior,root)
    print('v59 evidence',len(names),'work batches',dict(signals),'checkpoints',sizes,
          len(resolved),'unique adopted positions',gained,'new parents',flush=True)


def _promoted(old,current,pending):
    """A success on a reconsidered original root must appear in the next issued pack."""
    demand(all(h not in old and current.get(h)==claim for h,claim in pending.items()),
           'v59 solved replan not issued intact')


def _signatures(graph):
    """Board-bound subtree fingerprints independent of graph indices and path permutations."""
    stamps={}
    def walk(p,i):
        if i in stamps:
            return stamps[i]
        node=graph['nodes'][i]
        if 'white' in node:
            a=p+bytes([node['black']])
            packet=[node['black'],node['order'],
                    [walk(a+bytes([w]),node['white'][str(w)]) for w in node['order']]]
        else:
            packet=node
        stamp=hashlib.sha256(json.dumps([key(p),packet],sort_keys=True,separators=(',',':')).encode()).hexdigest()
        stamps[i]=stamp
        return stamp
    walk(bytes(graph['path']),0)
    return stamps


def _replacement(old,new,donors):
    """Allow a changed reply set only where its additional edge has an exact prior subtree."""
    demand(old['path']==new['path'],'v59 changed replacement root')
    stamps=_signatures(new)
    seen=set()
    borrowed=set()
    def walk(i,j):
        if (i,j) in seen:
            return
        seen.add((i,j))
        a,b=old['nodes'][i],new['nodes'][j]
        if 'white' not in a:
            demand(a==b,'v59 changed terminal')
            return
        demand('white' in b and a['black']==b['black'],'v59 hidden change in Black strategy')
        for w,index in b['white'].items():
            if w in a['white']:
                walk(a['white'][w],index)
            else:
                stamp=stamps[index]
                demand(stamp in donors,'v59 new White reply without matching independent proof')
                borrowed.add(stamp)
    walk(0,0)
    return borrowed


def _experiment(base,profile,r8,prefix):
    bench,prior=base.parent/'bench59',base.parent/'v58'
    sample=_read(bench/'sample.json')
    demand(sample['profile']==profile.hex() and sample['base']==BASE and
           digest(bench/'sample.json')=='09a982bb7f8e01a217b829645f62acec84f527cc98ed087be61d15951a39b3ea'
           and digest(bench/'sample-ranks.json')=='afd76179fa14012be25992022f62907b5658e61f4657678d0cb38d4792f571dc'
           and digest(bench/'overlay.json')=='cfe8d532f19b5b42bcf1319011b5b042207d21c6727c21a1f9de20201321b824',
           'v59 changed experiment identities')
    for name in ('overlay.json','rebound.json','rebuilt.json'):
        if (base/name).exists():
            demand(_read(bench/name)==_read(base/name),'v59 conflicting copies of '+name)
    extra=_read(bench/'sample-ranks.json')
    demand(len(extra)==len(set(key51(h) for h,_ in extra)) and
           all(r8.get(key51(h))==ws for h,ws in extra),'v59 experimental rank not carried forward')
    groups=_read(prior/'result/next.json')['groups']
    source={h:i for g in groups for h,i in zip(g['paths'],g['indices'])}
    joint=_read(prior/'joint.json')
    previous={key51(h) for name in joint['inputs'] for h in _read(prior/name/'plan.json')['tasks']}
    parts=sample['parts']
    demand([len(x) for x in parts]==[12,12],'v59 group count')
    seen=set()
    for part in parts:
        for group in part:
            a=group['a']
            ws=group['order']
            demand(ws==r8[key51(a)] and len(group['tasks'])==len(group['origins'])==4,
                   'v59 sibling order or sample size')
            last=-1
            for h,origin in zip(group['tasks'],group['origins']):
                p=bytes.fromhex(h)
                prefix(p)
                k=key(p)
                i=ws.index(p[-1])
                demand(h[:-2]==a and last<i and k not in seen and k not in previous and
                       len(p)<=28 and 4<=source[origin]<8 and h in joint['todo'][origin],
                       'v59 stale or duplicate test case')
                seen.add(k)
                last=i
    return bench,parts,seen


def _rebound(base,profile,r8,proof,prefix):
    bench,parts,seen=_experiment(base,profile,r8,prefix)
    rebuilt=_read(bench/'rebuilt.json')
    used_replacements=set()
    all_donors=set()
    new_edges=set()
    arms={}
    original=[set(),set()]
    accepted=[set(),set()]
    summaries=[Counter(),Counter()]
    all_counts=Counter()
    for j in (0,3,1,2):
        name='test-'+str(j)
        folder=bench/name
        shared=int(j in (1,2))
        groups=parts[j//2]
        tasks=[h for group in groups for h in group['tasks']]
        plan=_read(folder/'plan.json')
        summary=_read(folder/'summary.json')
        demand(plan==dict(tasks=tasks,secs=5,ms=450,workers=12,shared=bool(shared),profile=profile.hex())
               and summary['complete'] is True and summary['seconds']>0 and
               {z.name for z in folder.glob('*.json.gz')}=={h+'.json.gz' for h in tasks},
               'v59 incomplete experiment arm')
        reports={g['parent']:g for g in summary['groups']}
        demand(len(reports)==len(summary['groups'])==12 and all(g['seconds']>0 for g in reports.values())
               and math.isclose(sum(g['seconds'] for g in reports.values()),summary['process_seconds']),
               'v59 group timing')
        changed,kept,counts,stats={},{},Counter(),Counter()
        for group in groups:
            detail=Counter()
            for i,h in enumerate(group['tasks']):
                row=_blob(folder/(h+'.json.gz'))
                p=bytes.fromhex(h)
                demand(h==row['path'] and row['profile']==profile.hex() and type(row['closed']) is bool
                       and type(row['previous_in_memory']) is int and 0<=row['previous_in_memory']<=i*shared,
                       'v59 trial identity or earlier siblings')
                if row['closed']:
                    demand(len(row['proofs'])==1 and row['proofs'][0]['graph']['path']==list(p),
                           'v59 closed trial without a root proof')
                    original[shared].add(h)
                detail.update(tasks=1,solved=int(row['closed']),queries=row['counts'].get('black',0),
                              certificates=len(row['proofs']),prior=row['previous_in_memory'],
                              sibling=row['counts'].get('root_sibling',0))
                for claim in row['proofs']:
                    g=claim['graph']
                    q=bytes(g['path'])
                    reg=ranks(g)
                    o=claim['digest']
                    demand(q.startswith(p) and (row['closed'] or len(q)>len(p)) and
                           claim['nodes']==len(g['nodes']) and validate8(g,reg,profile,35).hex()==o,
                           'v59 original experiment graph')
                    detail['nodes']+=claim['nodes']
                    if any(q[t] not in r8.get(key(q[:t]),[]) for t in range(len(p)+1,len(q),2)):
                        counts['outside-child']+=1
                        continue
                    target={a:r8[(h[:4],a)] for a in reg}
                    if reg!=target:
                        counts['rebind']+=1
                        if o not in rebuilt:
                            demand(any(set(target[a])!=set(ws) for a,ws in reg.items()),
                                   'v59 missing permutation receipt')
                            counts['miss']+=1
                            continue
                        new=rebuilt[o]
                        demand(proof(new)==q,'v59 wrong replacement root')
                        new_edges.update(_replacement(g,new['graph'],all_donors))
                        changed[o]=new['digest']
                        used_replacements.add(o)
                    else:
                        demand(proof(claim)==q,'v59 wrong source proof')
                        if not shared:
                            all_donors.update(_signatures(g).values())
                    counts['used']+=1
                    if row['closed']:
                        kept[h]=o
                        accepted[shared].add(h)
            demand(detail==Counter(reports[group['a']]['stats']),'v59 group statistics')
            stats.update(detail)
        demand(stats==Counter(summary['stats']),'v59 experiment statistics')
        stats.update(seconds=summary['seconds'],process_seconds=summary['process_seconds'])
        summaries[shared].update(stats)
        arms[name]=dict(accepted=kept,changed=changed,counters=dict(counts))
        all_counts.update(counts)
    demand(used_replacements==set(rebuilt) and
           _read(bench/'rebound.json')==dict(base=BASE,profile=profile.hex(),arms=arms),
           'v59 extra or missing replacement evidence')
    a,b=original
    x,y=accepted
    checked=dict(distinct=len(seen),bound_counts=[len(x),len(y)],bound_common=len(x&y),bound_union=len(x|y),
                 independent=summaries[0],shared=summaries[1],common=len(a&b),union=len(a|b),
                 independent_only=len(a-b),shared_only=len(b-a))
    demand(checked==_read(bench/'checked.json'),'v59 failed benchmark reproduction')
    print('v59 paired experiment',len(seen),'cases',dict(all_counts),len(new_edges),
          'matched donor subtrees',len(x|y),'distinct successful tasks',flush=True)
    return seen
