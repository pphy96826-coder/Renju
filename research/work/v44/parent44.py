"""Assemble all four selected child strategies without changing the live files. Reopen and verify saved results."""
from schedule44 import *
import gzip
def write_receipt(g,h,z):
    obj=g.unpack(h,bytes(z['path']))
    return dict(graph=obj,digest=h.hex(),ranks=required(V,obj),profile=g.id.hex())
def promote(h):
    q=min(priorities(h),key=lambda q:priorities(h)[q][0])
    a=q[:-1];p=a[:-1];b=a[-1]
    live=read(MAIN/(h+'-progress.json'));ranks={k:v[:] for k,v in live['ranks'].items()}
    ref=Referee();rr=Replay(ref,load_table(h));g=Graph()
    try:
        order=ranks[board(a).hex()][:4]
        require(len(order)==4 and q[-1] in order and reachable(q,ref,g.pins),'scope')
        result=dict(root=h,target=seq(q),parent=seq(p),black=co(b),order=list(map(co,order)),checks={},live_t=live['t'])
        sub={}
        siblings=[q[-1]]+[w for w in order if w!=q[-1]]
        for w in siblings:
            child=a+bytes([w])
            t,kind=g.fetch(rr,child,ranks,False,True)
            if not t:
                vc=ref.ask(child,lines=[],search=True).get('vcf')
                if vc:
                    try:verify(ref,child,dict(path=list(child),nodes=[dict(vcf=vc)]),4,ranks,g.pins,35)
                    except ValueError:pass
                    else:t=('v',tuple(vc))
            if not t:
                result['checks'][co(w)]=0
                continue
            doc=V.plan_json(child,t)
            n=verify(ref,child,doc,4,ranks,g.pins,35)
            result['checks'][co(w)]=n;sub[w]=t
        result.update(complete=len(sub)==4,missing=[co(w) for w in order if w not in sub])
        if len(sub)==4:
            require(all(ranks[k][:len(v)]==v for k,v in live['ranks'].items()),'prefix')
            obj=V.plan_json(p,('g',b,tuple(order),sub))
            now=read(MAIN/(h+'-progress.json'))['ranks']
            needed=required(V,obj)
            ext={k:v for k,v in needed.items() if len(now.get(k,[]))<len(v) and v[:len(now.get(k,[]))]==now.get(k,[])}
            effective=collections.ChainMap(ext,now)
            receipt=g.put(ref,p,obj,effective,'parent44')
            item=write_receipt(g,receipt,obj)
            public=Referee()
            try:
                n=verify(public,p,item['graph'],4,effective,g.pins,35)
            finally:public.close()
            raw=gzip.compress(js(item).encode(),compresslevel=4,mtime=0);name=sha(raw).hex()+'.json.gz'
            tmp=D/('add-'+h+'.incoming');tmp.write_bytes(raw);tmp.replace(D/name)
            result.update(nodes=n,extensions=len(ext),digest=receipt.hex(),file=name)
        atomic(D/('parent-'+h+'.json'),result)
        print(js(result),flush=True)
    finally:g.close();ref.close()
if __name__=='__main__':
    with (D/'parent.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for h in sys.argv[1:] or ROOTS:
            require(ok(),'STOP');promote(h)
