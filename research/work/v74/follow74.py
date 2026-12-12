"""Follow an existing v74 producer for a bounded time. This program never starts it.

    python3 -B work/v74/follow74.py --interval 60 --max-seconds 3600 -- COMMAND [ARG ...]

COMMAND runs directly, with no shell, in the project root. Write a gzip tarball
to stdout, or use a literal {archive} in an argument for file delivery. The
environment exports FOLLOW74_ARCHIVE, FOLLOW74_STATUS and FOLLOW74_STATUS_SHA256
(the SHA-256 of the current local status.json bytes). Log diagnostics to stderr.
Exit 0 for a live snapshot, 3 for the last snapshot of a stopped producer, or
4 if still running with no changes and no archive. Other exits are retried.
The tar root contains status.json, ranks.json, claims/ and optional markers/.
Use --once for a single successful poll. No external scheduler is installed.
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'work/bundle60/v74'
TEMP = ROOT / 'tmp'
PENDING = TEMP / '.follow74.pending'
OUTPUT = ROOT / 'outputs'
FILES = ('Viewer-v74.json','Tree-v74.html','Renju-v74.json','Renju-v74.zip','Renju-v74.md')
BASE = 'a5d42a269b178f428ba4f95edef40e6efde9761c3d0fc19227f29689c798971a'
PROFILE = '7c560c3fa315acc30e0acdc222796355a3c9ccfe13df10d880b9bcae8f208bfb'
MAX_BYTES = 512 << 20


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':')).encode()


def unique(items):
    result = dict(items)
    need(len(result) == len(items), 'duplicate JSON key')
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def unpack(archive, stage):
    """Whitelist ordinary files and read through the gzip trailer, including CRC."""
    need(not archive.is_symlink() and archive.is_file() and 0 < archive.stat().st_size <= MAX_BYTES,
         'missing or oversized archive')
    stage.mkdir()
    seen = set()
    with tempfile.TemporaryFile(dir=stage.parent) as raw, gzip.open(archive, 'rb') as src:
        while block := src.read(1 << 20):
            need(raw.tell() + len(block) <= MAX_BYTES, 'archive expands beyond limit')
            raw.write(block)
        raw.seek(0)
        with tarfile.open(fileobj=raw, mode='r:') as tar:
            for member in tar:
                name = member.name.removeprefix('./')
                if member.isdir() and name in ('.', '', 'claims', 'markers'):
                    continue
                need(member.isreg() and not member.sparse and member.size > 0 and
                     (name in ('ranks.json', 'status.json') or
                      re.fullmatch(r'(?:claims|markers)/(?:[0-9a-f]{4}){1,17}\.json', name)),
                     'unexpected tar member')
                need(name not in seen and len(seen) < 4096, 'duplicate or excessive tar entries')
                seen.add(name)
                dest = stage / name
                dest.parent.mkdir(exist_ok=True)
                with tar.extractfile(member) as src, dest.open('xb') as dst:
                    shutil.copyfileobj(src, dst)
                need(dest.stat().st_size == member.size, 'short tar member')
    need({'status.json','ranks.json'} <= seen, 'incomplete archive')


def position(h, odd=False):
    p = bytes.fromhex(h)
    need(p.hex() == h and 2 <= len(p) <= 34 and len(p) % 2 == int(odd) and
         p[0] == 112 and p[1] in (97,96,82,81,64,80,66,67) and max(p) < 225 and
         len(set(p)) == len(p), 'invalid move sequence')
    return p


def board(p):
    return bytes(sorted(p[::2])) + b'\xff' + bytes(sorted(p[1::2]))


def key(p):
    return p[:2], board(p)


def order(a, ws):
    need(len(a) <= 33 and isinstance(ws, list) and len(ws) == len(set(ws)) == 8 and
         all(type(w) is int and 0 <= w < 225 and w not in a for w in ws), 'invalid White ranking')
    return bytes(ws)


def manifest(folder):
    need(all(not (folder / item).is_symlink() for item in ('status.json','ranks.json')),
         'linked manifest')
    row = read(folder / 'status.json')
    need(row['base'] == BASE and row['profile'] == PROFILE, 'different base or profile')
    need(sha((folder / 'ranks.json').read_bytes()) == row['sha'], 'rank digest mismatch')
    claims = row['claims']
    need(isinstance(claims, dict) and len({key(position(h)) for h in claims}) == len(claims)
         and all(re.fullmatch('[0-9a-f]{64}', d) for d in claims.values()), 'bad claim manifest')
    for sub in ('claims','markers'):
        directory = folder / sub
        need(not directory.is_symlink(), 'linked proof folder')
        files = list(directory.glob('*.json'))
        names = {p.stem for p in files}
        need(all(p.is_file() and not p.is_symlink() for p in files) and
             (names == claims.keys() if sub == 'claims' else names <= claims.keys()), 'wrong ' + sub + ' roster')
    return row


def ranks(folder, row):
    table = {}
    for h, ws in read(folder / 'ranks.json'):
        a = position(h, odd=True)
        k = key(a)
        need(k not in table, 'duplicate ranked board')
        table[k] = order(a, ws)
    source = row['source']
    need(all(type(n) is int and n >= 0 for n in source.values()) and
         len(table) + source.get('base', 0) == row['orders'] == sum(source.values()), 'rank count mismatch')
    return table


def validate_graph(folder, h, digest, table):
    """Authenticate the DAG before installation. publish.sh also replays the rules."""
    p = position(h)
    claim = read(folder / 'claims' / (h + '.json'))
    graph = claim['graph']
    nodes = graph['nodes']
    need(bytes(graph['path']) == p and claim['nodes'] == len(nodes) and claim['digest'] == digest,
         'claim header mismatch ' + h)
    seen = {}
    hashes = {}

    def visit(q, i):
        need(type(i) is int and 0 <= i < len(nodes) and len(q) <= 34, 'invalid child')
        raw = board(q)
        if i in seen:
            need(seen[i] == raw and i in hashes, 'wrong transposition or cycle')
            return hashes[i]
        seen[i] = raw
        node = payload = nodes[i]
        if 'white' in node:
            b = node['black']
            need(type(b) is int and 0 <= b < 225 and b not in q, 'bad Black move')
            a = q + bytes([b])
            ws = order(a, node['order'])
            need(set(node) == {'black','order','white'} and set(node['white']) == set(map(str, ws)) and
                 table.get(key(a), ws) == ws, 'inconsistent ranking')
            children = {str(w): visit(a + bytes([w]), node['white'][str(w)]) for w in ws}
            payload = dict(black=b, order=list(ws), children=children)
        else:
            need(set(node) == {'vcf'} or (set(node) == {'black','terminal'} and node['terminal'] == 'B five'),
                 'unknown leaf')
        hashes[i] = sha(bytes.fromhex(PROFILE) + hashlib.sha256(raw).digest() + encode(payload))
        return hashes[i]

    need(visit(p, 0) == digest and len(seen) == len(nodes), 'proof digest mismatch ' + h)
    markers = folder / 'markers' / (h + '.json')
    if markers.is_file():
        entries = read(markers)
        need(isinstance(entries, list), 'invalid marker list')
        for marker in entries:
            token = marker['token']
            q = position(marker['reached'])
            need(q.startswith(p) and key(q) == key(position(token['p'])), 'marker board mismatch')
            i = 0
            for j in range(len(p), len(q), 2):
                node = nodes[i]
                need(node['black'] == q[j], 'marker route mismatch')
                i = node['white'][str(q[j + 1])]
            node = nodes[i]
            need(token['b'] == (node['black'] if 'black' in node else node['vcf'][0]) and
                 0 < token['d'] <= min(9, 35 - len(q)) and re.fullmatch('[0-9a-f]{64}', token['digest']),
                 'marker leaf mismatch')


def compare(stage, old):
    new = manifest(stage)
    need(old['claims'].items() <= new['claims'].items(), 'signed claim removed or changed')
    for h in old['claims']:
        for sub in ('claims','markers'):
            name = Path(sub) / (h + '.json')
            before, after = DATA / name, stage / name
            need(before.exists() == after.exists() and
                 (not before.exists() or before.read_bytes() == after.read_bytes()),
                 'immutable file changed ' + str(name))
    additions = sorted(new['claims'].keys() - old['claims'].keys())
    if not additions:
        need(new == old, 'manifest changed without a new claim')
        return []
    table = ranks(stage, new)
    need(ranks(DATA, old).items() <= table.items(), 'a frozen reply changed')
    for h in additions:
        validate_graph(stage, h, new['claims'][h], table)
    return additions


def published(row, required=False):
    """A zero frontier is conclusive only with concordant reports for this status."""
    try:
        summary = read(ROOT / 'work/review74/fast/summary.json')
        after = summary['after']
        if not required and after['frontier']:
            return False
        meta = read(OUTPUT / 'Viewer-v74.json')
        note = read(OUTPUT / 'Renju-v74.json')
        counts = after['closed_openings'], after['white4'], after['frontier']
        need(summary['input']['status_sha'] == sha(encode(row)) and
             summary['input']['ranks_sha'] == row['sha'] and
             counts == (meta['meta']['solved2'],meta['meta']['solved4'],meta['meta']['pending']) ==
             (note['openings'],note['routes'],note['pending']) and
             sha((OUTPUT / 'Tree-v74.html').read_bytes()) == note['html'] == meta['html'] and
             sha((OUTPUT / 'Renju-v74.zip').read_bytes()) == note['sha256'], 'unmatched publication')
        need(counts[2] or (counts == (8,64,0) and after['open'] == 0), 'incomplete closure')
        return not counts[2]
    except (OSError, KeyError, TypeError, ValueError):
        if required:
            raise
        return False


def atomic_copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
        name = Path(tmp.name)
        try:
            os.fchmod(tmp.fileno(), (dest if dest.exists() else src).stat().st_mode & 0o777)
            with src.open('rb') as source:
                shutil.copyfileobj(source, tmp)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.replace(name, dest)
        finally:
            name.unlink(missing_ok=True)


def prepare(stage, old, additions, stopped):
    """A pending directory survives interruption between individual file renames."""
    backup = stage / 'previous'
    backup.mkdir()
    for item in ('status.json','ranks.json'):
        shutil.copyfile(DATA / item, backup / item)
    need(read(backup/'status.json') == old and sha((backup/'ranks.json').read_bytes()) == old['sha'],
         'local manifest moved during transfer')
    for item in FILES:
        if (OUTPUT / item).is_file():
            shutil.copyfile(OUTPUT / item, backup / item)
    (stage / 'transaction.json').write_bytes(encode(dict(added=additions, stopped=stopped)))
    stage.rename(PENDING)


def restore():
    previous = PENDING / 'previous'
    old, new = read(previous/'status.json'), read(PENDING/'status.json')
    tx = read(PENDING / 'transaction.json')
    need(read(DATA / 'status.json') in (old, new), 'concurrent manifest change')
    need(sha((DATA / 'ranks.json').read_bytes()) in (old['sha'],new['sha']), 'concurrent rank change')
    for h in tx['added']:
        position(h)
        need(h not in old['claims'] and h in new['claims'], 'bad recovery journal')
        for sub in ('claims','markers'):
            name = Path(sub) / (h + '.json')
            dest = DATA / name
            if dest.exists():
                need(dest.read_bytes() == (PENDING / name).read_bytes(), 'foreign data in recovery')
                dest.unlink()
    for item in ('ranks.json','status.json'):
        atomic_copy(previous / item, DATA / item)
    for item in FILES:
        if (previous / item).is_file():
            atomic_copy(previous / item, OUTPUT / item)
        else:
            (OUTPUT / item).unlink(missing_ok=True)
    return old, tx


def run(argv, limit, *, env=None, stdout=None):
    if limit <= 0:
        raise TimeoutError('deadline reached')
    proc = subprocess.Popen(argv, cwd=ROOT, start_new_session=True, env=env, stdout=stdout)
    try:
        code = proc.wait(timeout=limit)
        if env is None and code:
            # The publisher starts review in the background before running the fold.
            # Its shell can fail before waiting for the review process.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        return code
    except BaseException:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()
        raise


def install(deadline, timeout, fresh=False):
    if fresh:
        tx = read(PENDING / 'transaction.json')
    else:
        old, tx = restore()
        need(compare(PENDING, old) == tx['added'], 'pending snapshot changed')
    try:
        for h in tx['added']:
            for sub in ('claims','markers'):
                name = Path(sub) / (h + '.json')
                if (PENDING / name).is_file():
                    atomic_copy(PENDING / name, DATA / name)
        for item in ('ranks.json','status.json'):
            atomic_copy(PENDING / item, DATA / item)
        row = manifest(DATA)
        need(row == read(PENDING / 'status.json'), 'snapshot moved')
        code = run(['bash','work/v74/publish.sh'], min(timeout, deadline-time.monotonic()))
        need(code == 0, 'publish.sh failed with exit ' + str(code))
        complete = published(row, required=True)
        need(manifest(DATA) == row, 'status changed during publication')
    except BaseException:
        restore()
        raise
    with tempfile.TemporaryDirectory(dir=TEMP) as trash:
        PENDING.rename(Path(trash) / 'done')
    print('PUBLISHED', len(row['claims']), 'added', len(tx['added']), flush=True)
    return complete or tx['stopped']


def poll(args, deadline):
    if PENDING.exists():
        return install(deadline, args.publish_timeout)
    old = manifest(DATA)
    if published(old):
        return True
    with tempfile.TemporaryDirectory(dir=TEMP) as tmp:
        archive, stage = Path(tmp) / 'snapshot.tar.gz', Path(tmp) / 'stage'
        env = dict(os.environ, FOLLOW74_ARCHIVE=str(archive), FOLLOW74_STATUS=str(DATA / 'status.json'),
                   FOLLOW74_STATUS_SHA256=sha((DATA / 'status.json').read_bytes()))
        cmd = [a.replace('{archive}', str(archive)) for a in args.command]
        if cmd == args.command:
            with archive.open('wb') as stream:
                code = run(cmd, min(args.fetch_timeout, deadline-time.monotonic()), env=env, stdout=stream)
        else:
            code = run(cmd, min(args.fetch_timeout, deadline-time.monotonic()), env=env)
        if code == 4:
            need(not archive.exists() or not archive.stat().st_size, 'unexpected archive on exit 4')
            return False
        need(code in (0,3), 'transport failed with exit ' + str(code))
        unpack(archive, stage)
        additions = compare(stage, old)
        need(manifest(DATA) == old, 'local snapshot changed')
        if not additions:
            return code == 3
        prepare(stage, old, additions, code == 3)
    return install(deadline, args.publish_timeout, fresh=True)


def follow(args):
    deadline = time.monotonic() + args.max_seconds
    failures = 0
    while time.monotonic() < deadline:
        try:
            finished = poll(args, deadline)
            if finished or args.once:
                print('FINISHED' if finished else 'ONCE', flush=True)
                return 0
            failures = 0
            delay = args.interval
        except Exception as error:
            if time.monotonic() >= deadline:
                break
            failures += 1
            print('RETRY' if failures <= args.retries else 'FAILED', failures, type(error).__name__,
                  str(error)[:200] if not isinstance(error, subprocess.TimeoutExpired) else 'command timed out',
                  file=sys.stderr, flush=True)
            if failures > args.retries:
                return 1
            delay = args.retry_delay
        time.sleep(max(0, min(delay, deadline-time.monotonic())))
    print('TIME LIMIT', flush=True)
    return 124


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name, default in [('interval',60),('max-seconds',3600),('fetch-timeout',120),
                          ('publish-timeout',600),('retry-delay',10)]:
        parser.add_argument('--'+name, type=float, default=default)
    parser.add_argument('--retries', type=int, default=3)
    parser.add_argument('--once', action='store_true')
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.command[:1] == ['--']:
        args.command = args.command[1:]
    for key, value in vars(args).items():
        if type(value) is float and not (math.isfinite(value) and value > 0):
            parser.error('expected a finite positive ' + key)
    if not args.command or args.retries < 0:
        parser.error('a transport command and non-negative retry count are required')
    def terminate(signum, frame):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, terminate)
    TEMP.mkdir(exist_ok=True)
    with (TEMP / 'follow74.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error('another v74 follower is running')
        return follow(args)


if __name__ == '__main__':
    sys.exit(main())
