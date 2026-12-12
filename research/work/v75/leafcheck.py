"""Replay the frozen leaves and the shortest choice on each exact transposition."""
from collections import Counter
import multiprocessing as mp

from reach import Origin, colored, need
from mass import probe
from transfer.api import v74_template
from transfer.verify import replay


def _index(f):
    """Recover row witnesses from the roots independently of Origin.leaf."""
    seen = {}
    first = {}
    shortest = {}
    original = []
    def walk(p, i):
        k = colored(p)
        if i in seen:
            need(seen[i] == k, 'leaf input transposition')
            return
        seen[i] = k
        row = f.rows[i]
        if row[0] in (0, 5):
            need(len(row[3]) == len(row[4]) == 8, 'leaf source coverage')
            for w, child in zip(row[3], row[4]):
                walk(p + bytes((row[1], w)), child)
            return
        need(row[0] in (1,2,3), 'unknown leaf')
        original.append((i,p,False))
        first.setdefault(k,p)
        if k not in shortest or f.rows[shortest[k]][2] > row[2]:
            shortest[k] = i
    for root in f.data['roots']:
        walk(bytes(root['p']), root['id'])
    need(len(seen) == len(f.rows) and shortest == f.leaf, 'shortest leaf map changed')
    need(first == f.leaf_paths, 'first reachable leaf paths changed')
    need(len(original) == f.data['meta']['statistics']['leaves'], 'source leaf total')
    # Some shorter proofs were reached on another ordering of the same stones.
    # Check them again on the first reachable path used by the ledger.
    extra = [(i,first[colored(p)],True) for i,p,_ in original
             if shortest[colored(p)] == i and first[colored(p)] != p]
    return original, extra


def _check(f, i, p):
    row = f.rows[i]
    kind,b,d = row[:3]
    need(type(d) is int and 0<d<=35-len(p) and d%2 and len(p)%2==0 and
         len(set(p)) == len(p) and p[0] == 112 and max(p)<225, 'leaf horizon or prefix')
    if kind in (1,2):
        line = bytes(row[3]) if kind==1 else bytes([b])
        need(line and line[0]==b and (kind==1 or d==1), 'leaf first move')
        found = probe(p[:-1], [line], [p[-1]])[0]
        need(found>0 and found%2 and found<=d, 'unproved forcing leaf '+str(i))
        return Counter(vcf=int(kind==1), instant=int(kind==2), shortened=int(found<d))
    need(kind==3 and d<=9 and len(row)==6 and colored(bytes.fromhex(row[4]))==colored(p),
         'short leaf position mismatch')
    template = v74_template(f.st, row[5])
    need(template[-1][:2] == [b,d], 'short leaf action mismatch')
    covered,stats = replay(p[:-1], template, d, [p[-1]])
    need(covered == [p[-1]], 'unproved short leaf '+str(i))
    return Counter(short=1,short_nodes=stats['nodes'],short_white=stats['white'])


_source = None

def _block(group):
    counts = Counter()
    for i,p,transposed in group:
        counts.update(_check(_source,i,p))
        counts['transposed' if transposed else 'original'] += 1
    return counts


def audit(f,n):
    """Check all source rows plus all selected proofs reached by a distinct path."""
    global _source
    need(type(n) is int and n>=1, 'workers')
    original, extra = _index(f)
    counts = Counter()
    _source = f
    try:
        jobs = original + extra
        blocks = (jobs[k:k+64] for k in range(0,len(jobs),64))
        if n==1:
            for row in blocks:
                counts.update(_block(row))
        else:
            with mp.get_context('fork').Pool(n) as pool:
                for result in pool.imap_unordered(_block,blocks):
                    counts.update(result)
        need(counts['original']==len(original) and counts['transposed']==len(extra)
             and counts['short']+counts['instant']+counts['vcf']==len(jobs),'missing leaf audit')
        return dict(counts, selected=len(f.leaf))
    finally:
        _source = None


if __name__=='__main__':
    import sys
    print(audit(Origin(),int(sys.argv[1]) if len(sys.argv)>1 else 1))
