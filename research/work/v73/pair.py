from short70 import *
import json,time,random,sys,collections,statistics
rawnames=['base']+sys.argv[2:]
libs=[C.CDLL(str(ROOT/f'{n}.so')) for n in rawnames]
for l in libs:l.mate10.argtypes=lib.mate10.argtypes;l.mate10.restype=lib.mate10.restype
random.seed(20261212)
budget=int(sys.argv[1]);stats=collections.defaultdict(list);nwin=collections.Counter();status=collections.Counter()
for i,r in enumerate(json.load(open('sample70.json'))):
 p=bytes.fromhex(r['p']);first=None
 data=[]
 for idx in random.sample(range(len(rawnames)),len(rawnames)):
    op=libs[idx].mate10
    t=time.process_time_ns()
    out=op(p,len(p),10,budget,2,-1,1)
    usec=(time.process_time_ns()-t)/1000
    d=json.loads(out)
    data.append((rawnames[idx],d,usec))
    nwin[rawnames[idx]]+=d['status']=='WIN'
    if idx==0:first=d
 for name,d,usec in data:
    if d['status']!=first['status'] or d.get('proof')!=first.get('proof'):
        print('diff',i,name,d['status'],first['status'],d.get('b'),first.get('b'),flush=True)
    k='miss' if first['status']!='WIN' else 'slow' if first['stats']['ticks']>6000 else 'fast'
    stats[(name,k)].append(usec)
    stats[(name,'all')].append(usec)
print(budget,nwin,flush=True)
for group in ('all','fast','slow','miss'):
 for name in rawnames:
    a=sorted(stats[(name,group)])
    if a:print(group,name,len(a),round(sum(a)/1e6,4),'p50/p95',int(statistics.median(a)),int(a[int(.95*len(a))]),flush=True)
