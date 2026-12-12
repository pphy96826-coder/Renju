"""Use a proven sibling immediately. When none exists, run one anchor before the others."""
from waves50 import *
import waves50
def schedule_ready(f,rows,lib):
    ready=[];wait=[];need=defaultdict(list);out=[]
    for p in rows:
        if rt(p) in f.trees:continue
        ws=f.rank[rt(p[:-1])][:8];i=ws.index(p[-1])
        hints=lib.proposals(p,ws,8)
        h=next((d for d in hints if d[0] in ('sym','strong','other_root')),None)
        if h:
            ready.append(p)
            out.append([p.hex(),'available',i,h[0],h[1],h[2],h[3]])
        else:need[rt(p[:-1])].append((i,p))
    for group in need.values():
        for j,(i,p) in enumerate(sorted(group)):
            (wait if j else ready).append(p)
            out.append([p.hex(),'deferred' if j else 'anchor',i])
    require(len(set(map(rt,ready+wait)))==len(ready+wait),'duplicate work')
    return ready,wait,out
def import4(f):
    meta=read(U/'release2/index.json');require(meta['profile']==ident8(),'profile')
    for part in meta['parts']:
        blob=(U/'release2'/part['file']).read_bytes()
        require(sha(blob).hex()+'.json.gz'==part['file'],'part')
        for row in json.loads(gzip.decompress(blob)):
            g=row['graph'];p=bytes(g['path']);r=required(V,g)
            require(validate8(g,r,repair8.profile,35).hex()==row['digest'],'exact proof')
            require(all(f.rank[(p[:2].hex(),bytes.fromhex(k))][:8]==ws for k,ws in r.items()),'rank')
            def visit(q,t):
                k=rt(q)
                if k in waves50.live:return
                f.trees.setdefault(k,t);waves50.live.add(k)
                if t[0]=='g':
                    for w,v in t[3].items():visit(q+bytes([t[1],w]),v)
            visit(p,V.from_json(g))
class Seeded(Guided):
    tries=110
    guide_only=True
    seconds=9
def run():
    f=faster();waves50.live=set();import4(f)
    guide50.library=Library(f.trees)
    rows=read(U/'release2/pressure.json')['rows'][4:]
    paths=[moves(' '.join(['H8',r['white'],r['black'],s['white']])) for r in rows for s in r['white4'] if not s['solved']]
    ready,wait,info=schedule_ready(f,paths,guide50.library)
    spec=dict(profile=ident8(),plan=info,seed=sha((U/'release2/delta.json').read_bytes()).hex())
    if (U/'policy.json').exists():require(read(U/'policy.json')==spec,'plan drift')
    else:atomic(U/'policy.json',spec)
    print('POLICY',Counter(x[1] for x in info),flush=True)
    prefer();solve50.Adaptive=Seeded
    for label,jobs in [('seeded',ready),('deferred',wait)]:
        if not jobs:continue
        checks()
        if not (U/label/'summary.json').exists():work(f,label,jobs,{},11,1200,min(len(jobs),9))
        extend(f,label)
    print('END POLICY',flush=True)
if __name__=='__main__':run()
