#!/usr/bin/env python3
"""Verify one physical White-2/Black-3 opening without loading any source strategy."""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import multiprocessing as mp
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from fastverify78.run import Decisions, library, worker, reader
from checklocks import guard, must

PROFILE = 'white2-transfer-v78'
need = reader.need
point = reader.point


class Scope:
    HERE = reader.HERE
    point = staticmethod(point)
    must = staticmethod(must)

    @staticmethod
    def scope(meta):
        need(meta.get('format') == PROFILE and type(meta.get('roots')) is list
             and len(meta['roots']) == 1 and type(meta.get('claims')) is list and meta['claims'],
             'expected nonempty claims for one physical opening')
        root = reader.position(meta['roots'][0])
        need(len(root) == 3 and guard(root[:2],root[2]), 'invalid or locked Black 3')
        reader.prefix(root)
        claims = [reader.position(h) for h in meta['claims']]
        need(len(set(claims)) == len(claims) and all(len(q)==4 and q[:3]==root for q in claims),
             'wrong opening or duplicate claim')
        return [root], claims


def audit(path, jobs=1):
    path = Path(path)
    need(type(jobs) is int and jobs>0,'worker count')
    start = time.monotonic()
    meta, digest = {}, hashlib.sha256()
    library()
    stream = reader.blocks(path,meta,digest,batch=48)
    summary = Counter()

    def ingest(table, results):
        for buf, tags, hist, counters in results:
            table.add(buf)
            summary.update(leaves=sum(hist.values()),nodes=counters[0],white=counters[1],
                           passes=counters[2],implicit=counters[3])

    with Decisions(library(),Scope) as table:
        if jobs == 1:
            ingest(table,map(worker,stream))
        else:
            with mp.get_context('fork').Pool(jobs) as pool:
                ingest(table,pool.imap_unordered(worker,stream))
        result = table.close(meta)
    need(not result['unused'], 'unreachable extra decision')
    result.update(format=PROFILE,sha256=digest.hexdigest(),tactical=dict(summary),
                  complete=result['claims']==222,seconds=round(time.monotonic()-start,4))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('proof',type=Path)
    parser.add_argument('-j',type=int,default=1)
    parser.add_argument('-o',type=Path)
    args = parser.parse_args()
    report = audit(args.proof,args.j)
    if args.o:
        need(args.o.resolve()!=args.proof.resolve(), 'report and proof must differ')
        args.o.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print(json.dumps(report,sort_keys=True))
