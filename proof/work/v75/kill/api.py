"""Capped full-reply tactical search and standalone proof replay."""
from array import array
import ctypes as C
from functools import lru_cache
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORMAT = 'renju-h8-square3_line4-35-full-white-pass-v75'
FIELDS = {'format', 'p', 'b', 'd', 'nodes', 'sha256'}
COUNTERS = ('nodes', 'white', 'passes', 'implicit', 'forced', 'full')


@lru_cache(maxsize=1)
def _library():
    lib = C.CDLL(str(HERE / 'kill75.so'))
    lib.solve75.argtypes = [C.c_char_p, C.c_int, C.c_int, C.c_uint64, C.c_int]
    lib.solve75.restype = C.c_char_p
    lib.replay75.argtypes = [C.c_char_p, C.c_int, C.c_int, C.c_int,
                             C.POINTER(C.c_int), C.c_int, C.POINTER(C.c_uint64)]
    lib.replay75.restype = C.c_int
    return lib


def _options(p, limit, locked):
    if (type(p) != bytes or not 2 <= len(p) <= 34 or len(p) % 2 or
            p[0] != 112 or max(p) >= 225 or len(set(p)) != len(p)):
        raise ValueError('expected H8 and an even, distinct move prefix')
    if type(limit) != int or not 1 <= limit <= 19:
        raise ValueError('limit must be 1 to 19 total plies')
    if type(locked) != int or not -1 <= locked < 225:
        raise ValueError('bad first black move')


def _digest(token):
    body = {k: v for k, v in token.items() if k != 'sha256'}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def verify(p: bytes, token, limit: int, locked=-1):
    """Replay the strategy, without searching. Raise ValueError on any mismatch."""
    _options(p, limit, locked)
    if (type(token) != dict or token.keys() != FIELDS or token['format'] != FORMAT or
            token['p'] != p.hex() or type(token['nodes']) != list or not token['nodes'] or
            any(type(token[k]) != int for k in ('b', 'd'))):
        raise ValueError('wrong certificate, rules or prefix')
    data = array('i')
    for row in token['nodes']:
        if type(row) != list or not 3 <= len(row) <= 454 or any(
                type(x) != int or not -3 <= x <= 2**31 - 1 for x in row):
            raise ValueError('invalid strategy row')
        data.append(len(row))
        data.extend(row)
    if (len(data) >= 2**31 or [token['b'], token['d']] != token['nodes'][-1][:2] or
            token['sha256'] != _digest(token)):
        raise ValueError('certificate metadata or digest mismatch')
    counters = (C.c_uint64 * len(COUNTERS))()
    raw = (C.c_int * len(data)).from_buffer(data)
    if not _library().replay75(p, len(p), limit, locked, raw, len(data), counters):
        raise ValueError('strategy rejected by full replay')
    return dict(b=token['b'], d=token['d'], rows=len(token['nodes']), **dict(zip(COUNTERS, counters)))


def search(p: bytes, limit: int, budget: int, locked=-1):
    """A positive result includes its checked, JSON-serializable DAG.

    Budget is the maximum number of v73-style work ticks. Zero allows
    unlimited search. Inconclusive searches always return UNKNOWN.
    """
    _options(p, limit, locked)
    if type(budget) != int or not 0 <= budget < 2**63:
        raise ValueError('invalid work budget')
    raw = _library().solve75(p, len(p), limit, budget, locked)
    if not raw:
        raise ValueError('illegal, out-of-area Black move or terminal position')
    result = json.loads(raw)
    if result['status'] == 'WIN':
        rows = result.pop('nodes')
        b, d = rows[-1][:2]
        token = dict(format=FORMAT, p=p.hex(), b=b, d=d, nodes=rows)
        token['sha256'] = _digest(token)
        receipt = verify(p, token, limit, locked)
        result.update(b=b, d=d, token=token, replay=receipt)
    return result
