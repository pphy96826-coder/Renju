from short70 import *
import statistics,time,collections,multiprocessing
def run(r):
    start=time.perf_counter()
    z=solve(bytes.fromhex(r['p']),budget=BUDGET,mode=MODE)
    return dict(**z,group=r['group'],wall=round((time.perf_counter()-start)*1e6))
if __name__=='__main__':
    BUDGET=int(sys.argv[1]);MODE=int(sys.argv[2])
    rows=json.loads((ROOT/'sample70.json').read_bytes());n=int(sys.argv[3])
    if n==1:data=list(map(run,rows))
    else:
        with multiprocessing.get_context('fork').Pool(n) as pool:data=pool.map(run,rows,chunksize=2)
    for k in list(dict.fromkeys(r['group'] for r in rows))+['all']:
        g=[z for z in data if k=='all' or z['group']==k]
        tm=sorted(z['wall'] for z in g)
        print(k,len(g),collections.Counter(z['status'] for z in g),int(statistics.median(tm)),tm[int(.95*len(tm))],max(tm),sum(z['stats']['cutoff'] for z in g),flush=True)
    (ROOT/f'bench-{BUDGET}-{MODE}.json').write_bytes(encoded(data))
    chosen=[z for z in data if z.get('d',0)>=5 and z['stats']['pass']]
    for z in sorted(chosen,key=lambda z:(-z['d'],z['wall'])):
        d=solve(bytes.fromhex(z['p']),budget=BUDGET,mode=MODE,detail=True)
        def has(t):return t['f']==-3 or any(has(v) for v in t['w'].values())
        if has(d['proof']) and len(encoded(d))<300000:
            print('example',z['p'],z['d'],len(encoded(d)),flush=True)
            (ROOT/f'example-{BUDGET}-{MODE}.json').write_bytes(encoded(d));break
