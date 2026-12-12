"""Order legal Black alternatives by full-board coverage, risk and cost.

'covered' is a map from actual White point to independently checked remaining
Black win distance, in plies after that White move. It is only a cost signal.
Only an independent verifier can publish a completed proof.
"""
import ctypes as C
import math
import os
from functools import lru_cache
from pathlib import Path
import subprocess
import tempfile

ALL = frozenset(range(225))
ZONE = tuple(frozenset(q for q in ALL
             if (lambda x, y: max(x, y) <= 3 or
                 (max(x, y) <= 4 and (not x or not y or x == y)))
             (abs(p % 15-q % 15), abs(p // 15-q // 15))) for p in ALL)


class Board(C.Structure):
    _fields_ = [('stones', C.c_ubyte * 225)] + [
        (k, C.c_int) for k in ('count', 'next', 'last', 'winner', 'reason')]


def _buildenv():
    env = dict(os.environ)
    sdk = Path('/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk')
    if sdk.is_dir():
        env.setdefault('SDKROOT', str(sdk))
    return env


@lru_cache(maxsize=1)
def _lib():
    root = Path(__file__).resolve().parents[2] / 'v73'
    if 'RENJU_RULES75' in os.environ:
        lib = C.CDLL(os.environ['RENJU_RULES75'])
    else:
        try:
            lib = C.CDLL(str(root / 'libmate10.so'))
        except OSError:
            with tempfile.TemporaryDirectory() as tmp:
                so = str(Path(tmp) / 'judge.so')
                subprocess.run([os.getenv('CC', 'cc'), '-O3', '-std=c11', '-fPIC',
                                '-shared', str(root / 'rules.c'), str(root / 'forbidden.c'),
                                '-o', so], check=True, env=_buildenv())
                lib = C.CDLL(so)
    lib.board_init.argtypes = [C.POINTER(Board)]
    lib.board_init.restype = None
    lib.board_play.argtypes = [C.POINTER(Board), C.c_int]
    lib.board_play.restype = C.c_int
    lib.winning_points.argtypes = [C.POINTER(C.c_ubyte), C.c_int, C.POINTER(C.c_ubyte)]
    lib.winning_points.restype = None
    return lib


def _require(ok, why):
    if not ok:
        raise ValueError(why)


def _unit(x):
    return type(x) in (float, int) and 0 <= x <= 1


def _moves(x, allow_none=False):
    return type(x) is int and (x in ALL or (allow_none and x == -1))


def _before(p, cap):
    _require(type(p) is bytes and len(p) % 2 == 0, 'Black to play, bytes required')
    _require(type(cap) is int and len(p) < cap <= 35, 'bad cap')
    lib = _lib()
    state = Board()
    lib.board_init(C.byref(state))
    area = set()
    for i, m in enumerate(p):
        if i and not i % 2:
            _require(m in area, 'Black prefix outside generation area')
        _require(lib.board_play(C.byref(state), m) and not state.reason,
                 'illegal or terminal prefix')
        area.update(ZONE[m])
    return state, area if p else {112}


def _wins(state, side):
    mask = (C.c_ubyte * 225)()
    _lib().winning_points(state.stones, side, mask)
    return {x for x in ALL if mask[x]}


def _measure(p, cap, before, area, locked, row):
    b = row['b']
    if locked != -1 and b != locked:
        return None, 'locked'
    if b in p:
        return None, 'occupied'
    if b not in area:
        return None, 'outside'
    state = Board.from_buffer_copy(before)
    if not _lib().board_play(C.byref(state), b) or state.reason == 2:
        return None, 'illegal'
    terminal = state.reason == 1 and state.winner == 1
    remaining = cap-len(p)-2
    blocks = set()
    if not terminal:
        if remaining < 1:
            return None, 'horizon'
        if _wins(state, 2):
            return None, 'immediate_white_win'
        blocks = _wins(state, 1)
        if remaining < 3 and len(blocks) < 2:
            return None, 'horizon'
    points = frozenset() if terminal else ALL.difference(p, [b])
    lengths = row['covered']
    fails = row.get('failures', {})
    for data in (lengths, fails):
        _require(isinstance(data, dict) and all(_moves(w) and w in points for w in data),
                 'invalid White point in coverage or history')
    _require(all(type(d) is int and 0 <= d for d in fails.values()), 'bad failure count')
    for w, d in lengths.items():
        _require(type(d) is int and 1 <= d <= remaining and d % 2, 'bad win distance')
        _require(d != 1 or blocks.difference([w]), 'no immediate Black win')
    rates = {}
    if 'ws' in row or 'scores' in row:
        ws, scores = row.get('ws'), row.get('scores')
        _require(isinstance(ws, (list, tuple, bytes)) and isinstance(scores, (list, tuple))
                 and len(ws) == len(scores) == 8 and all(_moves(w) and w in points for w in ws)
                 and len(set(ws)) == 8 and all(_unit(x) for x in scores),
                 'need eight distinct legal replies and eight numerical Black rates')
        rates = dict(zip(ws, scores))
    floor = min(rates.values()) if rates else None
    length = row.get('length')
    _require(length is None or (type(length) in (int, float) and
             0 <= length < math.inf), 'bad expected effort')
    missing = sorted(points.difference(lengths))
    # Count every different White move exactly once. No symmetry or guessed alias.
    # Since this is an ordering estimate, very low rates penalize but cannot disprove.
    def effort(w):
        return 1 + math.log2(1 + fails.get(w, 0)) + (1-rates[w] if w in rates else 0)
    work = sum(effort(w) for w in missing)
    risk = 1 - (floor if floor is not None else .5)
    urgency = 1 + max(0, 11-remaining) / 10
    cost = work * (1 + risk) * urgency
    missing.sort(key=lambda w: (-effort(w), w))
    return dict(b=b, terminal=terminal, total=len(points), covered=len(lengths),
                missing=len(missing), todo=missing, floor=floor, cost=cost, length=length,
                work=work, known_depth=max(lengths.values(), default=0),
                remaining=max(remaining, 0), failed=sum(fails.get(w, 0) for w in missing)), None


def rank(p, candidates, locked=-1, current=-1, stalls=0, cap=35,
         *, floor_slack=0, rejected=None):
    """Return legal choices, best first. Never marks a proof as accepted.

    A missing White point is an outstanding obligation even if the engine
    ranks it below eighth. A caller must provide the position's active lock
    and consecutive count of batches without *parent* progress.
    """
    _require(_moves(locked, True) and _moves(current, True), 'invalid locked/current')
    _require(_unit(floor_slack) and type(stalls) is int and stalls >= 0, 'bad policy')
    before, area = _before(p, cap)
    rejected = {} if rejected is None else rejected
    rejected.clear()
    rows, seen = [], set()
    for item in candidates:
        _require(isinstance(item, dict) and 'covered' in item and _moves(item.get('b')),
                 'candidate needs b and covered')
        b = item['b']
        _require(b not in seen, 'duplicate Black candidate')
        seen.add(b)
        info, why = _measure(p, cap, before, area, locked, item)
        if why:
            rejected[b] = why
            continue
        rows.append(info)
    if not rows:
        return []
    rates = [r['floor'] for r in rows if r['missing'] and r['floor'] is not None]
    peak = max(rates, default=None)
    for r in rows:
        f = r['floor']
        if r['terminal']:
            tier = 0
        elif not r['missing']:
            tier = 1
        elif f is None:
            tier = 2 if peak is None or peak < .5 else 3
        elif f < .5:
            tier = 5
        elif f + floor_slack >= peak:
            tier = 2
        else:
            tier = 4
        r.update(tier=tier, decision='reserve')
    def priority(r):
        f = r['floor']
        # Within the near-best group compare estimated cost. Outside it
        # first compare the measured floor, to preserve exact maximin at zero slack.
        return (r['tier'], -f if r['tier'] >= 4 else 0, r['cost'], r['missing'],
                r['known_depth'], -f if f is not None else 0, r['b'] != current,
                r['length'] if r['length'] is not None else math.inf, r['b'])
    rows.sort(key=priority)
    old = next((r for r in rows if r['b'] == current), None)
    if (stalls >= 2 and old and old['missing'] and rows[0] == old and
        len(rows) > 1 and rows[1]['tier'] <= old['tier']):
        rows[0], rows[1] = rows[1], rows[0]
    top = rows[0]
    if top['terminal']:
        decision = 'immediate'
    elif not top['missing']:
        decision = 'review'
    elif locked != -1:
        decision = 'locked'
    elif current == -1:
        decision = 'start'
    elif current == top['b']:
        decision = 'retry' if stalls >= 2 else 'keep'
    elif stalls >= 2 or not old or (old['floor'] is not None and old['floor'] < .5):
        decision = 'backtrack'
    else:
        decision = 'replace'
    top['decision'] = decision
    return rows
