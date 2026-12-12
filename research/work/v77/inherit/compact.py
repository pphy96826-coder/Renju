"""Reconstruct kill75 compact rows from earlier VCF and branching templates."""
from functools import lru_cache

from reference import LINES, bits


# Parallel 5-window counts. The bit at index i refers to LINES[i].
_WINDOWS = [sum(1 << i for i, (s, _) in enumerate(LINES) if s >> p & 1)
            for p in range(225)]


@lru_cache(maxsize=16384)
def wins(B):
    """Black exact-five points before removing the occupied White cells."""
    one = two = three = four = out = 0
    for p in bits(B):
        hit = _WINDOWS[p]
        four |= three & hit
        three |= two & hit
        two |= one & hit
        one |= hit
    for i in bits(four):
        span, sides = LINES[i]
        if not B & sides:
            out |= span & ~B
    return out


def vcf(B, W, attacks, limit):
    """Replay the attack vector to recover every actual forced block."""
    pending = []
    for b in attacks:
        if (B | W) >> b & 1:
            raise ValueError('occupied VCF move')
        if wins(B) >> b & 1:
            rows = [[b, 1, -2]]
            break
        B |= 1 << b
        ends = wins(B) & ~W
        if not ends:
            raise ValueError('missing forced VCF end')
        if ends & (ends-1):
            rows = [[b, 3, -1]]
            break
        pending.append((b, ends.bit_length()-1))
        W |= ends
    else:
        raise ValueError('incomplete VCF')
    for b, block in reversed(pending):
        rows.append([b, rows[-1][1]+2, block, len(rows)-1])
    if rows[-1][1] > limit:
        raise ValueError('VCF beyond bound')
    return rows


def branching(B, W, st, index):
    """Specialize a v74 strategy to the actual board, then hash-cons the DAG.

    On any path, each Black completion is a function of the Black set minus
    occupied White points. Added White stones can only remove completions,
    obstruct Black moves, or remove explicit White overrides. Compute that
    dependency set for each default subtree before specializing it. Legality,
    counterplay and the ply bound are checked separately by kill75 replay.
    """
    rows = []
    ids = {}
    relevant = {}

    def dependencies(U, i):
        key = U, i
        if key in relevant:
            return relevant[key]
        b, _, f, *rest = st[i]
        T = U | (1 << b)
        cells = (1 << b) | wins(T)
        if f == -3:
            for w in rest[1::2]:
                cells |= 1 << w
            for child in set(rest[::2]):
                cells |= dependencies(T, child)
        elif f >= 0:
            cells |= (1 << f) | dependencies(T, rest[0])
        relevant[key] = cells
        return cells

    def visit(U, V, i):
        b, d, f, *rest = st[i]
        if (U | V) >> b & 1:
            raise ValueError('occupied template move')
        T = U | (1 << b)
        ends = wins(T) & ~V
        if wins(U) >> b & 1:
            row = [b, 1, -2]
        elif ends & (ends-1):
            row = [b, 3, -1]
        elif ends:
            block = ends.bit_length()-1
            if f == -3:
                child = dict(zip(rest[1::2], rest[2::2])).get(block, rest[0])
            elif f == block:
                child = rest[0]
            else:
                raise ValueError('lost forced reply')
            j = visit(T, V | ends, child)
            row = [b, 2 + rows[j][1], block, j]
        elif f == -3:
            overrides = dict(zip(rest[1::2], rest[2::2]))
            fallback = visit(T, V, rest[0])  # the virtual-pass child
            row = [b, 2 + rows[fallback][1], -3, fallback]
            candidates = dependencies(T, rest[0])
            for w in overrides:
                candidates |= 1 << w
            for w in bits(candidates & ~(T | V)):
                j = visit(T, V | (1 << w), overrides.get(w, rest[0]))
                if j != fallback:
                    row[1] = max(row[1], 2 + rows[j][1])
                    row.extend((w, j))
        else:
            raise ValueError('uncovered template after transfer')
        if row[1] > d:
            raise ValueError('transfer exceeds the template bound')
        key = tuple(row)
        if key not in ids:
            ids[key] = len(rows)
            rows.append(row)
        return ids[key]

    root = visit(B, W, index)
    if root != len(rows)-1:
        raise ValueError('bad compact root')
    return rows
