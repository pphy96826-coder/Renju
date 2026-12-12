"""Native upper decision lookup for the independent seven-opening checker."""
from collections import Counter
import ctypes as C
import json


def bind(lib):
    lib.new_index78.argtypes = []
    lib.new_index78.restype = C.c_void_p
    lib.drop_index78.argtypes = [C.c_void_p]
    lib.drop_index78.restype = None
    lib.add_index78.argtypes = [C.c_void_p,C.c_char_p,C.c_int,C.c_int]
    lib.add_index78.restype = C.c_int
    lib.solve_index78.argtypes = [C.c_void_p,C.c_char_p,C.c_int,C.POINTER(C.c_uint8),
                                  C.POINTER(C.c_uint64),C.POINTER(C.c_uint8)]
    lib.solve_index78.restype = C.c_int


class Decisions:
    def __init__(self, lib, reader):
        self.lib = lib
        self.reader = reader
        self.handle = lib.new_index78()
        if not self.handle:
            raise MemoryError('cannot allocate decision index')

    def __enter__(self):
        data = json.loads((self.reader.HERE.parent/'v75/pins.json').read_bytes())
        buf = bytearray()
        for k,b in data.items():
            B,W = bytes.fromhex(k).split(b'\xff')
            B = bytes([112])+B.replace(bytes([112]),b'')
            q = bytes(x for pair in zip(B,W) for x in pair)
            if self.reader.must(q) != b:
                raise ValueError('frozen pin drift')
            buf.extend((len(q),b))
            buf.extend(q)
        self.add(bytes(buf),1)
        return self

    def __exit__(self, *args):
        self.lib.drop_index78(self.handle)
        self.handle = None

    def add(self, buf, pins=0):
        if len(buf) >= 1 << 31:
            raise ValueError('batch too large')
        code = self.lib.add_index78(self.handle,buf,len(buf),pins)
        if code == -1:
            raise ValueError('duplicate same-colour decision')
        if code != 1:
            raise ValueError('invalid decision index')

    def close(self, meta):
        roots, claims = self.reader.scope(meta)
        depth = (C.c_uint8*len(claims))()
        counters = (C.c_uint64*6)()
        failure = (C.c_uint8*225)()
        result = self.lib.solve_index78(self.handle,b''.join(claims),len(claims),depth,counters,failure)
        if result == -1:
            stones = [' '.join(self.reader.point(i)for i,v in enumerate(failure)if v==colour)
                      for colour in (1,2)]
            raise ValueError('missing reply on Black ['+stones[0]+'] White ['+stones[1]+']')
        if result != 1:
            raise ValueError('nonwinning claim at upper traversal, condition '+str(result))
        remaining = {q.hex():d for q,d in zip(claims,depth)}
        depths = {k:d+4 for k,d in remaining.items()}
        counts = Counter(q[:3] for q in claims)
        refs = {k:v for k,v in zip(('upper','leaves','transpositions','white','implicit'),counters) if v}
        by_root = {self.reader.point(p[1]):dict(prefix=p.hex(), proved=counts[p], missing=222-counts[p],
                                                 complete=counts[p]==222) for p in roots}
        return dict(roots=by_root,claims=len(claims),remaining=remaining,depths=depths,
                    absolute_bound=max(depths.values()),complete=len(claims)==1554,
                    reachable=refs,unused=counters[5]-counters[0]-counters[1],decisions=counters[5])
