"""E11 candidate generator. Public WIN results always pass the v75 verifier."""
import ctypes as C
import json,sys
from pathlib import Path
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'v75'))
from kill.api import verify,_digest,_options,FORMAT
@lru_cache(None)
def _library():
    lib=C.CDLL(str(HERE/'quiet76.so'))
    lib.prepare76.argtypes=[C.c_char_p,C.c_int,C.c_int,C.c_uint64,C.c_int,C.c_int]
    lib.prepare76.restype=C.c_char_p
    return lib
def prepare(p,limit=15,budget=180000,locked=-1,strategy=6):
    _options(p,limit,locked)
    if type(budget)!=int or not 0<=budget<2**63 or type(strategy)!=int or not 2<=strategy<=17:raise ValueError('settings')
    raw=_library().prepare76(p,len(p),limit,budget,locked,strategy)
    if not raw:raise ValueError('invalid prefix')
    result=json.loads(raw)
    if result['status']=='WIN':
        rows=result.pop('nodes')
        b,d=rows[-1][:2]
        token=dict(format=FORMAT,p=p.hex(),b=b,d=d,nodes=rows)
        token['sha256']=_digest(token)
        receipt=verify(p,token,limit,locked)
        result.update(b=b,d=d,token=token,replay=receipt)
    return result
