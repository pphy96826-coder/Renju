"""Export one independently adjudicated proof per distinct colored White-6 board."""
from deeper67 import *
def blobs(name,entries):
    data=gzip.compress(js(entries).encode(),mtime=0)
    tmp=D67/(name+'.gz.tmp');tmp.write_bytes(data);tmp.replace(D67/(name+'.json.gz'))
    return dict(sha256=sha(data).hex(),graphs=len(entries),nodes=sum(g['nodes'] for g in entries))
def export(f,labels,tag='final',prefix=''):
    guard();rows=details(f,tag)
    coverage={};parents={}
    with engine() as u:
        require(u.rank8(STEM[:-1],STEM[-1])==[bytes.fromhex(r['p'])[-1] for r in choices()],'wrong White 4')
        for size,xs in enumerate([rows,[read(D67/(tag+'-J7.json'))]]):
            proofs={}
            for r in xs:
                p=bytes.fromhex(r['p']);b=r['b'];ws=r['ws'];a=p+bytes([b])
                require(reachable8(p,u.r,u.pins) and u.rank8(p,b)==ws and set(ws)<=set(check_action(u.r,p,b)),'invalid parent')
                if r['claim'] and size==0:
                    parents.setdefault(p[-1],graft(u,p,b,ws))
                for w in ws:
                    q=a+bytes([w]);t=u.direct(q)
                    require(bool(t)==(w not in r['left']),'missing direct witness')
                    if t:proofs.setdefault(rt(q),(q,t))
            supplements(f);seal51.book=f.rank;seal51.live=ok
            with mp.get_context('fork').Pool(min(9,len(proofs))) as pool:
                packout=[row for part in pool.map(seal51.link_chunk,[[v] for v in proofs.values()],chunksize=1) for row in part]
            require(len(packout)==len(proofs),'incomplete export')
            dst=prefix+('support-J7' if size else 'support')
            coverage[dst]=blobs(dst,packout);print('REPLAY',dst,coverage[dst],flush=True)
        main=[]
        if len(parents)==8:
            main.append(u.issue(STEM[:-1],('g',STEM[-1],tuple(u.rank8(STEM[:-1],STEM[-1])),parents)))
        coverage['main']=blobs(prefix+'main',main);guard()
        scope=read(import47.driver.STATE)
        atomic(D67/(prefix+'verification.json'),dict(base=HASH65,profile=ident8(),inputs=INPUTS,labels=labels,coverage=coverage,closed=len(parents),formal=[scope['state'],scope['round'],read(MAIN/'manifest.json')['width']],overlap=[p.hex() for p in f.frontier() if rt(p) in f.trees]))
        print('VERIFIED',len(parents),scope['state'],scope['round'],flush=True)
def restore(f,labels):
    src=recover(f,labels)
    with engine() as u:
        w=Solver(f,u,src);w.inspect()
    return src
def run():
    f=begin();labels=['retry','safety','spread','breadth']
    if 'preview' in sys.argv:
        restore(f,labels);export(f,labels,'preview','preview-')
    else:
        for tag in sys.argv[1:]:
            for _ in range(180):
                if (D67/tag/'summary.json').exists():break
                guard();time.sleep(1)
            require((D67/tag/'summary.json').exists(),'unfinished batch')
            labels.append(tag)
        restore(f,labels);export(f,labels)
if __name__=='__main__':run()
