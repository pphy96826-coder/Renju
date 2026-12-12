"""Fresh native verification, from fixed lists of eight under the active adjudicator."""
from session68 import *
def replay68():
    check68()
    state=read(D68/'session.json');latest=state['history'][-1]
    require(state['base']==HASH67 and state['profile']==ident8(),'stale experiment')
    f=init66();attach65(f,DB68);supplements(f)
    seal51.live=live68;seal51.book=f.rank
    jobs=[];registry={};claims={}
    with trial() as u:
        for h,stamp in latest['claims'].items():
            p=bytes.fromhex(h)
            c=read(CLAIMS/(h+'.json'));g=c['graph'];t=V.from_json(g)
            require(c['digest']==stamp and p==bytes(g['path']) and p[:3]==STEM and reachable8(p,u.r,u.pins),'prefix')
            require(p[3] in f.rank[rt(STEM)][:8],'W4')
            r=next(x for x in choices() if x['p']==h)
            o=next(x for x in r['options'] if x['b']==t[1])
            require(o['floor']==max(x['floor'] for x in r['options'] if not x['shadow']) and tuple(o['ws'])==t[2],'suboptimal candidate')
            jobs.append([(p,t)]);claims[h]=c
            seen=set()
            def dfs(a,i):
                if i in seen:
                    return
                seen.add(i);z=g['nodes'][i]
                if 'white' not in z:return
                q=a+bytes([z['black']]);order=z['order'];k=rt(q)
                require(len(set(order))==8 and f.rank[k][:8]==order,'wrong ranking')
                registry.setdefault(k,(q.hex(),order))
                for w in order:dfs(q+bytes([w]),z['white'][str(w)])
            dfs(p,0);require(len(seen)==c['nodes'],'extra nodes')
    start=time.monotonic()
    with mp.get_context('fork').Pool(len(jobs)) as pool:
        for item in pool.map(seal51.link_chunk,jobs):
            c,=item
            h=bytes(c['graph']['path']).hex()
            require(c==claims.pop(h),'changed proof')
            print('ACCEPT',h,c['nodes'],c['digest'],flush=True)
    require(not claims and read(D68/'session.json')==state,'trial changed')
    check68()
    atomic(D68/'ranks.json',sorted(registry.values()))
    atomic(D68/'verified.json',dict(base=HASH67,trial=sha((D68/'session.json').read_bytes()).hex(),ranks=sha((D68/'ranks.json').read_bytes()).hex(),
            claims=latest['claims'],profile=ident8(),s=time.monotonic()-start,orders=len(registry)))
    print('VERIFIED',len(jobs),len(registry),flush=True)
if __name__=='__main__':replay68()
