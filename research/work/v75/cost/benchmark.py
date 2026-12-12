"""Replay historical candidates with fresh verification and paired follow-up probes."""
from pathlib import Path
from collections import Counter
import json, ctypes as C, os, sys, time, tempfile, subprocess, hashlib
from multiprocessing import get_context
from api import rank, _buildenv
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
V=WORK/'bundle60/v74'
sys.path.insert(0,str(WORK/'v73'))
from short70 import solve
PROFILE='7c560c3fa315acc30e0acdc222796355a3c9ccfe13df10d880b9bcae8f208bfb'

def compile_coverage():
    rules=WORK/'v73'
    with tempfile.TemporaryDirectory() as tmp:
        so=str(Path(tmp)/'vcf.so')
        subprocess.run([os.getenv('CC','cc'),'-O3','-std=c11','-fPIC','-shared','-I'+str(rules),
          str(WORK/'math_proof/cover.c'),str(rules/'rules.c'),str(rules/'forbidden.c'),'-o',so],check=True,env=_buildenv())
        lib=C.CDLL(so)
    lib.scan.argtypes=[C.c_char_p,C.c_int,C.c_char_p,C.c_int,C.c_char_p,C.c_char_p,C.c_char_p]
    lib.scan.restype=C.c_int
    return lib

def depths(lib, a, opts):
    # PV and tactical search supply only hints. Verify against every actual White point.
    hints=[]
    for w,s in zip(opts['ws'],opts['scores']):
        if s['pv']:hints.append(bytes(s['pv'][::2][:20]))
        z=solve(a+bytes([w]),budget=2000,mode=0,detail=True)
        if z['status']!='WIN':continue
        t=z['proof'];line=[t['b']]
        while t['f']>=0:
            t=t['w'][str(t['f'])]
            line.append(t['b'])
        hints.append(bytes(line))
    hints=list(dict.fromkeys(hints))
    covered={};chosen={}
    for i in range(0,len(hints),8):
        lines=hints[i:i+8]
        bases=b''.join(h.ljust(20,b'\xff') for h in lines)
        data=[C.create_string_buffer(226) for _ in range(3)]
        if not lib.scan(a,len(a),bases,len(lines),*data):raise ValueError('bad position')
        for w,d in enumerate(data[1].raw[:225]):
            if d and d<covered.get(w,100):
                covered[w]=d
                chosen[w]=hints[i+data[0].raw[w]].hex()
    groups=Counter()
    for w,line in chosen.items():
        groups[(line,covered[w])]+=1<<w
    return covered,[[l,d,hex(mask)]for (l,d),mask in sorted(groups.items())]

def compact(info):
    return {k:v for k,v in info.items() if k not in ('todo','decision')}

def follow(job):
    p,d=job
    a=p+bytes([d['b']])
    left=nodes=0
    before=time.process_time()
    for w in d['todo']:
        x=solve(a+bytes([w]),budget=2000,mode=2)
        nodes+=x['stats']['ticks']
        left+=x['status']!='WIN'
    return dict(unresolved_after_probe=left,ticks=nodes,cpu=round(time.process_time()-before,5))

def main():
    lib=compile_coverage()
    seen=set()
    totals=Counter()
    outputs=[];inputs={};witnesses={}
    t=time.monotonic()
    tasks={}
    sources=[V/'long/scores.json']+[V/('deep%d'%i)/'scores.json' for i in range(2,17)]
    for file in sources:
        data=file.read_bytes()
        inputs[file.parent.name]=hashlib.sha256(data).hexdigest()
        doc=json.loads(data)
        if doc['ms']!=5100 or doc['profile']!=PROFILE:raise ValueError('incompatible scores')
        for z in doc['rows']:
            p=bytes.fromhex(z['p'])
            key=bytes(sorted(p[::2]))+b'\xff'+bytes(sorted(p[1::2]))
            if key in seen:totals['duplicates']+=1;continue
            seen.add(key)
            if len(z['opts'])<2:totals['not_compared']+=1;continue
            offered=[];original={};rejected={}
            for opt in z['opts']:
                b=opt['b'];scores=[s['rate'] for s in opt['scores']]
                if min(scores)!=opt['floor']:raise ValueError('minimum')
                raw=dict(b=b,ws=opt['ws'],scores=scores,covered={},length=opt['length'])
                if not rank(p,[raw],rejected=rejected):
                    totals['rejected']+=1;continue
                a=p+bytes([b])
                raw['covered'],witnesses[a.hex()]=depths(lib,a,opt)
                original[b]=(-min(scores),opt['length'],b)
                offered.append(raw)
                totals['tested_moves']+=1
                totals['white_points']+=224-len(p)
                totals['covered']+=len(raw['covered'])
            if len(offered)<2:totals['less_than_two']+=1;continue
            ordered=rank(p,offered,floor_slack=.015)
            best=ordered[0]
            old=next(d for d in ordered if d['b']==min(original,key=original.get))
            strict=rank(p,offered,floor_slack=0)[0]
            entry=dict(p=p.hex(),source=file.parent.name,baseline=old['b'],cost=best['b'],strict=strict['b'],
                       choices=list(map(compact,ordered)))
            outputs.append(entry)
            for k,m in (('baseline',old),('strict',strict),('cost',best)):
                totals['left_'+k]+=m['missing']
            if old['b']!=best['b']:
                totals['changed']+=1
                totals['saved']+=old['missing']-best['missing']
                totals['worse']+=int(best['missing']>old['missing'])
                totals['same_floor']+=int(old['floor']==best['floor'])
            tasks[p.hex()]=(p,old,best,strict)
        print(file.parent.name,len(outputs),len(tasks),round(time.monotonic()-t,2),flush=True)
    summary=dict(totals,boards=len(outputs))
    report=dict(summary=summary,inputs=inputs,rows=outputs)
    print(summary,flush=True)
    (HERE/"witnesses.json").write_text(json.dumps(witnesses,separators=(",",":"))+"\n")
    (HERE/'ranked.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
    paired={}
    # Evaluate every selected option, alternating the order to avoid a timing bias.
    # New probes start from scratch on each board. Counts are deterministic.
    with get_context('fork').Pool(2) as pool:
        work=[]
        for i,(p,a,b,c) in enumerate(tasks.values()):
            side=[a,b]
            if c['b'] not in (a['b'],b['b']):side.append(c)
            if i%2:side.reverse()
            work.extend((p,x) for x in side)
        stream=pool.imap(follow,work,chunksize=1)
        for i,(k,(p,a,b,c)) in enumerate(tasks.items()):
            results=[next(stream),next(stream)]
            if c['b'] not in (a['b'],b['b']):results.append(next(stream))
            if i%2:results.reverse()
            left,right=results[:2]
            if a['b']==b['b'] and (left['unresolved_after_probe'],left['ticks'])!=(right['unresolved_after_probe'],right['ticks']):
                raise ValueError('uncontrolled repeated probing')
            best_strict=left if c['b']==a['b'] else right if c['b']==b['b'] else results[2]
            paired[k]=dict(baseline=left,cost=right,strict=best_strict)
            if i%20==0:print('follow',i,round(time.monotonic()-t,3),flush=True)
    (HERE/'pairs.json').write_text(json.dumps(paired,indent=1)+'\n')
    for k in ('baseline','strict','cost'):
        results={f:sum(x[k][f] for x in paired.values()) for f in ('unresolved_after_probe','ticks','cpu')}
        print(k,results)
    print('elapsed',round(time.monotonic()-t,3))
if __name__=='__main__':main()
