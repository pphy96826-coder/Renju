"""Selectively export physical White responses proved by the v75 audit."""
from collections import defaultdict
from pathlib import Path
import gc
import sys

HERE = Path(__file__).resolve().parent
for _folder in (HERE.parent, HERE.parents[1]/'v75'):
    if str(_folder) not in sys.path:
        sys.path.append(str(_folder))

from reach import ALL, Origin, OUT, SOURCE, bits, colored, mask, need, read
from reference import FIVE_AT, OK, judge
from kill.api import FORMAT, _digest, verify
from checklocks import guard, must

from .compact import branching, vcf


def _evidence(name):
    data = read(OUT/(name+'.json.gz'))
    need(data['source'] == SOURCE, 'different source for '+name)
    return data


def _legal(p):
    need(type(p) is bytes and 3 <= len(p) <= 33 and len(p) % 2 and p[0] == 112
         and len(set(p)) == len(p) and max(p) < 225, 'expected real H8 post-Black prefix')
    from reach import Z
    B = W = 0
    for i, x in enumerate(p):
        if i % 2:
            W |= 1 << x
            need(not any(W & s == s for s, _ in FIVE_AT[x]), 'prior White win')
        else:
            need((not i or Z[x] & (B | W)) and judge(B, W, x)[0] == OK, 'illegal Black prefix')
            B |= 1 << x
    return B, W


def replay(q, nodes):
    """Verify a standalone tactical record on its actual prefix."""
    need(guard(q, nodes), 'locked tactical conflict')
    token = dict(format=FORMAT, p=q.hex(), b=nodes[-1][0], d=nodes[-1][1], nodes=nodes)
    token['sha256'] = _digest(token)
    return verify(q, token, 19, must(q))


class Inherit:
    """Read a single index and reuse it for any number of post-Black boards.

    No search. The default replays all returned tactics. Pass verify=False
    only when the caller carries out the independent replay downstream.
    """
    def __init__(self, origin=None, *, verify=True):
        self.verify = verify
        enabled = gc.isenabled()
        try:
            gc.disable()
            self.f = origin if origin is not None else Origin()
            self._load()
        finally:
            if enabled:
                gc.enable()

    def _load(self):
        f = self.f
        self.frontier = {}
        for j, (h, m, d) in _evidence('frontier')['nodes'].items():
            p = bytes.fromhex(h)
            key = f.order[int(j)]
            gap = int(m, 16)
            need(f.parents[key] == p and 0 <= gap <= ALL and not gap & mask(p)
                 and bool(d) == (not gap), 'frontier drift')
            self.frontier[key] = gap
        need(len(self.frontier) == len(f.order), 'incomplete frontier')
        self.groups = _evidence('vcf')['groups']
        need(len(self.groups) == len(f.order), 'VCF index drift')
        self.extra = defaultdict(dict)

        def add(j, w, d, tag, value):
            current = self.extra[j].get(w)
            if not current or d < current[0]:
                self.extra[j][w] = (d, tag, value)

        for j, groups in _evidence('transfer')['groups']:
            for sid, ws in groups:
                for w in bits(ws):
                    add(j, w, f.st[sid][1], 'transfer', sid)
        for j, w, t, *_ in _evidence('pilot')['results']:
            if t:
                add(j, w, t['d'], 'pilot', t['nodes'])
        for stage in ('sweep', 'deep', 'paired'):
            for j, _, cache, answers, *_ in _evidence(stage)['results']:
                for w, i in answers:
                    t = cache[i]
                    add(j, w, t['d'], stage, t['nodes'])

    def missing(self, p):
        """Actual gap mask. An unknown board raises KeyError."""
        return self.frontier[colored(p)]

    def _fallback(self, q, B, W):
        f = self.f
        key = colored(q)
        idx = f.leaf.get(key)
        if idx is not None:
            row = f.rows[idx]
            if row[0] == 3:
                return branching(B, W, f.st, row[5]), 'leaf-short'
            line = row[3] if row[0] == 1 else [row[1]]
            return vcf(B, W, line, row[2]), 'leaf-vcf'
        for b, child in f.choices.get(key, {}).items():
            if not self.frontier[child]:
                need(colored(q+bytes([b])) == child, 'child board drift')
                return b, 'child'
        raise ValueError('missing evidence for '+q.hex())

    def records(self, p, *, only=ALL):
        """Yield (w, compact_nodes_or_black_point, source) for proved White moves.

        only is an optional 225-bit inclusion mask. Occupied cells and v75
        gaps are never returned, even if selected. No symmetry is assumed.
        """
        B, W = _legal(p)
        need(type(only) is int and 0 <= only <= ALL, 'invalid requested mask')
        f = self.f
        key = colored(p)
        j = f.ids[key]
        want = only & ~(B | W | self.frontier[key])
        pool = f.pool(key)
        lines = {}
        for group in self.groups[j]:
            for i, d, ws in group:
                for w in bits(ws & want):
                    need(w not in lines, 'overlapping VCF donors')
                    lines[w] = (pool[i], d)
        extra = self.extra.get(j, {})
        for w in bits(want):
            q = p+bytes([w])
            V = W | (1 << w)
            if w in lines:
                line, d = lines[w]
                t = vcf(B, V, line, d)
                need(t[-1][1] == d, 'VCF distance drift')
                tag = 'vcf'
            elif w in extra:
                d, tag, value = extra[w]
                if tag == 'transfer':
                    t = branching(B, V, f.st, value)
                else:
                    t = [row[:] for row in value]
                need(t[-1][1] <= d, 'bonus distance drift')
            else:
                t, tag = self._fallback(q, B, V)
            if type(t) is int:
                need(guard(q, t) and not any(V & s == s for s, _ in FIVE_AT[w])
                     and judge(B, V, t)[0] == OK, 'invalid child')
            elif self.verify:
                replay(q, t)
            else:
                need(guard(q, t) and len(q)+t[-1][1] <= 35, 'lock or depth conflict')
            yield w, t, 'v75-'+tag

    def edges(self, p, *, only=ALL):
        """Return {white_point: compact_nodes_or_black_point}."""
        return {w: t for w, t, _ in self.records(p, only=only)}

    def iter_export(self, parents, *, seen=None):
        """Stream v76-style [hex_path, nodes_or_None, tag] with closed descendants.

        parents may be a single p, an iterable of p, or {p: inclusion_mask}.
        Supply a set of exact colored(q) keys to skip already supplied policies.
        This set is updated in place. Recursion uses physical child prefixes.
        """
        if seen is None:
            seen = set()
        if isinstance(parents, bytes):
            parents = [parents]
        plans = parents.items() if hasattr(parents, 'items') else ((a, ALL) for a in parents)

        def visit(p, only):
            for w, t, tag in self.records(p, only=only):
                q = p+bytes([w])
                key = colored(q)
                if key in seen:
                    continue
                seen.add(key)
                if type(t) is int:
                    a = q+bytes([t])
                    need(not self.missing(a), 'open descendant')
                    yield [a.hex(), None, tag]
                    yield from visit(a, ALL)
                else:
                    yield [q.hex(), t, tag]

        for p, only in plans:
            yield from visit(p, only)

    def export(self, parents, *, seen=None):
        """Materialize iter_export for small selections."""
        return list(self.iter_export(parents, seen=seen))
