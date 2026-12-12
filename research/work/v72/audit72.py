"""Match every first short Rapfi report to a replay of the prescribed opening move."""
from short70 import *
import re,collections,multiprocessing,statistics,math
from independent70 import verify,require,unique
def load(path):return json.loads(path.read_bytes(),object_pairs_hook=unique)
def audit(item):
    (h,b,d),paths=item
    p=bytes.fromhex(h)
    z=solve(p,locked=b,limit=d,budget=100000,mode=2,detail='compact')
    if z['status']!='WIN':z=solve(p,locked=b,limit=d,budget=1000000,mode=3,detail='compact')
    row=dict(p=h,b=b,d=d,observations=paths,status=z['status'])
    if z['status']=='WIN':
        m=z['token'];doc=reopen(p,m)
        require(doc['b']==b and doc['d']<=d and m['locked']==b,'prescribed move changed')
        counts=verify(doc,ROOT/'libmate10.so')
        row.update(replay=counts,token=m)
    return row
def calc(ds):
    def summary(t):
        if not t:return None
        return dict(median=statistics.median(t),mean=round(statistics.mean(t),1),p95=sorted(t)[math.ceil(len(t)*.95)-1],max=max(t))
    pairs=[r for r in ds if r['rapfi']['short'] and r['short']['leaf']]
    own=[r['short']['wall'] for r in pairs]
    rap=[r['rapfi']['short']['wall'] for r in pairs]
    return dict(total=len(ds),short=sum(bool(r['short']['leaf']) for r in ds),
                rapfi=sum(bool(r['rapfi']['short']) for r in ds),matched=len(pairs),
                faster=sum(a<b for a,b in zip(own,rap)),our_us=summary(own),rapfi_us=summary(rap),
                core_us=summary([r['short']['result']['stats']['us'] for r in pairs]),
                engine_ms=summary([int(r['rapfi']['short']['engine'][:-2]) for r in pairs]),
                unresolved_us=summary([r['short']['wall'] for r in ds if not r['short']['leaf']]))
def run(folder,names,source,output):
    sample=load(source);paths=collections.defaultdict(list);dataset=[];tests=[]
    for name in names:
        data=load(folder/(name+'.json'));rows=data['results']
        require(data['sample']==hashlib.sha256(source.read_bytes()).hexdigest() and data['version']==VERSION,'mismatched version')
        require([z['p'] for z in rows]==[z['p'] for z in sample],'sample mismatch')
        for i,(r,s) in enumerate(zip(rows,sample)):
            r['group']=s['group']
            p=bytes.fromhex(r['p']);marker=r['short']['leaf']
            if marker:
                require(marker['locked']==-1 and marker['hint']==-1 and reopen(p,marker)['d']==marker['d'],'wrong blind token')
            report=r['rapfi']['short']
            if not report:continue
            line=report['raw']
            m=re.search(r'Eval \+M(\d+)\s*\| Time (\d+)ms \| ([A-O])(\d+)\b',line)
            require(m is not None and int(m[1])==report['d'] and int(m[1])<=min(10,35-len(p)),'malformed line '+line)
            # Rapfi YXBOARD reports rows from the top, as in V.Deep.query.__globals__['pv'].
            b=(int(m[4])-1)*15+ord(m[3])-65
            require(b not in p and 0<=b<225,'bad move')
            paths[(r['p'],b,int(m[1]))].append([name,i])
        dataset.extend(rows)
        tests.append(dict(name=name,speed=calc([r for r in rows if r['group'] in ('5','7','9')])))
    with multiprocessing.get_context('fork').Pool(5) as pool:
        results=pool.map(audit,list(paths.items()),chunksize=1)
    speed={k:calc([r for r in dataset if r['group']==k]) for k in dict.fromkeys(s['group'] for s in sample)}
    speed['known']=calc([r for r in dataset if r['group'] in ('5','7','9')])
    totals=collections.Counter()
    for r in results:totals.update({k:v for k,v in r.get('replay',{}).items() if k!='d'})
    meta=dict(version=VERSION,positions=len(sample),trials=len(names),distinct_calls=len(paths),
        reported=sum(len(v) for v in paths.values()),distinct_boards=len(set(k[0] for k in paths)),
        verified=sum(len(x['observations']) for x in results if x['status']=='WIN'),counts=totals,speed=speed)
    print(json.dumps(meta,ensure_ascii=False),flush=True)
    output.write_bytes(encoded(dict(summary=meta,tests=tests,locked=results)))
if __name__=='__main__':
    run(Path(sys.argv[1]),sys.argv[4:],Path(sys.argv[2]),Path(sys.argv[3]))
