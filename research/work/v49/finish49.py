"""One bounded round with the original v21 driver and a verified candidate as an exact cached result."""
from assemble49 import *
from close49 import C
from pathlib import Path
def stamp():
    return dict(m=sha((MAIN/'manifest.json').read_bytes()).hex(),hash=sha((RELEASE/'candidate.json').read_bytes()).hex())
def preflight():
    m=guard();require(V.SIZES[V.SIZES.index(4)+1]==8 and V.MAX_FINAL_PLY==35,'driver')
    for name in ['manifest.json','supervisor.json']+[h+'-progress.json' for h in ROOTS]:
        require((RAW/name).read_bytes()==(MAIN/name).read_bytes(),'checkpoint moved')
    obj=read(RELEASE/'candidate.json');g=obj['graph'];ids=required(V,g)
    require(obj['profile']==corekey().hex() and obj['ranks']==ids and obj['digest']==validate(g,ids,corekey(),35).hex(),'candidate identity')
    require(obj['nodes']==len(g['nodes']) and obj['width']==4 and obj['cap']==35 and bytes(g['path'])==P9,'bad witness')
    require(obj['referee']==sha(Path('course-proof').read_bytes()).hex() and V.proof_pins(True)==V.proof_pins(),'judge')
    prior=read(RAW/'7061-progress.json')
    merged,added=merge(prior['ranks'],ids)
    require(len(added)==obj['extensions'] and V.plan_json(P9,V.from_json(g))==g,'roundtrip')
    cost=len(js(added).encode())
    require(sum(f.stat().st_size for f in MAIN.glob('*.json'))+cost+900000<32*2**20,'rank budget')
    estimate=len(gzip.compress(js(dict(graph=g,ranks=merged)).encode()))
    require(sum(f.stat().st_size for f in MAIN.glob('*.json.gz'))+estimate+500000<5*2**20,'receipt cap')
    for h,z in m['phases']['4']['results'].items():
        if h==h9:continue
        old=V.checked_bytes(MAIN/z['receipt'])
        require(old['width']==4 and old['scope']==V.PHASE_SCOPE and old['max_ply']==35 and bytes(old['graph']['path']).hex()==h,'root')
    print('PREFLIGHT',len(merged),cost,estimate,flush=True)
    return stamp()
import gzip
def engine49():
    class Final(V.Search):
        def run(self):
            require(self.p==P9 and self.width==4 and self.max_ply==35 and self.adaptive,'scope')
            d=read(RELEASE/'candidate.json');g=d['graph']
            slices=read(RELEASE/'sliced.json')
            require(slices['hash']==d['digest'] and len(slices['branches'])==4 and slices['wrong_order_rejected'] and slices['wrong_width_rejected'],'sliced replay')
            ids=required(V,g);require(d['digest']==validate(g,ids,corekey(),35).hex(),'changed')
            self.frozen.update(merge(self.frozen,ids)[1])
            self.memo[board(self.p)]=V.from_json(g)
            self.resume_hole='';self.best=4;self.hole=''
            V.report(dict(event='v49-loaded',root=seq(self.p),nodes=len(g['nodes']),digest=d['digest']))
            result=super().run()
            require(result['closed'] and result['checks']==len(g['nodes']),'no receipt')
            doc=V.checked_bytes(MAIN/result['receipt'])
            require(doc['graph']==g and all(doc['ranks'][k][:4]==v for k,v in ids.items()),'candidate drift')
            return result
    return Final
def go49():
    check=preflight()
    require(not (Y/'round-14.json').exists() and not (J/'r14').exists(),'already run')
    out=J/'r14';out.mkdir();atomic(out/'before.json',check)
    next43.configure=engine49
    next43.run(13)
    summary=read(Y/'round-14.json')
    m=read(MAIN/'manifest.json');w=m['phases']['4']
    require(m['width']==8 and w['complete'] and not m['active'] and read(C.STATE)['state']=='paused','gate')
    receipt=V.checked_bytes(MAIN/w['receipt'])
    require(receipt['width']==4 and receipt['max_ply']==35 and receipt['orbit_representatives']==m['root_order'][:4],'gate scope')
    for a in w['root_reps']:
        h=(V.H+bytes([a])).hex()
        require(receipt['receipts'][str(a)]==w['results'][h]['receipt'] and w['results'][h]['closed'],'wrong child')
    atomic(out/'completed.json',summary);atomic(out/'manifest.json',m);print('GATE',w['receipt'],m['width'],flush=True)
if __name__=='__main__':
    if '--run' in sys.argv:go49()
    else:print(preflight())

