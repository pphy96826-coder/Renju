"""Repeated single-process comparison. Report only matched, re-creatable proof markers."""
from pathlib import Path
import json,statistics,random,sys,importlib.util,math,time
import short70 as new
root=Path(__file__).resolve().parent
def run(folder,repeats):
    spec=importlib.util.spec_from_file_location("prior70",folder/'short70.py')
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    samples=json.loads((root/'sample70.json').read_bytes())
    data=[]
    for idx,r in enumerate(samples):
        p=bytes.fromhex(r['p'])
        d=old.solve(p,budget=100000,detail=True)
        z=new.solve(p,budget=100000,detail='compact')
        assert d['status']==z['status'] and d.get('b')==z.get('b') and d.get('d')==z.get('d')
        if z['status']=='WIN':
            assert old.leaf(d)['digest']==z['token']['digest'] and new.reopen(p,z['token'])['proof']==d['proof']
        data.append(dict(p=r['p'],group=r['group'],status=d['status'],runs=[]))
    rng=random.Random(17082)
    for trial in range(repeats):
        tasks=list(range(len(samples)));rng.shuffle(tasks)
        for j,i in enumerate(tasks):
            p=bytes.fromhex(data[i]['p']);pair={}
            for newer in ([0,1] if (trial+j)%2 else [1,0]):
                start=time.thread_time_ns();begin=time.perf_counter_ns()
                if newer:
                    d=new.solve(p,budget=100000,detail='compact')
                    token=d.get('token')
                else:
                    d=old.solve(p,budget=100000,detail=True)
                    token=old.leaf(d) if 'proof' in d else None
                wall=time.perf_counter_ns()-begin;cpu=time.thread_time_ns()-start
                pair['v72' if newer else 'v70']=dict(cpu_ns=cpu,wall_ns=wall,core_us=d['stats']['us'])
                assert d['status']==data[i]['status']
                del d,token
            data[i]['runs'].append(pair)
    groups={}
    for name in ('all','short','5','7','9','unknown'):
        rows=[r for r in data if name=='all' or r['group']==name or (name=='short' and r['group'] in ('5','7','9')) or
              (name=='unknown' and r['status']=='UNKNOWN')]
        stats={}
        for engine in ['v70','v72']:
            times=sorted(statistics.median(t[engine]['cpu_ns'] for t in r['runs'])/1e6 for r in rows)
            stats[engine]=dict(n=len(rows),total_ms=round(sum(times),4),median_ms=round(statistics.median(times),4),
                            p95_ms=round(times[math.ceil(.95*len(times))-1],4))
        stats['speedup']=round(stats['v70']['total_ms']/stats['v72']['total_ms'],3)
        groups[name]=stats;print(name,stats,flush=True)
    return dict(old=old.VERSION,new=new.VERSION,repeats=repeats,groups=groups,data=data)
if __name__=='__main__':
    Path(sys.argv[2]).write_bytes(new.encoded(run(Path(sys.argv[1]),3)))
