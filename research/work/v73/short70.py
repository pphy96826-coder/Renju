"""One compact leaf per proven ten-ply win. Recreate the transient strategy on demand."""
from pathlib import Path
import hashlib,ctypes as C,json,sys,functools
ROOT=Path(__file__).resolve().parent
def encoded(v):
    return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
VERSION='renju-s10-'+hashlib.sha256(b''.join((ROOT/n).read_bytes() for n in ('mate10.cpp','rules.c','rules.h','forbidden.c'))).hexdigest()
lib=C.CDLL(str(ROOT/'libmate10.so'))
lib.mate10.argtypes=[C.c_char_p,C.c_int,C.c_int,C.c_uint64,C.c_int,C.c_int,C.c_int]
lib.mate10.restype=C.c_char_p
lib.probe10.argtypes=lib.mate10.argtypes+[C.c_int]
lib.probe10.restype=C.c_char_p
def solve(p,budget=100000,mode=2,hint=-1,limit=10,detail=False,locked=-1):
    """Use locked to check a supplied first Black move, never replace it."""
    if any(type(x)!=int for x in (mode,hint,limit,locked)) or not -1<=locked<225:raise ValueError('invalid options')
    p=bytes(p)
    if type(budget)!=int or not 0<=budget<2**63 or mode not in range(4) or not -1<=hint<225 or not 1<=limit<=10:
        raise ValueError('invalid tactical settings')
    res=lib.probe10(p,len(p),limit,budget,mode,hint,int(bool(detail)),locked)
    if not res:raise ValueError('invalid or terminal position, expected Black to play after H8')
    common=dict(p=p.hex(),limit=min(limit,35-len(p)),budget=budget,mode=mode,hint=hint,locked=locked)
    if detail=='compact':
        head,tag,body=res.partition(b',"proof":')
        if tag:
            doc=dict(**common,**json.loads(head+b'}'))
            doc['token']=token(doc,hashlib.sha256(memoryview(body)[:-1]).hexdigest())
            return doc
    return dict(**common,**json.loads(res))
def token(d,digest):
    return dict(mate10=VERSION,**{k:d[k] for k in ('p','limit','budget','mode','hint','locked','b','d')},digest=digest)
def leaf(d):
    if d['status']!='WIN' or 'proof' not in d:raise ValueError('no proof')
    return token(d,hashlib.sha256(encoded(d['proof'])).hexdigest())
def reopen(p,marker):
    if marker.get('mate10')!=VERSION or marker.get('p')!=p.hex():raise ValueError('leaf version/position')
    d=solve(p,**{k:marker[k] for k in ('budget','limit','mode','hint','locked')},detail=True)
    if leaf(d)!=marker:raise ValueError('leaf changed')
    return d
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('moves',nargs='+',help='actual alternating placements, e.g. H8 H9 I9 J7')
    ap.add_argument('--budget',type=int,default=100000,help='deterministic work limit, 0 for no limit')
    ap.add_argument('--mode',type=int,choices=range(4),default=2,help='0 fours, 1 one setup, 2 threat search, 3 include all allowed Black moves')
    ap.add_argument('--limit',type=int,default=10)
    ap.add_argument('--lock',help='require this first Black move')
    ap.add_argument('--proof',type=Path)
    args=ap.parse_args()
    def cell(s):
        x=ord(s.upper()[0])-65;y=15-int(s[1:])
        if x not in range(15) or y not in range(15):raise ValueError(s)
        return y*15+x
    p=bytes(map(cell,args.moves))
    d=solve(p,budget=args.budget,limit=args.limit,mode=args.mode,detail=True,locked=cell(args.lock) if args.lock else -1)
    if 'proof' in d:
        if args.proof:args.proof.write_bytes(encoded(d))
        print(json.dumps(leaf(d)))
    print(json.dumps({k:x for k,x in d.items() if k!='proof'}))
