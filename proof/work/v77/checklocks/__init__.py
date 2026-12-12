"""Exact-board policy checks for v75's 18 frozen Black moves.

Use guard(q, b) at each upper decision and guard(q, nodes) at a tactical
cut, alongside ordinary legality and certificate replay. q is the actual
target prefix. Only future moves in nodes (or b) use the optional transform.
"""
import hashlib
import json
from pathlib import Path


def _five(black, b):
    """Reference outcome FIVE has priority over fouls in other directions."""
    x, y = b % 15, b // 15
    for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
        length = 1
        for s in (-1, 1):
            u, v = x + s*dx, y + s*dy
            while 0 <= u < 15 and 0 <= v < 15 and black >> (15*v + u) & 1:
                length += 1
                u, v = u + s*dx, v + s*dy
        if length == 5:
            return True
    return False


def _index():
    raw = json.loads((Path(__file__).resolve().parents[2]/'v75/pins.json').read_bytes())
    blob = json.dumps(raw, sort_keys=True, separators=(',', ':')).encode()
    if len(raw) != 18 or hashlib.sha256(blob).hexdigest() != (
            '9aafb5be820acfbb62cf08782a9a2feb6c528bbdfc37e983c8893fa92a08f64e'):
        raise ValueError('unexpected frozen Black decisions')
    B, W, sizes = [0]*225, [0]*225, [0]*18
    replies, moves, wins = [], [], 0
    for i, (key, move) in enumerate(raw.items()):
        black, white = bytes.fromhex(key).split(b'\xff')
        flag = 1 << i
        for x in black:
            B[x] |= flag
        for x in white:
            W[x] |= flag
        sizes[len(black)] |= flag
        replies.append(sum(1 << x for x in white))
        moves.append(move)
        if _five(sum(1 << x for x in black), move):
            wins |= flag
    return B, W, sizes, replies, moves, wins


# Each bit identifies a lock containing ALL stones seen so far, by colour.
_B, _W, _SIZE, _REPLIES, _MOVE, _WINS = _index()


def _possible(q):
    if not isinstance(q, (bytes, bytearray)):
        q = bytes(q)
    if (not 2 <= len(q) <= 34 or len(q) % 2 or q[0] != 112
            or max(q) >= 225 or len(set(q)) != len(q)):
        raise ValueError('expected distinct real moves starting at H8, even length 2..34')
    candidates = _W[q[1]]
    for i in range(2, len(q), 2):
        if not candidates:
            return 0
        candidates &= _B[q[i]] & _W[q[i+1]]
    return candidates


def must(q):
    """Return the exact present-board lock in physical coordinates, or -1."""
    hit = _possible(q) & _SIZE[len(q)//2]
    return _MOVE[hit.bit_length()-1] if hit else -1


def _walk(rows, i, candidates, k, black, white, point):
    row = rows[i]
    b, force = point(row[0]), row[2]
    if not 0 <= b < 225 or (black | white) >> b & 1:
        return False
    hit = candidates & _SIZE[k]
    if hit and _MOVE[hit.bit_length()-1] != b:
        return False

    # No captures. A later lock must contain this newly played Black stone.
    candidates &= _B[b]
    if not candidates:
        return True
    if force == -2:
        return _five(black, b)
    if force == -3:
        if len(row) < 4 or len(row) % 2:
            return False
        default = row[3]
        exceptions = {point(w): j for w, j in zip(row[4::2], row[5::2])}
    elif force >= 0:
        force = point(force)
        if not 0 <= force < 225:
            return False
    elif force != -1:
        return False

    # A virtual White pass leaves strictly more Black stones at every
    # subsequent Black turn. A real default reply has to be checked as usual.
    remaining, targets = candidates, 0
    while remaining:
        bit = remaining & -remaining
        targets |= _REPLIES[bit.bit_length()-1]
        remaining ^= bit
    targets &= ~white
    while targets:
        wbit = targets & -targets
        targets ^= wbit
        w = wbit.bit_length()-1
        next_pins = candidates & _W[w]
        if force == -3 or force == w:
            child = exceptions.get(w, default) if force == -3 else row[3]
            if not 0 <= child < i or not _walk(
                    rows, child, next_pins, k+1, black | (1 << b), white | wbit, point):
                return False
        else:
            # The strategy claims an implicit one-move win. A forced single
            # endpoint must match the lock, a fork may choose the locked win.
            hit = next_pins & _SIZE[k+1]
            if hit:
                end = _MOVE[hit.bit_length()-1]
                if not hit & _WINS or (force >= 0 and end != force):
                    return False
                if force == -1 and len(row) > 3 and end not in map(point, row[3:]):
                    return False
    return True


def guard(q, t, transform=None):
    """Check a Black point or v75 compact nodes against all reachable locks.

    q is already in target orientation, transform maps source points to
    target points (callable or indexable). Reordered prefixes are accepted.
    This guard checks the policy from q onward, not historical decisions or
    tactical validity. Use kill.verify on the actual target certificate too.
    """
    try:
        candidates = _possible(q)
        single = type(t) is int
        root = t if single else t[-1][0]
        if type(root) is not int or not 0 <= root < 225:
            return False
        if transform is None:
            point = int
        else:
            point = transform if callable(transform) else transform.__getitem__
        b = point(root)
        if type(b) is not int or not 0 <= b < 225 or b in q:
            return False
        if not candidates:
            return True
        k = len(q)//2
        if single or not candidates & _B[b]:
            hit = candidates & _SIZE[k]
            return not hit or _MOVE[hit.bit_length()-1] == b
        black = sum(1 << x for x in q[::2])
        white = sum(1 << x for x in q[1::2])
        return _walk(t, len(t)-1, candidates, k, black, white, point)
    except (ValueError, TypeError, IndexError, KeyError, AttributeError):
        return False
