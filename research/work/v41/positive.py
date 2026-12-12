"""Regress the optimized final 3 plies against successful proof leaves, including symmetries."""
from control import *
import finish
from positions import MAPS
from source_h8_width_adaptive_v26 import RAW
def positions(h):
    seen=set()
    def probe(p):
        if len(p) in (32,34) and V.board(p) not in seen:
            seen.add(V.board(p))
            yield p
    def visit(g):
        touched=set()
        def walk(q,i):
            if i in touched:return
            touched.add(i)
            z=g['nodes'][i]
            if 'white' in z:
                if len(q)==32:yield from probe(q)
                for w,j in z['white'].items():
                    yield from walk(q+bytes([z['black'],int(w)]),j)
            elif 'terminal' in z:
                yield from probe(q)
            elif 'vcf' in z:
                for b in z['vcf']:
                    yield from probe(q)
                    a=q+bytes([b]);wins=V.fives(a)
                    if len(wins)==1:
                        q=a+bytes([wins[0]])
                    elif len(wins)>=2:
                        if len(q)==32:yield from probe(a+bytes([wins[0]]))
                        break
                    else:break
        yield from walk(bytes(g['path']),0)
    for line in RAW.values():
        p=V.moves(line)
        if p.startswith(bytes.fromhex(h)):
            for i in [32,34]:yield from probe(p[:i])
    for f in [X/('relay-'+h+'.json'),X/('focus-'+h+'.json'),X/('split-'+h+'.json')]+list(X.glob('v??-'+h+'-graphs.json')):
        if f.exists():
            for g in read(f)['graphs'].values():yield from visit(g)

def main():
    c=collections.Counter();r=V.Referee()
    idx=TX.load_index(V)
    rankdir=V.RUN
    try:
        for h in ROOTS:
            with tempfile.TemporaryDirectory(dir=X) as td:
                folder=Path(td);install_copy(folder,h)
                s=finish.adapt(V,TX.make_search(V,V.Search,idx))(bytes.fromhex(h),4,180,150)
                s.trace=folder/'trace.json'
                s.frozen=read(rankdir/(h+'-progress.json'))['ranks']
                try:
                    n=0
                    for q in positions(h):
                        if n>=100:break
                        require(scoped_room(),'STOP')
                        if len(q)==34 and not any(V.check_action(r,q,b)==[] for b in V.fives(q)):continue
                        if len(q)==32:
                            # Require an independently accepted one-attack leaf or direct five.
                            now,pairs=finish.geometry(q)
                            options=[[m] for m in now]+[[m] for m,ws in pairs.items() if len(ws)>1]
                            if not options or not r.ask(q,lines=options).get('vcf'):continue
                        for i,table in enumerate(MAPS):
                            p=q.translate(table)
                            t=s.last_three(p)
                            require(t and t is not NotImplemented,'missed positive '+V.seq(p))
                            V.verify_phase(r,V.plan_json(p,t),p,4,s.frozen,s.h,max_ply=35)
                            c['accepted']+=1;c['ply'+str(len(q))]+=1;c[t[0]]+=1
                        c['sources']+=1;n+=1
                    print(h,n,c,flush=True)
                finally:s.done()
    finally:r.close()
    require(c['ply32']>0 and c['ply34']>0,'no wins at one depth')
    atomic(X/'positive.json',dict(c))
if __name__=='__main__':main()
