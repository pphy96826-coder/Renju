"""Validate all Black continuations in the illustrative move-18 position."""
from collections import Counter
import json
import subprocess
from integrity import ROOT, check
from short import api, square, label

DATA = ROOT / 'examples' / 'ply18'
PREFIX = 'H8 I9 G9 I7 G10 G8 H10 H9 I11 J12 F10 I10 F7 F8 E10 D10 G11'

def main():
    check()
    origin = bytes(map(square, PREFIX.split()))
    empty = {label(i) for i in range(225) if i not in origin}
    def read(name):
        rows = json.loads((DATA / name).read_bytes())
        if len(rows) != 208 or {r[0] for r in rows} != empty:
            raise ValueError('missing, repeated or occupied White 18')
        return {w:(b, end, evidence) for w,b,end,evidence in rows}
    book = read('book.json')
    trial = read('short.json')
    subprocess.run(['sh','build.sh'], cwd=api.HERE, check=True)
    original, shorter = Counter(), Counter()
    changed = set()
    for w in sorted(empty):
        before, old, line = book[w]
        b, end, token = trial[w]
        p = origin + bytes([square(w)])
        result = api.verify(p,token,end-len(p),square(b))
        if (len(p)+result['d'] != end or label(result['b']) != b or end > old or
                not line.startswith(PREFIX+' '+w+' '+before+' ') or len(line.split()) != old):
            raise ValueError('inconsistent Black reply to '+w)
        original[old] += 1
        shorter[end] += 1
        if end < old:
            if (before,old,b,end) != ('K12',31,'E11',27):
                raise ValueError('unexpected alternative at '+w)
            changed.add(w)
    if (original != {27:167,29:8,31:33} or shorter != {27:196,29:8,31:4}
            or len(changed) != 29 or 'O10' not in changed):
        raise ValueError('case statistics changed')
    print('PASS',len(empty),'replayed certificates,',len(changed),'strict improvements')
    print('White O10: K12 <= 31 plies, E11 <= 27, including the 17 existing stones')

if __name__ == '__main__':
    main()
