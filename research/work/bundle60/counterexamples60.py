"""Non-destructive v60 error injection. All modified records stay in memory."""
from unittest.mock import patch

from actual60 import BUNDLE, prior_ranks
from batches53 import _read, _blob
from verify51 import key51, key, demand, ranks, validate8
import batches60 as audit


def check():
    folder = BUNDLE/'v60'
    root = folder/'result'
    prior = BUNDLE/'v59/result'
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
        return audit.next60(root,profile,r8,scope['order'],gaps,frontier)
    def edges():
        return audit._reconstruct(prior,root,meta['closed'])
    def prefix(p):
        demand(all(p[i] in r8[key(p[:i])] for i in range(3,len(p),2)), 'bad rank')
    def proof(x):
        g = x['graph']
        reg = ranks(g)
        p = bytes(g['path'])
        prefix(p)
        demand(all(r8[(p[:2].hex(),k)]==ws for k,ws in reg.items()), 'unfrozen proof')
        demand(validate8(g,reg,profile,35).hex()==x['digest'] and len(g['nodes'])==x['nodes'],
               'bad receipt')
        return bytes(g['path'])
    args = profile, r8, prefix, proof, previous
    def publish():
        return audit._batch(folder/'joint-issued',*args)
    def work():
        return audit._batch(folder/'patch-work0',*args,wave=0)
    def evidence():
        return audit.evidence60(root,meta,profile,r8,proof,prefix)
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
    inject(folder/'patch.json',lambda x:x.update(labels=['patch-issued0']),sources,'old pilot')
    inject(folder/'patch-work0/plan.json',lambda x:x.update(ms=1),work,'wrong ms')
    inject(folder/'patch-work0/summary.json',lambda x:x.update(complete=False),work,'unfinished')
    inject(folder/'patch-work0/summary.json',lambda x:x['stats'].update(solved=0),work,'fake solved')
    path = folder/'patch-work0'/(_read(folder/'patch-work0/plan.json')['tasks'][0]+'.json.gz')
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
    inject(path,lambda x:x['counts'].update(forced_defense=-1),work,'negative defenses',True)
    inject(path,lambda x:x['counts'].update(discarded_line=True),work,'non-numeric cuts',True)
    inject(folder/'joint.json',lambda x:x['via'].append(first),sources,'changed via')
    bench=BUNDLE/'bench60'
    def sample():
        audit._benchmark(bench,audit._read(bench/'sample.json'),r8)
    inject(bench/'sample.json',lambda x:x['parts'][1].reverse(),sample,'trial pairing')
    inject(bench/'sample.json',lambda x:x['parts'][0][0].update(rank=1),sample,'target rank')
    inject(bench/'sample.json',lambda x:x['parts'][0][0]['sources'][0].update(rank=8),sample,
           'false early donor')
    inject(bench/'sample.json',lambda x:x['parts'][0][0]['sources'].pop(),sample,'missing donor')
    second=_read(folder/'repair-2.json')
    previous_state=_read(folder/'repair-1.json')
    def check_repair():
        audit._repair(audit._read(folder/'repair-2.json'),{},issued,
                      previous_state['remaining'],previous_state['completed'])
    check_repair()
    inject(folder/'repair-2.json',lambda x:x['completed'].reverse(),check_repair,'changed repair order')
    inject(folder/'repair-2.json',lambda x:x['completed'].append(first),check_repair,'fake completion')
    inject(folder/'repair-2.json',lambda x:x['completed'].append(x['completed'][0]),check_repair,
           'double completion')
    a=next(iter(second['remaining']))
    inject(folder/'repair-2.json',lambda x:x['remaining'][a].append(a+'ff'),check_repair,
           'unknown missing reply')
    inject(folder/'repair-2.json',lambda x:x['remaining'].update({'00':['0001']}),check_repair,
           'unknown repair attack')
    print('v60 rejected',len(rejected),'mutations',rejected,flush=True)


if __name__=='__main__':
    check()
