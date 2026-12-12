"""Blind solve, compact leaf reconstruction and full White replay on the 190-position corpus.

Run after sh build.sh. Optional --compare checks the timing harness's classifications,
without using its choices as hints. Only prefix bytes enter the search.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from independent70 import require, selftest, unique, verify
from short70 import ROOT, VERSION, encoded, leaf, reopen, solve

LIB = ROOT / 'libmate10.so'
GROUPS = {'5': 50, '7': 50, '9': 50, '11+': 20, 'unsolved': 20}


def check(job):
    prefix, budget, mode = job
    p = bytes.fromhex(prefix)
    result = solve(p, budget=budget, mode=mode, detail=True)
    status = result['status']
    require(result['p'] == prefix and result['hint'] == -1, 'position or hint changed')
    require(status in ('WIN', 'UNKNOWN'), 'unexpected tactical result')
    row = {'p': prefix, 'status': status, 'cutoff': result['stats']['cutoff']}
    if status == 'WIN':
        require(not row['cutoff'], 'accepted unfinished proof')
        marker = leaf(result)
        restored = reopen(p, marker)
        require(restored['proof'] == result['proof'], 'compact marker mismatch')
        counts = verify(restored, LIB)
        require(counts['d'] == result['d'], 'distance mismatch')
        row.update(b=result['b'], d=result['d'], digest=marker['digest'], replay=counts)
    else:
        require(not ({'proof', 'b', 'd'} & result.keys()), 'unknown result exposed proof')
    return row


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--sample', type=Path, default=ROOT / 'sample70.json')
    ap.add_argument('--budget', type=int, default=6000)
    ap.add_argument('--mode', type=int, choices=(0, 1, 2), default=2)
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--compare', type=Path, help='bench-<budget>-<mode>.json to check')
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()
    out = args.out or ROOT / f'verified-{args.budget}-{args.mode}.json'
    files = [args.sample, LIB, ROOT / 'independent70.py', ROOT / 'verify_batch70.py',
             ROOT / 'short70.py', ROOT / 'rules.c', ROOT / 'rules.h',
             ROOT / 'forbidden.c', ROOT / 'mate10.cpp']
    if args.compare:
        files.append(args.compare)
    hashes = {p.name: digest(p) for p in files}
    sample = json.loads(args.sample.read_bytes(), object_pairs_hook=unique)
    require(Counter(s['group'] for s in sample) == GROUPS, 'incomplete sample groups')
    require(len({s['p'] for s in sample}) == len(sample), 'repeated positions')
    controls = selftest(LIB)
    require(controls['positive'] >= 5 and controls['rejected'] >= 25, 'missing controls')
    work = [(s['p'], args.budget, args.mode) for s in sample]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(check, work))
    require(len(results) == len(sample), 'incomplete replay')
    if args.compare:
        timed = json.loads(args.compare.read_bytes(), object_pairs_hook=unique)
        require(len(timed) == len(results), 'timing sample size mismatch')
        for t, r in zip(timed, results):
            require(t['hint'] == -1 and t['mode'] == args.mode and t['budget'] == args.budget
                    and t['stats']['cutoff'] == r['cutoff'] and
                    all(t.get(k) == r.get(k) for k in ('p', 'status', 'b', 'd')),
                    'timing result mismatch at ' + r['p'])
    groups = {group: Counter() for group in GROUPS}
    totals, replay, distances = Counter(), Counter(), Counter()
    for r, s in zip(results, sample):
        require(r['p'] == s['p'], 'order mismatch')
        groups[s['group']][r['status']] += 1
        totals[r['status']] += 1
        if r['status'] == 'WIN':
            distances[r['d']] += 1
            replay.update({k: v for k, v in r['replay'].items() if k != 'd'})
    require(hashes == {p.name: digest(p) for p in files}, 'inputs changed during replay')
    summary = dict(version=VERSION, mode=args.mode, budget=args.budget, sample=len(sample),
                   selftest=controls, groups=groups, totals=totals, distances=distances,
                   replay=replay, compared=bool(args.compare))
    out.write_bytes(encoded(dict(summary=summary, sha256=hashes, rows=results)))
    print(json.dumps(summary, sort_keys=True))


if __name__ == '__main__':
    main()
