"""Independent, streaming reader for seven-v77 claims. No search or old frontier.

    python3 -B work/v77/verify77.py proof.json.gz -j 128 -o verified.json

depths[claim] includes the four opening moves. remaining[claim] starts at
Black 5. Distances are worst-case bounds for the submitted winning policy.
"""
import argparse
from collections import Counter
import gzip
import hashlib
import io
import json
import multiprocessing as mp
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'v75'), str(HERE.parent/'math_proof')]
from checklocks import guard, must
from kill.api import verify, FORMAT, _digest
from reference import ALL, FIVE, FIVE_AT, OK, bits, completions, judge

DATA = HERE/'results'
DEFAULT = DATA/'proof77.json.gz'
OUTPUT = DATA/'verified77.json'
# Frozen actual openings. A15 is 0 and O1 is 224.
ROOTS = {bytes([112, w, b]) for w, b in (
    (97, 98), (96, 126), (82, 126), (81, 127), (80, 114), (66, 98), (67, 142))}
PROFILE = 'seven-v77'


def need(ok, why):
    if not ok:
        raise ValueError(why)


def point(x):
    return chr(65+x % 15)+str(15-x//15)


def position(h):
    need(type(h) is str and 6 <= len(h) <= 70, 'bad move encoding')
    p = bytes.fromhex(h)
    need(p.hex() == h and p[0] == 112 and max(p) < 225 and len(set(p)) == len(p),
         'bad physical prefix '+h)
    return p


def key(q):
    # Equal-size halves make this injective. No D4 equivalence is assumed.
    return bytes(sorted(q[::2])+sorted(q[1::2]))


class Reader:
    """Consume one proof at a time, keeping only the decision index in memory."""
    def __init__(self, source):
        self.source = source
        self.decoder = json.JSONDecoder()
        self.buf = ''
        self.i = 0

    def more(self):
        block = self.source.read(1 << 20)
        self.buf = self.buf[self.i:]+block
        self.i = 0
        return bool(block)

    def peek(self):
        while True:
            while self.i < len(self.buf) and self.buf[self.i] in ' \t\r\n':
                self.i += 1
            if self.i < len(self.buf):
                return self.buf[self.i]
            if not self.more():
                return ''

    def take(self, c):
        need(self.peek() == c, 'expected JSON '+repr(c))
        self.i += 1

    def value(self):
        need(self.peek(), 'incomplete JSON')
        while True:
            try:
                value, self.i = self.decoder.raw_decode(self.buf, self.i)
                return value
            except json.JSONDecodeError:
                if not self.more():
                    raise

    def rows(self, meta):
        self.take('{')
        seen = set()
        while True:
            name = self.value()
            need(type(name) is str and name in ('format', 'roots', 'claims', 'proofs')
                 and name not in seen, 'duplicate or unexpected profile field')
            seen.add(name)
            self.take(':')
            if name != 'proofs':
                meta[name] = self.value()
            else:
                self.take('[')
                if self.peek() != ']':
                    while True:
                        yield self.value()
                        if self.peek() == ']':
                            break
                        self.take(',')
                self.take(']')
            if self.peek() == '}':
                break
            self.take(',')
        self.take('}')
        need(not self.peek() and len(seen) == 4, 'incomplete document or trailing data')


class HashedFile(io.FileIO):
    def __init__(self, path, digest):
        super().__init__(path, 'rb')
        self.digest = digest

    def readinto(self, buffer):
        size = super().readinto(buffer)
        if size:
            self.digest.update(memoryview(buffer)[:size])
        return size


def blocks(path, meta, digest, batch=24):
    # Hash exactly the underlying bytes used for validation in the same pass.
    with io.BufferedReader(HashedFile(path, digest)) as raw:
        stream = gzip.GzipFile(fileobj=raw, mode='rb') if raw.peek(2)[:2] == b'\x1f\x8b' else raw
        with io.TextIOWrapper(stream, encoding='utf-8') as f:
            pending = []
            for row in Reader(f).rows(meta):
                pending.append(row)
                if len(pending) == batch:
                    yield pending
                    pending = []
            if pending:
                yield pending


def near(a, b):
    dx, dy = abs(a % 15-b % 15), abs(a//15-b//15)
    return max(dx, dy) <= 3 or max(dx, dy) == 4 and min(dx, dy) in (0, 4)


ZONE = [sum(1 << x for x in range(225) if near(x, p)) for p in range(225)]


def prefix(q):
    B = W = 0
    for i, x in enumerate(q):
        if i % 2:
            W |= 1 << x
            need(not any(W & s == s for s, _ in FIVE_AT[x]), 'prior White win '+q.hex())
        else:
            need((not i or ZONE[x] & (B | W)) and judge(B, W, x)[0] == OK,
                 'illegal or terminal Black prefix '+q.hex())
            B |= 1 << x
    return B, W


def replay_batch(batch):
    # Leaf replay checks the actual prefix, all physical White replies, pass,
    # tactical cuts and the remaining global ply budget. checklocks separately
    # enforces every reachable frozen decision, including implicit endings.
    entries = []
    sources, hist, stats = Counter(), Counter(), Counter()
    for row in batch:
        need(type(row) is list and len(row) == 3 and type(row[2]) is str, 'bad proof record')
        h, t, tag = row
        p = position(h)
        sources[tag] += 1
        if t is None:
            need(len(p) >= 5 and len(p) % 2, 'invalid action '+h)
            q, b = p[:-1], p[-1]
            B, W = prefix(q)
            need(guard(q, b) and ZONE[b] & (B | W) and judge(B, W, b)[0] in (OK, FIVE),
                 'illegal or locked action '+h)
            value = 32+b
            stats['upper'] += 1
        else:
            q = p
            need(len(q) >= 4 and not len(q) % 2 and type(t) is list and t
                 and type(t[-1]) is list and len(t[-1]) >= 3, 'invalid tactic '+h)
            token = dict(format=FORMAT, p=h, b=t[-1][0], d=t[-1][1], nodes=t)
            token['sha256'] = _digest(token)
            try:
                result = verify(q, token, 19, must(q))
            except ValueError as exc:
                raise ValueError('replay failed for '+h+' '+str(exc)) from exc
            need(guard(q, t), 'locked tactic '+h)
            value = result['d']
            hist[value] += 1
            stats['leaves'] += 1
            for field in ('nodes', 'white', 'passes', 'implicit', 'forced', 'full'):
                stats[field] += result[field]
        entries.append((key(q), value))
    return entries, sources, hist, stats


def scope(meta):
    need(meta.get('format') == PROFILE and type(meta.get('roots')) is list
         and type(meta.get('claims')) is list, 'wrong profile')
    roots = [position(h) for h in meta['roots']]
    claims = [position(h) for h in meta['claims']]
    need(roots and set(roots) <= ROOTS and len(roots) == len(set(roots)),
         'duplicate or unknown opening')
    need(claims and len(claims) == len(set(claims)), 'empty or duplicate claims')
    for p in roots:
        need(guard(p[:2], p[2]), 'locked Black 3 '+p.hex())
    for q in claims:
        need(len(q) == 4 and q[:3] in roots, 'invalid White 4 claim '+q.hex())
    return roots, claims


def close(meta, table):
    """Traverse from real claims. Every memo entry has the same stones and ply."""
    roots, claims = scope(meta)
    refs = Counter()

    def solve(q, B, W):
        k = key(q)
        value = table.get(k)
        if value is None:
            raise ValueError('missing reply '+q.hex()+' ('+' '.join(map(point, q))+')')
        if value < 0:
            refs['transpositions'] += 1
            return -value
        if value >= 32:
            d = expand(q, B, W, value-32)
            refs['upper'] += 1
        else:
            d = value
            refs['leaves'] += 1
        need(0 < d <= 35-len(q) and d % 2, 'global ply bound '+q.hex())
        table[k] = -d
        return d

    def expand(q, B, W, b):
        need(guard(q, b) and ZONE[b] & (B | W), 'illegal or locked Black move '+q.hex())
        status = judge(B, W, b)[0]
        if status == FIVE:
            return 1
        a = q+bytes([b])
        need(status == OK and len(a) <= 33, 'nonwinning Black move '+a.hex())
        T = B | (1 << b)
        need(not completions(W, T, False), 'White can win immediately '+a.hex())
        ends = completions(T, W)
        worst = 0
        for w in bits(ALL & ~(T | W)):
            refs['white'] += 1
            nxt = a+bytes([w])
            V = W | (1 << w)
            avail = ends & ~(1 << w)
            if avail:
                lock = must(nxt)
                if lock >= 0:
                    avail &= 1 << lock
            if avail:
                # The White move did not block this exact-five endpoint.
                # At a frozen board choose only its prescribed finish.
                end = (avail & -avail).bit_length()-1
                need(judge(T, V, end)[0] == FIVE, 'false implicit win '+nxt.hex())
                d = 1
                refs['implicit'] += 1
            else:
                d = solve(nxt, T, V)
            worst = max(worst, d)
        need(worst, 'empty White node')
        return 2+worst

    remaining, depths = {}, {}
    counts = Counter()
    for q in claims:
        B, W = prefix(q)
        d = solve(q, B, W)
        remaining[q.hex()] = d
        depths[q.hex()] = len(q)+d
        counts[q[:3]] += 1
    by_root = {point(p[1]): dict(prefix=p.hex(), proved=counts[p], missing=222-counts[p],
                                 complete=counts[p] == 222) for p in roots}
    return dict(roots=by_root, claims=len(claims), remaining=remaining, depths=depths,
                absolute_bound=max(depths.values()), complete=len(claims) == 7*222,
                reachable=dict(refs), unused=len(table)-refs['upper']-refs['leaves'])


def audit(n, path=DEFAULT, save=True, *, output=OUTPUT, strict=False):
    need(type(n) is int and n > 0, 'positive worker count required')
    start = time.monotonic()
    path = Path(path)
    meta, table = {}, {}
    sources, hist, stats = Counter(), Counter(), Counter()

    def consume(results):
        done = 0
        for entries, tags, distances, totals in results:
            for k, v in entries:
                need(k not in table, 'duplicate same-colour decision '+k.hex())
                table[k] = v
            sources.update(tags)
            hist.update(distances)
            stats.update(totals)
            if len(table) >= done+25000:
                done = len(table)
                print('verified', done, round(time.monotonic()-start, 1), file=sys.stderr, flush=True)

    digest = hashlib.sha256()
    jobs = blocks(path, meta, digest)
    if n == 1:
        consume(map(replay_batch, jobs))
    else:
        with mp.get_context('fork').Pool(n) as pool:
            consume(pool.imap_unordered(replay_batch, jobs))
    result = close(meta, table)
    need(not strict or not result['unused'], 'unreachable proof records')
    result.update(format=PROFILE, sha256=digest.hexdigest(), decisions=len(table),
                  tactical=dict(stats), sources=dict(sources), hist=dict(hist),
                  seconds=round(time.monotonic()-start, 3))
    if save:
        output = Path(output)
        need(output.resolve() != path.resolve(), 'report must differ from proof')
        output.parent.mkdir(parents=True, exist_ok=True)
        tmp = output.with_name(output.name+'.part')
        tmp.write_text(json.dumps(result, sort_keys=True, indent=2)+'\n')
        tmp.replace(output)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path, nargs='?', default=DEFAULT)
    parser.add_argument('-j', '--jobs', type=int, default=4)
    parser.add_argument('-o', '--output', type=Path, default=OUTPUT)
    parser.add_argument('--strict', action='store_true', help='reject unused extra decisions')
    args = parser.parse_args()
    report = audit(args.jobs, args.path, output=args.output, strict=args.strict)
    print(json.dumps(dict(claims=report['claims'], complete=report['complete'],
                          absolute_bound=report['absolute_bound'], unused=report['unused'],
                          seconds=report['seconds'], output=str(args.output))))
