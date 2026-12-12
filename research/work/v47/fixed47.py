"""Verify a bottom-up recovery over exact boards and already frozen four-reply actions.
Never infer a loss from an absent move. Entries are still private until checked and imported."""
from rank47 import *
from replay43 import validate
from graph43 import verify,required
def graph_read():
    g=IndexedGraph.__new__(IndexedGraph);g.id=corekey();g.db=connect();return g
def produce(h):
    r=Referee();s=graph_read()
    try:
        out=analyze(h);snap=frozen10(h);ranks=snap['ranks'];pins=V.proof_pins(True)
        paths=out['paths'];prior=out['prior'];options=out['options']
        solved=set(prior);solutions={};finished={};leaves={};checked=set();metrics=Counter()
        def direct(k):
            if k in checked:return False
            checked.add(k);q=paths[k]
            if not go() or not V.valid(q) or len(q)>34:return False
            line=r.ask(q,lines=[],search=True).get('vcf')
            if not line or not C.admissible(q,line,pins) or not V.vcf_within(r,q,line,35):return False
            leaves[k]=line;solved.add(k);return True
        for k in sorted(paths,key=len,reverse=True):
            if k in solved:continue
            for b,ws,kids in options[k]:
                miss=[c for c in kids if c not in solved]
                if len(miss)>1:continue
                if miss and not direct(miss[0]):continue
                p=paths[k];a=p+bytes([b])
                replies=check_action(r,p,b)
                if replies==[]:
                    finished[k]=b;solved.add(k);break
                if not replies or not set(ws)<={w for w in replies if V.in_area(w,a)}:
                    metrics['rejected_order_or_illegal']+=1
                    print('REJECT',h,seq(a),list(map(co,ws)),r.ask(p,black=b).get('error'),flush=True)
                    continue
                solutions[k]=(b,ws,kids);solved.add(k);break
        # Only emit maximal policies. Retain the rest as interior edges of these same proofs.
        entered={board(bytes.fromhex(h))};initial=[]
        for k in sorted(paths,key=len):
            if k not in entered or k in prior:continue
            if k in solutions or k in leaves or k in finished:initial.append(k);continue
            for _,_,kids in options[k]:entered.update(kids)
        def convert(p):
            k=board(p)
            if k in finished:return ('t',finished[k])
            if k in leaves:return ('v',tuple(leaves[k]))
            if k in prior:return V.from_json(s.unpack(bytes.fromhex(prior[k][1]),p))
            b,order,_=solutions[k]
            return ('g',b,tuple(order),{w:convert(p+bytes([b,w])) for w in order})
        results=[];old_hits=set()
        for k in sorted(initial,key=len):
            require(go(),'stopped')
            p=paths[k]
            if not reachable(p,r,pins):metrics['bad_seed']+=1; continue
            g=V.plan_json(p,convert(p))
            rank=required(V,g)
            require(all(ranks[x][:4]==v for x,v in rank.items()),'rank order')
            n=verify(r,p,g,4,ranks,pins,35)
            code=validate(g,rank,s.id,35)
            require(n==len(g['nodes']),'count')
            def mark(q,i):
                j=board(q)
                if j in old_hits or j in prior:return
                old_hits.add(j);v=g['nodes'][i]
                for w,c in v.get('white',{}).items():mark(q+bytes([v['black'],int(w)]),c)
            mark(p,0)
            results.append(dict(path=seq(p),digest=code.hex(),nodes=n,graph=g))
        stats=dict(scanned=len(paths),probes=len(checked),hits=len(leaves),composed=len(solutions),terminals=len(finished),available=len(results),additional=len(old_hits),nodes=sum(row['nodes'] for row in results),rejected=dict(metrics))
        print('PASS',h,stats,flush=True)
        atomic(HOME47/('fixed-'+h+'.json'),dict(profile=s.id.hex(),tag=h,stats=stats,items=results))
    finally:s.close();r.close()
if __name__=='__main__':
    ready()
    with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:pool.map(produce,ROOTS)

