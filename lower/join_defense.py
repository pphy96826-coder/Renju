"""Fold complete odd and even defense fragments into a checked even parent.

Each child must have exactly the requested history through the next Black
move. A verified child at a different horizon is never silently extended.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
import argparse
import gzip
import json
import tempfile
from join33 import read_partial
from share_moves import key, transfer

from defense import Replay, atomic, cell, digest, encode, header, need, parsed
from harvest import legal
from reference import bits, completions
from split import Assembly


def index(directories, t):
    by_prefix = {}
    for directory in directories:
        for line in (directory / 'trials.jsonl').read_text().splitlines():
            r = json.loads(line)
            if r['result'] != 'SAFE' or r['through'] != t or not r.get('verified_nodes'):
                continue
            q = parsed(r['head'])
            if len(q) % 2:
                q += parsed(r['reply'])
            need(len(q) % 2 == 0 and len(q) >= 4, 'missing White reply')
            sha = r['sha256']
            need(len(sha) == 64 and set(sha) <= set('0123456789abcdef'), 'invalid source digest')
            file = directory / 'proofs' / (sha + '.bin.gz')
            need(file.is_file(), 'source file unavailable ' + str(file))
            current = by_prefix.get(q[:-1])
            if current is None or current[0] > r['verified_nodes']:
                by_prefix[q[:-1]] = r['verified_nodes'], q, file, sha
    return by_prefix


def child(item, t):
    _, q, path, sha = item
    data = gzip.decompress(path.read_bytes())
    need(digest(data) == sha, 'changed child proof')
    version, end, actual, _ = header(data)
    need(version == b'H35c' and end == t and actual == q, 'wrong child prefix or horizon')
    return data


def plan(q, t):
    need(len(q) % 2 == 0 and legal(q) and t % 2 and 2 <= len(q) <= t-7,
         'expected nonterminal White position with at least four Black turns')
    b, w = [sum(1 << p for p in q[j::2]) for j in (0, 1)]
    need(not completions(b, w), 'Black can win immediately')
    forced = list(bits(completions(w, b, False)))
    moves = [p for p in range(225) if p not in q] if not forced else (
        forced if len(forced) == 1 else [])
    first = ('H35p %d %d ' % (t, len(q)) + ' '.join(map(str, q)) + '\n').encode()
    return first + bytes([len(moves), *moves]) + (b'' if forced else b'\xff')


def folds_from(parts, end):
    saved={}
    for root in parts:
        for row in map(json.loads,open(root/'roots.jsonl')):
            if row.get('through')==end and row.get('partial'):
                q=parsed(row['head'])
                size=len(row['failures'])
                if q not in saved or saved[q][0]>size:
                    saved[q]=(size,root/'partial'/row['partial'])
    return saved


def fold(q, t, sources, checker, proofs, saved=None, symmetric=None):
    assembly = Assembly(q, t)
    try:
        if saved and q in saved:
            assembly.spool=tempfile.SpooledTemporaryFile(max_size=assembly.threshold)
            required=read_partial(saved[q][1],assembly)
        else:
            required=list(assembly.init(plan(q,t)))
        pending=[]
        for b in required:
            h=q+(b,)
            entry=sources.get(h)
            if entry is None and symmetric:
                entry=symmetric.get(key(h,t))
            if entry is None:
                pending.append(cell(b))
                continue
            assembly.append(b,transfer(child(entry,t),h,t))
        if pending:
            return dict(head=encode(q), through=t, result='INCOMPLETE',
                        pending=pending, required=len(required))
        return assembly.finalize(checker, proofs)
    finally:
        assembly.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('targets', type=Path)
    p.add_argument('through', type=int, choices=(29, 31, 33))
    p.add_argument('out', type=Path)
    p.add_argument('sources', type=Path, nargs='+')
    p.add_argument('--partials',type=Path,nargs='+',default=[])
    args = p.parse_args()
    qs = [parsed(s) for s in args.targets.read_text().splitlines() if s.strip()]
    need(qs and len(set(qs)) == len(qs), 'empty or duplicate target')
    sources = index(args.sources, args.through)
    symmetric={key(q,args.through):item for q,item in sources.items()}
    saved=folds_from(args.partials,args.through)
    args.out.mkdir(exist_ok=False, parents=True)
    results = []
    with Replay() as checker:
        for q in qs:
            result = fold(q, args.through, sources, checker, args.out / 'proofs', saved, symmetric)
            results.append(result)
            atomic(args.out / 'trials.jsonl',
                   ''.join(json.dumps(x) + '\n' for x in results).encode())
            print(result['result'], encode(q), result.get('verified_nodes', 0),
                  'pending', len(result.get('pending', [])), flush=True)
    atomic(args.out/'missing.txt',''.join(r['head']+' '+b+'\n' for r in results for b in r.get('pending',[])).encode())
    atomic(args.out / 'summary.json', json.dumps(dict(
        targets=len(qs), safe=sum(r['result'] == 'SAFE' for r in results))).encode())


if __name__ == '__main__':
    main()
