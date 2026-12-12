"""Check v75 proof policies against the frozen 18 Black decisions.

Run with python3 -B pincheck.py, or call audit(f) with an existing Origin.
This complements tactical replay: the question here is whether a *reachable*
Black decision contradicts a lock, including one hidden by a forcing cut.
No imports from the search, transfer or controller implementations.
"""
import hashlib
import json
from collections import Counter

from reach import (ALL, FIVE, HERE, OUT, SOURCE, Origin, bits, cells, judge,
                   mask, need, read, seq)
from reference import completions


PIN_DIGEST = '9aafb5be820acfbb62cf08782a9a2feb6c528bbdfc37e983c8893fa92a08f64e'


def locks():
    raw = read(HERE / 'pins.json')
    encoded = json.dumps(raw, sort_keys=True, separators=(',', ':')).encode()
    need(len(raw) == 18 and hashlib.sha256(encoded).hexdigest() == PIN_DIGEST,
         'different frozen decisions')
    return {tuple(map(mask, bytes.fromhex(k).split(b'\xff'))): b
            for k, b in raw.items()}


def evidence(name):
    doc = read(OUT / (name + '.json.gz'))
    need(doc['source'] == SOURCE, 'wrong source for ' + name)
    return doc


def board(p):
    return mask(p[::2]), mask(p[1::2])


