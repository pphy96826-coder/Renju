"""Standalone fast tactical replay with verify77's physical opening traversal."""
from array import array
from collections import Counter, OrderedDict
from functools import lru_cache
from pathlib import Path
import argparse
import ctypes as C
import hashlib
import json
import multiprocessing as mp
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import verify77 as reader
from checklocks import guard
if __package__:
    from .index import bind, Decisions
else:
    from index import bind, Decisions

COUNTERS = ('nodes', 'white', 'passes', 'implicit', 'forced', 'full',
            'physical_trials', 'grouped', 'foul_rechecks', 'reserved')


@lru_cache(1)
def library():
    mod = C.CDLL(str(HERE/'replay78.so'))
    mod.replay78.argtypes = [C.c_char_p, C.c_int, C.POINTER(C.c_int), C.c_int,
                             C.POINTER(C.c_uint64)]
    mod.replay78.restype = C.c_int
    bind(mod)
    return mod


def encode(t):
    if type(t) is not list or not t:
        raise ValueError('expected compact rows')
    a = array('i')
    for r in t:
        if type(r) is not list or not 3 <= len(r) <= 454 or any(type(x) is not int for x in r):
            raise ValueError('bad compact row')
        a.append(len(r))
        a.extend(r)
    if len(a) >= 2**31 or a.itemsize != C.sizeof(C.c_int):
        raise ValueError('bad compact size')
    return a


def _replay(q, t, a):
    if type(q) is not bytes or not 2 <= len(q) <= 34:
        raise ValueError('bad prefix')
    counters = (C.c_uint64*10)()
    if not library().replay78(q, len(q), (C.c_int*len(a)).from_buffer(a), len(a), counters):
        raise ValueError('tactical rejection '+q.hex())
    if not guard(q, t):
        raise ValueError('lock conflict '+q.hex())
    return tuple(counters)


def replay(q, t):
    """Check compact v75 rows and all physical locks on the actual prefix."""
    return dict(zip(COUNTERS, _replay(q, t, encode(t))))


class Session:
    """Optional in-memory reuse across overlapping proof volumes.

    Keys compare exact colour sets AND every policy integer. Historical legality
    is rechecked on an alternative path. No on-disk acceptance receipts.
    """
    def __init__(self, capacity=8192):
        self.cache = OrderedDict()
        self.capacity = capacity
        self.hits = 0

    def replay(self, q, t):
        a = encode(t)
        if type(q) is not bytes or not 2 <= len(q) <= 34 or len(q) % 2 or q[0] != 112 or max(q) >= 225 or len(set(q)) != len(q):
            raise ValueError('bad prefix')
        k = reader.key(q), a.tobytes()
        prior = self.cache.get(k)
        if prior is None:
            values = _replay(q, t, a)
            if self.capacity:
                self.cache[k] = q, values
                if len(self.cache) > self.capacity:
                    self.cache.popitem(last=False)
        else:
            p, values = prior
            if p != q:
                reader.prefix(q)
            self.hits += 1
            self.cache.move_to_end(k)
        return dict(zip(COUNTERS, values))


def worker(batch):
    result = bytearray()
    sources, hist = Counter(), Counter()
    stats = [0]*10
    for row in batch:
        if type(row) is not list or len(row) != 3 or type(row[2]) is not str:
            raise ValueError('bad decision')
        h, t, tag = row
        sources[tag] += 1
        if t is None:
            reader.replay_batch([row])
            a = bytes.fromhex(h)
            result.extend((len(a)-1,a[-1]+24))
            result.extend(a[:-1])
        else:
            q = reader.position(h)
            counts = _replay(q, t, encode(t))
            d = t[-1][1]
            result.extend((len(q),d))
            result.extend(q)
            hist[d] += 1
            for j in range(9):
                stats[j] += counts[j]
    return bytes(result), sources, hist, stats


def audit(n, path, output=None, strict=True, batch=96):
    reader.need(type(n) is int and n > 0, 'worker count')
    library()
    meta = {}
    digest = hashlib.sha256()
    path = Path(path)
    started = time.monotonic()
    sources, hist, stats = Counter(), Counter(), Counter()
    jobs = reader.blocks(path, meta, digest, batch=batch)

    def ingest(results, table):
        progress = done = 0
        for entries, tags, ds, counters in results:
            table.add(entries)
            sources.update(tags)
            hist.update(ds)
            stats.update(dict(zip(COUNTERS, counters)))
            done += sum(tags.values())
            if done >= progress+200000:
                progress = done
                print('replayed', done, round(time.monotonic()-started, 2), file=sys.stderr, flush=True)

    with Decisions(library(),reader) as table:
        if n == 1:
            ingest(map(worker, jobs), table)
        else:
            with mp.get_context('fork').Pool(n) as pool:
                ingest(pool.imap_unordered(worker, jobs), table)
        checked = time.monotonic()
        report = table.close(meta)
    reader.need(not strict or not report['unused'], 'unreachable decisions')
    stats['leaves'] = sum(hist.values())
    stats['upper'] = report['decisions']-stats['leaves']
    grouped = {k:stats.pop(k) for k in COUNTERS[6:9]}
    stats.pop('reserved', None)
    reader.need(stats['nodes'] == grouped['physical_trials'] + grouped['grouped'], 'bad node accounting')
    report.update(format=reader.PROFILE, sha256=digest.hexdigest(),
                  tactical=dict(stats), sources=dict(sources), hist=dict(hist), grouping=grouped,
                  replay_seconds=round(checked-started, 4),
                  traversal_seconds=round(time.monotonic()-checked, 4),
                  seconds=round(time.monotonic()-started, 4))
    if output is not None:
        output = Path(output)
        reader.need(output.resolve() != path.resolve(), 'report cannot overwrite proof')
        output.parent.mkdir(parents=True, exist_ok=True)
        tmp = output.with_name(output.name+'.part')
        tmp.write_text(json.dumps(report, sort_keys=True, indent=2)+'\n')
        tmp.replace(output)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('-o', '--output', type=Path)
    parser.add_argument('-j', '--jobs', type=int, default=4)
    parser.add_argument('--allow-unused', action='store_true')
    args = parser.parse_args()
    report = audit(args.jobs, args.path, args.output, strict=not args.allow_unused)
    print(json.dumps({k:v for k,v in report.items() if k not in ('depths','remaining','sources','roots')}, sort_keys=True))
