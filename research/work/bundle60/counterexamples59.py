"""Non-destructive v59 error injection. All modified records stay in memory."""
from unittest.mock import patch

from actual59 import BUNDLE, prior_ranks
from batches53 import _read, _blob
from verify51 import key51, key, demand, ranks, validate8
import batches59 as audit


def check():
    folder = BUNDLE/'v59'
    root = folder/'result'
    prior = BUNDLE/'v58/result'
    scope = _read(BUNDLE/'width8/scope.json')
    profile = bytes.fromhex(scope['id'])
    r8,_ = prior_ranks(scope,prior)
    for h, ws, _ in _read(root/'extra.json'):
        demand(r8.setdefault(key51(h),ws)==ws, 'baseline changed')
    previous = {key51(h):h for h in _read(prior/'frontier.json')['paths']}
    meta = _read(root/'delta.json')
    gaps = {key51(r['path']):r for r in _read(root/'edges.json')['open']}
    frontier = _read(root/'frontier.json')['paths']
    def sources():
        return audit._sources(folder,meta,profile)
    def queue():
        return audit.next59(root,profile,r8,scope['order'],gaps,frontier)
    def edges():
        return audit._reconstruct(prior,root,meta['closed'])
    def prefix(p):
        demand(all(p[i] in r8[key(p[:i])] for i in range(3,len(p),2)), 'bad rank')
    def proof(x):
        g = x['graph']
        reg = ranks(g)
        q = bytes(g['path'])
        prefix(q)
        demand(all(r8[(q[:2].hex(),a)]==ws for a,ws in reg.items()) and
               validate8(g,reg,profile,35).hex()==x['digest'] and len(g['nodes'])==x['nodes'],
               'bad receipt')
        return q
    args = profile, r8, prefix, proof, previous
    def publish():
        return audit._batch(folder/'joint-issued',*args)
    def work():
        return audit._batch(folder/'focus-work0',*args,wave=0)
    def evidence():
        return audit.evidence59(root,meta,profile,r8,proof,prefix)
    rejected = []
    def reject(label, call):
        try:
            call()
        except ValueError:
            rejected.append(label)
        else:
            raise AssertionError('accepted '+label)
    def inject(path, edit, call, label, blob=False):
        read = _blob if blob else _read
        obj = read(path)
        edit(obj)
        with patch.object(audit,'_blob' if blob else '_read',
                          side_effect=lambda name: obj if name==path else read(name)):
            reject(label,call)
    # Confirm that all positive controls accept the unmodified records.
    queue()
    evidence()
    issued, _ = publish()
    first = next(iter(issued))
    current = folder/'joint-issued'/(first+'.json.gz')
    for label,change in [
        ('mapped instead of work',lambda x:x['inputs'].__setitem__(0,'mapped-replay')),
        ('mapped instead of joint',lambda x:x.update(labels=['mapped-replay'])),
        ('missing last wave',lambda x:x['inputs'].pop()),
        ('wrong predecessor',lambda x:x.update(base='0'*64)),
        ('wrong profile',lambda x:x.update(profile='0'*64)),
        ('changed picks',lambda x:x['summary'][0].update(picks=10000)),
        ('wrong continuation list',lambda x:x['todo'].clear()),
    ]:
        inject(folder/'joint.json',change,sources,label)
    inject(folder/'focus.json',lambda x:x.update(labels=['focus-issued0']),sources,'old pilot')
    bench = BUNDLE/'bench59'
    def experiments():
        return audit._rebound(folder,profile,r8,proof,prefix)
    inject(bench/'rebuilt.json',lambda x:x.pop(next(iter(x))),experiments,'missing replacement')
    inject(bench/'rebuilt.json',lambda x:next(iter(x.values())).update(digest='0'*64),
           experiments,'false replacement digest')
    inject(bench/'test-1/plan.json',lambda x:x.update(shared=False),experiments,'changed test arm')
    # Check the one position where ordering alone is insufficient. With no
    # donor the new White reply must be rejected, even for a complete graph.
    rebuilt=_read(bench/'rebuilt.json')
    changes=0
    for arm in ('test-1','test-2'):
        for ticket in _read(bench/arm/'plan.json')['tasks']:
            for claim in _blob(bench/arm/(ticket+'.json.gz'))['proofs']:
                if claim['digest'] not in rebuilt:
                    continue
                old=claim['graph']
                new=rebuilt[claim['digest']]['graph']
                old_ranks=ranks(old)
                new_ranks=ranks(new)
                if any(set(new_ranks[h])!=set(old_ranks[h]) for h in old_ranks.keys() & new_ranks.keys()):
                    reject('missing independent donor',lambda:audit._replacement(old,new,set()))
                    changes+=1
    demand(changes==1,'expected exactly one donor case')
    def bad_signal(**counts):
        return audit._tally(dict(counts=counts,closed=False),bytes.fromhex(first),r8)
    reject('multiple replans',lambda:bad_signal(replan=2))
    reject('alternative without replan',lambda:bad_signal(alt=1))
    reject('more than two new alternatives',lambda:bad_signal(replan=1,alt=3))
    reject('two picks without replan',lambda:bad_signal(strong_pick=2))
    reject('lost replan receipt',lambda:audit._promoted({}, {},{first:issued[first]}))
    reject('duplicate replan success',lambda:audit._promoted(issued,issued,{first:issued[first]}))
    inject(folder/'focus-work0/plan.json',lambda x:x.update(ms=1),work,'wrong ms')
    inject(folder/'focus-work0/summary.json',lambda x:x.update(complete=False),work,'unfinished')
    inject(folder/'focus-work0/summary.json',lambda x:x['stats'].update(solved=0),work,'fake solved')
    path = folder/'focus-work0'/(_read(folder/'focus-work0/plan.json')['tasks'][0]+'.json.gz')
    inject(path,lambda x:x['counts'].update(strong_pick=0,root_sibling=1),work,'unbacked sibling',True)
    inject(folder/'joint-issued/plan.json',lambda x:x['tasks'].append(first),publish,'duplicate root')
    inject(current,lambda x:x.update(closed=False),publish,'incomplete receipt',True)
    inject(current,lambda x:x['proofs'][0].update(digest='0'*64),publish,'changed digest',True)
    inject(current,lambda x:x['proofs'][0].update(nodes=0),publish,'changed node count',True)
    reject('lost checkpoint',lambda:audit._advance(issued,{}))
    conflicting = dict(issued)
    conflicting[first] = dict(issued[first],nodes=0)
    reject('changed checkpoint',lambda:audit._advance(issued,conflicting))
    reject('injected final certificate',lambda:audit._advance({},issued,final=True))
    for field in ['indices','prefix','single','gain','earliest','links','depth','omitted','duplicate']:
        def change(x):
            row = x['groups'][0]
            if field in ('indices','prefix','single'):
                row[field][0] += 1
            elif field=='omitted':
                x['groups'].pop()
            elif field=='duplicate':
                x['groups'][-1]=row
            else:
                row[field] += 1
        inject(root/'next.json',change,queue,field)
    inject(root/'edges.json',lambda x:x['open'][0]['need'].pop(),edges,'missing open edge')
    inject(root/'edges.json',lambda x:x['open'][0].update(b=255),edges,'switched black')
    inject(root/'support.json',lambda x:x.update(labels={'mapped-replay':[]}),evidence,'mapped support')
    inject(root/'support.json',lambda x:x['labels']['joint-issued'].append(first),evidence,'double count')
    inject(root/'retained.json',lambda x:x.update(replayed=-1),lambda:audit._retained(prior,root),
           'wrong replay count')
    print('v59 rejected',len(rejected),'mutations',rejected,flush=True)


if __name__=='__main__':
    check()
