"""Full offline cache equivalence check and mutation tests. Requires the same dual referee binary."""
from proof44 import *
import copy
def check(h):
    table=load_table(h);judge=Referee();proxy=Replay(judge,table)
    try:
        n=0;start=time.monotonic();pins=V.proof_pins(True)
        items=list(inputs(h))
        for k,g,rank in items:
            p=bytes(g['path'])
            n+=verify(proxy,p,g,4,rank,pins,35)
        require(not proxy.count['misses'] and n==read(D/'cache.json')['parts'][h]['checked_nodes'],'unexpected cold miss')
        elapsed=time.monotonic()-start
        calls=[]
        for k in table:
            p,op=k.split(':')
            q=bytes.fromhex(p[:-1])
            require(q[:2].hex()==h,'cross root')
            args={'black':int(op)} if p[-1]=='b' else {'lines':[list(bytes.fromhex(op))]}
            require(key(q,args)==k,'not canonical')
            calls.append((q,args))
        for i in range(0,len(calls),192):
            require(ok(),'stop')
            batch=calls[i:i+192]
            for (q,args),actual in zip(batch,ask_many(judge,batch),strict=True):
                require(proxy.ask(q,**args)==actual and positive(q,args,actual),'mismatched answer')
        def must_fail(g,ranks,cap=35):
            try:verify(proxy,p,g,4,ranks,pins,cap)
            except (ValueError,KeyError):return
            raise ValueError('accepted a damaged proof')
        _,g,rank=max(items,key=lambda row:len(row[1]['nodes']))
        p=bytes(g['path']);must_fail(g,{})
        bad=copy.deepcopy(g);bad['nodes'][0]['white'].popitem();must_fail(bad,rank)
        bad=copy.deepcopy(g);bad['nodes'][0]['black']=112;must_fail(bad,rank)
        must_fail(g,rank,len(p)+1)
        bad=copy.deepcopy(g);next(z for z in bad['nodes'] if 'vcf' in z)['vcf']=[112]
        must_fail(bad,rank)
        require(key(p,dict(lines=[[2]],search=True)) is None and key(p,dict(black=True)) is None,'unscoped')
        first=calls[0];ans=proxy.ask(first[0],**first[1]);ans.clear()
        require(proxy.ask(first[0],**first[1]),'mutable result')
        res=dict(nodes=n,exact=len(table),graphs=len(items),seconds=round(elapsed,3),mutations_rejected=5,ok=True)
        print(h,js(res),flush=True);return h,res
    finally:judge.close()
if __name__=='__main__':
    with mp.get_context('fork').Pool(3) as pool:parts=dict(pool.map(check,ROOTS))
    atomic(D/'checks.json',dict(parts=parts,sha256=sha((D/'cache.json').read_bytes()).hex(),ok=True))
    print('ALL OK')