class Inspector:
    def __init__(self, pins):
        self.pins = pins
        self.seen = set()
        self.hits = Counter()
        self.implicit = Counter()
        self.checked = Counter()
        self.candidates = Counter()

    def possible(self, B, W):
        # No captures. A final locked board U,V must contain both current
        # colours separately. The next real White move must be in V minus W.
        # A virtual pass leaves excess Black stones at all later Black turns,
        # so cannot reach any of the equal-count locks.
        white = 0
        for U, V in self.pins:
            if not (B & ~U or W & ~V):
                white |= V & ~W
        return white

    def decision(self, B, W, b, origin, implicit=False):
        expected = self.pins.get((B, W))
        if expected is None:
            return
        if b != expected:
            raise ValueError(
                f'lock conflict in {origin}: Black [{seq(bits(B))}], '
                f'White [{seq(bits(W))}], required {cells(expected)}, '
                f'got {cells(b) if b is not None else "no immediate finish"}')
        self.seen.add((B, W))
        self.hits[origin] += 1
        if implicit:
            self.implicit[origin] += 1

    def walk(self, B, W, rows, i, origin):
        # rows=None means i is a vector of VCF attacks. For these the block
        # and fork have to be derived on the *actual* board after rebinding.
        if rows is None:
            b = i[0]
        else:
            row = rows[i]
            b, _, force = row[:3]
        self.decision(B, W, b, origin)
        T = B | (1 << b)
        targets = self.possible(T, W)
        if not targets:
            return
        if rows is None:
            if judge(B, W, b)[0] == FIVE:
                return
            ends = completions(T, W)
            need(ends, 'nonforcing VCF in ' + origin)
            force = -1 if ends & (ends - 1) else ends.bit_length() - 1
        elif force == -2:
            need(judge(B, W, b)[0] == FIVE, 'false terminal in ' + origin)
            return
        elif force == -3:
            children = dict(zip(row[4::2], row[5::2]))
        for w in bits(targets):
            V = W | (1 << w)
            if force == -3:
                self.walk(T, V, rows, children.get(w, row[3]), origin)
            elif force == w:
                self.walk(T, V, rows, i[1:] if rows is None else row[3], origin)
            else:
                # This reply is discharged by a one-ply finish. A lock can
                # only be met by actually finishing with the required move.
                b2 = self.pins.get((T, V))
                if b2 is None:
                    continue
                ok = judge(T, V, b2)[0] == FIVE
                if force >= 0:
                    ok = ok and b2 == force
                elif rows is not None and len(row) > 3:
                    ok = ok and b2 in row[3:]
                self.decision(T, V, b2 if ok else None, origin, implicit=True)

    def edges(self, parent, moves, rows, i, origin):
        self.checked[origin] += moves.bit_count()
        if parent is None:
            return
        B, W, possible = parent
        for w in bits(possible & moves):
            self.candidates[origin] += 1
            self.walk(B, W | (1 << w), rows, i, origin)

    def original(self, f, parents):
        # Check each explicit decision, even if its chosen move would take
        # the resulting board outside all locks. Test all original leaves,
        # including alternate witnesses for the same coloured board.
        for k, options in f.choices.items():
            B, W = map(mask, k.split(b'\xff'))
            for b in options:
                self.decision(B, W, b, 'upper')
        for r, h in f.byrow.items():
            parent = parents.get(f.ids[h])
            for w, idx in zip(*f.rows[r][3:5]):
                z = f.rows[idx]
                if z[0] in (0, 5):
                    continue
                if z[0] == 3:
                    self.edges(parent, 1 << w, f.st, z[5], 'leaf')
                else:
                    self.edges(parent, 1 << w, None, z[3] if z[0] == 1 else [z[1]], 'leaf')
        need(self.seen == self.pins.keys(), 'unreached v74 lock')

    def tactical(self, f, parents):
        groups = evidence('vcf')['groups']
        need(len(groups) == len(f.order), 'different VCF index')
        for j, pairs in enumerate(groups):
            parent = parents.get(j)
            pool = f.pool(f.order[j]) if parent else None
            for group in pairs:
                for idx, _, moves in group:
                    self.edges(parent, moves, None, pool[idx] if parent else None, 'vcf')
        for j, items in evidence('transfer')['groups']:
            for s, moves in items:
                self.edges(parents.get(j), moves, f.st, s, 'transfer')
        for j, w, token, _, _ in evidence('pilot')['results']:
            if token:
                rows = token['nodes']
                self.edges(parents.get(j), 1 << w, rows, len(rows) - 1, 'pilot')
        for stage in ('sweep', 'deep', 'paired'):
            doc = evidence(stage)
            for j, _, cache, answers, _, _ in doc['results']:
                # Each re-bound token must be checked on the recipient board.
                for w, idx in answers:
                    rows = cache[idx]['nodes']
                    self.edges(parents.get(j), 1 << w, rows, len(rows) - 1, stage)
            need(self.checked[stage] == doc['counts']['answered'], 'wrong ' + stage + ' count')

    def selected(self):
        offers = read(OUT / 'offers.json.gz')
        results = evidence('decisions')['results']
        need(len(offers) == len(results), 'missing decisions')
        for entry, (record, _) in zip(offers, results):
            need(entry['p'] == record['p'], 'wrong decision prefix')
            b = record['selected']
            if b is None:
                need(not record['records'], 'unselected strategy records')
                continue
            B, W = board(bytes.fromhex(entry['p']))
            self.decision(B, W, b, 'selected')
            T = B | (1 << b)
            parent = T, W, self.possible(T, W)
            # Match controller.coverage: direct locks are removed from the
            # initial offers and must be discharged by fresh records.
            allow = ALL
            for w in bits(parent[2]):
                if (T, W | (1 << w)) in self.pins:
                    allow ^= 1 << w
            offer, = [o for o in entry['offers'] if o['b'] == b]
            for line, _, moves in offer.get('lines', []):
                self.edges(parent, int(moves, 16) & allow, None, bytes.fromhex(line), 'selected_vcf')
            for token in offer.get('trees', []):
                rows = token['rows']
                self.edges(parent, mask(token['covered']) & allow, rows, len(rows) - 1, 'selected_tree')
            for root, token, ws in record['records']:
                need(root == b, 'unrelated decision record')
                rows = token['nodes']
                self.edges(parent, mask(ws), rows, len(rows) - 1, 'selected_new')


def audit(f=None):
    if f is None:
        f = Origin()
    check = Inspector(locks())
    parents = {}
    for j, h in enumerate(f.order):
        B, W = board(f.parents[h])
        possible = check.possible(B, W)
        if possible:
            parents[j] = B, W, possible
    check.original(f, parents)
    check.tactical(f, parents)
    check.selected()
    return dict(locks=len(check.pins), reached=len(check.seen), conflicts=0,
                candidate_parents=len(parents), claims=dict(check.checked),
                candidate_claims=dict(check.candidates), hits=dict(check.hits),
                implicit=dict(check.implicit))


if __name__ == '__main__':
    print(json.dumps(audit(), sort_keys=True))
