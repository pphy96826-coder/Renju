from short70 import *
import multiprocessing
rows=json.loads((ROOT/'sample70.json').read_bytes())
initial=json.loads((ROOT/'bench-6000-2.json').read_bytes())
def job(x):
    n,r=x
    p=bytes.fromhex(r['p'])
    z=solve(p,budget=400000,mode=2,limit=r['plies'],detail=False)
    if z['status']=='UNKNOWN' and not z['stats']['cutoff']:
        z=solve(p,budget=1000000,mode=3,limit=r['plies'],detail=False)
    print(n,z,flush=True)
    return z
if __name__=='__main__':
    with multiprocessing.get_context('fork').Pool(6) as pool:
        results=pool.map(job,[(i,r) for i,r in enumerate(rows) if r['group'] in ('5','7','9') and initial[i]['status']=='UNKNOWN'],chunksize=1)
    (ROOT/'hard-results.json').write_bytes(encoded(results))
