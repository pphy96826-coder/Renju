from improve.portfolio import *
@lru_cache(None)
def _bulk():
    f=C.CDLL(str(BASE/'bulk77.so')).bulk77
    f.argtypes=[C.c_char_p,C.c_int,C.c_int,C.c_uint64,C.c_int,C.c_int]
    f.restype=C.c_char_p
    return f

def batch(p,b,d=19,cap=800000,s=8):
    data=_bulk()(p,len(p),d,cap,b,s)
    if not data:raise ValueError('invalid first-move input')
    return json.loads(data)
def one(job):
    i,b=job;p=BASES[i]
    doc=batch(p,pt(b))
    return [i,b,doc]
if __name__=='__main__':
    jobs=[(i,b)for i,p in enumerate(BASES)for b in HINTS[p]]
    rows=[]
    with mp.get_context('fork').Pool(3)as pool:
        for i,b,d in pool.imap_unordered(one,jobs):
            print(i,b,d['ticks'],len(d.get('targets',[])),flush=True)
            rows.append([i,b,d])
    dump(BASE/'bulk.json.gz',rows)
