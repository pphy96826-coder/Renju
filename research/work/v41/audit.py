"""Read-only measurement of the actual v21 and v40 rounds, plus live shallow replay."""
from control import *
def branches(name):
    res=[]
    for line in name.read_text().splitlines():
        if not line.startswith('{') or not line.endswith('}'):continue
        z=json.loads(line)
        if z.get('event') in ('width21-branch','width-continue','width21-gate','transfer-v40'):res.append(z)
    return res

def audit(h):
    z=read(V.RUN/(h+'-progress.json'))
    r=V.Referee();out=[]
    try:
        for k,g in z['shallow'].items():
            p=bytes(g['path'])
            if len(p)>6 and not h=='7060':continue
            require(k==V.board(p).hex() and p.startswith(bytes.fromhex(h)),'bad root')
            n=V.verify_phase(r,g,p,4,z['ranks'],V.proof_pins(True),max_ply=35)
            out.append(dict(path=V.seq(p),checks=n))
    finally:r.close()
    atomic(X/('shallow-'+h+'.json'),dict(root=h,source=z['t'],graphs=out))
    print(h,out,flush=True)

def rounds():
    first=branches(V.W/'pu-continuation-v39'/'continue4.log')
    second=branches(T/'round3.log')
    r2=next(i for i,z in enumerate(first) if z.get('state')=='running' and z.get('round')==2)
    snap=next(X.glob('before-4-*'))/'width-v21'
    versions={}
    for name,ls,folder in [('v21',first[r2:],CHECKPOINT/'width-v21'),('v40',second,snap)]:
        start=next(z['t'] for z in ls if z.get('state')=='running')
        end=next(z['t'] for z in ls if z.get('state')=='paused')
        results={z['key']:z for z in ls if z.get('event')=='width21-branch'}
        require(set(results)==set(ROOTS),'missing result')
        for h,row in results.items():
            d=read(folder/(h+'-progress.json'))
            row.update(seconds=d['t']-start,ranks=len(d['ranks']),plans=len(d['choices']),shallow=len(d['shallow']))
            if 'error' not in row:require(row['visits']==d['visits'],'counter mismatch')
        totals={z['root']:z['stats'] for z in ls if z.get('event')=='transfer-v40' and z['phase']=='closed'}
        versions[name]=dict(start=start,end=end,elapsed=end-start,results=results,counters=totals)
    atomic(X/'production.json',versions)
    for name,z in versions.items():
        print(name,round(z['elapsed'],2))
        for h,row in z['results'].items():
            print(h,round(row['seconds'],2),row.get('visits'),row['plans'],row['ranks'],row['shallow'],row.get('best'),row.get('hole'))
if __name__=='__main__':
    if 'rounds' in sys.argv:rounds()
    else:
        import multiprocessing as mp
        with mp.get_context('fork').Pool(4) as pool:pool.map(audit,ROOTS)
