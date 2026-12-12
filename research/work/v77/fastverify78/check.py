"""Run cross-checks against the frozen v77 reports and the legacy C++ replay."""
if __package__:
    from .run import HERE, reader, audit
else:
    from run import HERE, reader, audit
from pathlib import Path
import argparse
import json

PAIRS = [('clean77','verified77'),('add77','extra77'),('end77','last77'),
         ('focus77','done77'),('h1177','root77'),('g1177','gdone77')]


def compare(expected, result):
    # Convert numeric histogram keys to strings like a JSON round-trip.
    actual = json.loads(json.dumps(result))
    for k in ('sha256','depths','remaining','roots','complete','absolute_bound',
              'reachable','unused','claims','decisions','tactical','hist','sources','format'):
        if expected[k] != actual[k]:
            raise ValueError('different replay field '+k)


def measure(jobs=2, repeat=1, sample='h1177'):
    path = HERE.parent/'results'/(sample+'.json.gz')
    times = []
    for i in range(repeat):
        if i % 2 == 0:
            old = reader.audit(jobs, path, save=False, strict=True)
            new = audit(jobs, path)
        else:
            new = audit(jobs, path)
            old = reader.audit(jobs, path, save=False, strict=True)
        compare(json.loads(json.dumps(old)), new)
        times.append([old['seconds'],new['seconds']])
    summary = dict(path=path.name, sha256=new['sha256'], jobs=jobs, times=times,
                   ratio=sum(r[0] for r in times)/sum(r[1] for r in times),
                   decisions=new['decisions'], claims=new['claims'], nodes=new['tactical']['nodes'])
    print(json.dumps(summary), flush=True)
    return summary


def cross(jobs, pairs):
    claimed = set()
    values = {}
    for proof, report in pairs:
        path = HERE.parent/'results'
        result = audit(jobs, path/(proof+'.json.gz'))
        expected = json.loads((path/(report+'.json')).read_bytes())
        compare(expected, result)
        if claimed.intersection(result['depths']):
            raise ValueError('overlapping White 4 claims')
        claimed.update(result['depths'])
        values[proof] = {k:result[k] for k in ('sha256','claims','decisions','absolute_bound','seconds',
                                                'replay_seconds','traversal_seconds','tactical','grouping','unused')}
        print(proof, result['claims'],result['seconds'],flush=True)
    return dict(jobs=jobs,claims=len(claimed),volumes=values)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('-j',type=int,default=2)
    p.add_argument('--skip-large',action='store_true')
    p.add_argument('--include-live',action='store_true')
    p.add_argument('--compare',action='store_true')
    p.add_argument('--sample',default='h1177')
    p.add_argument('--repeat',type=int,default=1)
    p.add_argument('-o',type=Path)
    args=p.parse_args()
    if args.compare:
        result=measure(args.j,args.repeat,args.sample)
    else:
        pairs=PAIRS[1:] if args.skip_large else PAIRS[:]
        if args.include_live:pairs.append(('live77','live-verified77'))
        result=cross(args.j, pairs)
    if args.o:
        args.o.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
