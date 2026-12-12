"""Reconstruct completed and partial E11 support in an independent process."""
from session68 import *
def export68():
    f=start68();src=bootstrap(f);seen=[]
    registry={}
    def pin(c):
        g=c['graph'];p=bytes(g['path']);used=set()
        require(validate8(g,required(V,g),repair8.profile,35).hex()==c['digest'],'corrupt')
        def walk(p,i):
            if i in used:return
            used.add(i);z=g['nodes'][i]
            if 'white' in z:
                a=p+bytes([z['black']]);k=rt(a);ws=z['order']
                require(f.rank[k][:8]==ws,'bad order')
                registry.setdefault(k,(a.hex(),ws))
                for w in ws:walk(a+bytes([w]),z['white'][str(w)])
        walk(p,0);require(len(used)==c['nodes'],'graph')
    for _ in range(135):
        if 'END ' in (D68/'session68.log').read_text():break
        check68();time.sleep(1)
    else:raise RuntimeError('session not finished')
    state=read(D68/'session.json');latest=state['history'][-1]
    check68()
    for n in state['labels']:
        load50(f,[str(D68/n)]);incorporate(f,src,n)
        for row in pack(str(D68/n)):
            for c in row['proofs']:pin(c)
        if n=='target':
            t=V.from_json(read(D68/'after-parent.json')['graph'])
            for v in t[2]:f.trees[rt(P[:5]+bytes([v]))]=t[3][v]
        with trial() as u:
            s=Solver(f,u,src)
            for _,o,q,z in rows67():
                if not u.direct(q):s.expand(q)
            f.trees.update(u.memo)
    supplements(f)
    for file in sorted(D68.glob('704080*.json')):pin(read(file))
    for file in sorted(CLAIMS.glob('*.json')):pin(read(file))
    with trial() as u:
        jobs=[];partial=[]
        for h in latest['selected']:
            a=bytes.fromhex(h);r=next(r for r in latest['choices'] if r['a']==h)
            if not r['left']:continue
            require(a[:-1].hex() not in latest['claims'] and r['ws']==u.rank8(a[:-1],a[-1]),'wrong parent')
            for v in r['ws']:
                if v in r['left']:continue
                q=a+bytes([v]);t=u.direct(q)
                require(t,'missing '+seq(q));jobs.append([(q,t)])
        seal51.live=live68;seal51.book=f.rank
        if jobs:
            with mp.get_context('fork').Pool(min(len(jobs),10)) as pool:
                for part in pool.map(seal51.link_chunk,jobs):
                    c,=part;pin(c);partial.append(c)
        require(len(partial)+8*len(latest['claims'])==latest['coverage'],'coverage mismatch')
        payload=gzip.compress(js(partial).encode(),mtime=0)
        (D68/'partial.json.gz').write_bytes(payload)
        atomic(D68/'trial-orders.json',sorted(registry.values()))
        atomic(D68/'coverage.json',dict(base=HASH67,trial=sha((D68/'session.json').read_bytes()).hex(),
            partial=sha(payload).hex(),graphs=len(partial),coverage=latest['coverage'],ranks=len(registry),
            orders=sha((D68/'trial-orders.json').read_bytes()).hex()))
        print('COVERAGE',len(latest['claims']),len(partial),latest['coverage'],len(registry),flush=True)
if __name__=='__main__':export68()
