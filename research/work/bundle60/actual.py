"""Fast incremental replay after an authenticated v56 baseline.

Run python3 -B actual.py from the release or from work/audit57verify.
The full historical replay and optional external referee remain in verify8.py.
"""
from pathlib import Path
import sys
import hashlib
import json

HERE = Path(__file__).resolve().parent
BUNDLE = HERE if (HERE/'width8').is_dir() else HERE.parent/'bundle57'
sys.path.insert(1,str(BUNDLE))

import verify51
from verify51 import key, key51, digest, demand, expect_paths
from batches53 import _read, _blob


def prior_ranks(scope, prior):
    """Restore the cumulative rank table and older width-four prefixes."""
    width = BUNDLE/'width8'
    frozen, earlier = {}, {}
    for w in scope['order'][:4]:
        h = bytes([112,w]).hex()
        rows = _read(BUNDLE/'end-13/checkpoint/width-v21'/(h+'-progress.json'))['ranks']
        rows.update(_read(BUNDLE/'gate49'/(h+'-delta.json')))
        earlier.update({(h,k):ws for k,ws in rows.items()})
    def bind(p, ws):
        demand(frozen.setdefault(key(p),ws)==ws, 'inconsistent baseline ranks')
    def bind_rows(rows):
        for r in rows:
            bind(bytes.fromhex(r['p'])+bytes([r['b']]),r['ord'])
    for path in [width/'pilot.json',*sorted((width/'chunks').glob('*.json'))]:
        bind_rows(_read(path)['rows'])
    bind_rows(_read(width/'top.json')['roots'])
    bind_rows([x['candidates'][0] for x in _read(width/'openings.json')['targets']])
    for path,ws,_ in _read(prior/'extra.json'):
        bind(bytes.fromhex(path),ws)
    return frozen,earlier


def prior_state(prior, profile):
    """Rebuild which parents each retained receipt covers without inventing a union witness."""
    meta = _read(prior/'delta.json')
    certified = set(map(key51,_read(prior/'parent-paths.json')))
    parents = certified | {key51(x['path']) for x in _read(prior/'edges.json')['open']}
    demand(len(certified)==meta['parents'] and len(parents)==meta['parents']+meta['open'],
           'bad baseline parent counts')
    active = set(meta['reused'])
    by_digest = {}
    releases = [prior]
    for i in range(int(prior.parent.name[1:])-1,49,-1):
        d = BUNDLE/f'v{i}'
        releases.append(d/_read(d/'current.json')['release'])
    releases += [BUNDLE/'width8'/label for label in ('fold4','fold3','fold2','fold1','base')]
    for folder in releases:
        index = _read(folder/'index.json')
        demand(index['profile']==profile.hex(), 'bad prior receipt profile')
        for part in index['parts']:
            path = folder/part['file']
            demand(digest(path)+'.json.gz'==part['file'], 'bad prior receipt file')
            for row in _blob(path):
                stamp = row['digest']
                if folder==prior:
                    demand(stamp not in active, 'duplicate baseline receipt')
                    active.add(stamp)
                if stamp not in active or stamp in by_digest:
                    continue
                g = row['graph']
                stack = [(bytes(g['path']),0)]
                seen, covered = set(), set()
                while stack:
                    p,j = stack.pop()
                    if j in seen:
                        continue
                    seen.add(j)
                    z = g['nodes'][j]
                    if 'white' not in z:
                        continue
                    k = key(p)
                    if k in parents:
                        covered.add(k)
                    stack.extend((p+bytes([z['black'],int(w)]),i) for w,i in z['white'].items())
                by_digest[stamp] = covered
        if set(by_digest)==active:
            break
    demand(len(active)==meta['roots'] and set(by_digest)==active and
           set().union(*by_digest.values())==certified, 'prior receipt coverage')
    return parents, certified, active, by_digest


def run(version=57):
    demand(BUNDLE.resolve()==verify51.D.resolve(), 'mixed bundle roots')
    prior = BUNDLE/f'v{version-1}'/'result'
    if version==57:
        demand(digest(prior/'delta.json')=='d544a9a9c97e7c2ef7fdc69bff06972021dc8ff273b7087d91efc043d72f6507'
               and digest(prior/'frontier.json')=='3ad08c55d228cedc643302d5676779c4371c59ae0808135a027d49ebf765fd8e',
               'v56 prior changed')
    scope = _read(BUNDLE/'width8/scope.json')
    profile = bytes.fromhex(scope['id'])
    spec = json.dumps(scope['spec'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    demand(hashlib.sha256(spec).digest()==profile and scope['spec']['width']==8 and
           scope['spec']['cap']==35, 'scope changed')
    frozen, earlier = prior_ranks(scope,prior)
    parents, certified, active, receipts = prior_state(prior, profile)
    print('Prior snapshot',len(certified),'parents',len(active),'receipts',len(frozen),'ranks',flush=True)
    expect_paths(profile,scope,parents,earlier,frozen,certified,active,receipts,None,None,None,version)


if __name__=='__main__':
    run()
