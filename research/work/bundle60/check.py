"""Offline structural replay. --judge also invokes the deployed referees from puyue-i7-stage."""
from pathlib import Path
import json,gzip,hashlib,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'base'/'graph-v43'/'src'))
import replay43 as B
from closure43 import group, demand
def read(f):return json.loads((D/f).read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ranks(g):
    ids={};seen=set()
    def visit(p,i):
        if i in seen:return
        seen.add(i)
        n=g['nodes'][i]
        if 'white' not in n:return
        a=p+bytes([n['black']]);key=B.raw(a).hex()
        demand(ids.get(key,n['order'])==n['order'],'order collision')
        ids[key]=n['order']
        for w,j in n['white'].items():visit(a+bytes([int(w)]),j)
    visit(bytes(g['path']),0)
    return ids
def split(g,w):
    root=g['nodes'][0];out=[];done={}
    def visit(i):
        if i in done:return done[i]
        j=done[i]=len(out);u=dict(g['nodes'][i]);out.append(u)
        if 'white' in u:u['white']={k:visit(v) for k,v in u['white'].items()}
        return j
    visit(root['white'][str(w)])
    return dict(path=g['path']+[root['black'],w],nodes=out)
def archive(name):
    p=D/'gate49'/name
    demand(digest(p)+'.json.gz'==name,'receipt hash')
    return json.loads(gzip.decompress(p.read_bytes()))
def run():
    if (D/'SHA256SUMS').exists():
        for line in (D/'SHA256SUMS').read_text().splitlines():
            h,f=line.split('  ',1);demand(digest(D/f)==h,'hash '+f)
    d=read('gate49/index.json');mf=read('r14/manifest.json');phase=mf['phases']['4']
    old='end-13/checkpoint/'
    for f,h in read(old+'hashes.json').items():
        if (D/old/f).exists():demand(digest(D/old/f)==h,'checkpoint '+f)
    prior=read(old+'width-v21/manifest.json')
    demand(phase['complete'] and mf['width']==8 and not mf.get('active') and prior['width']==4 and not prior['phases']['4']['complete'],'phase')
    demand(d['gate']==phase['receipt'] and 'width-only' in mf['scope'],'gate scope')
    gate=archive(d['gate']);order=gate['orbit_representatives']
    demand(order==prior['root_order'][:4]==mf['root_order'][:4]==phase['root_reps']==[97,96,82,81],'freeze')
    demand(gate['root']==[112] and set(gate['receipts'])==set(map(str,order)),'root')
    judge='--judge' in sys.argv
    if judge:
        sys.path.insert(0,str(Path.cwd()))
        import source_h8_rapfi_width_v21 as V
        demand(digest(Path(V.__file__))==d['driver'] and digest(Path('course-proof'))==d['judge'],'environment')
        r=V.Referee();pins=V.proof_pins(True)
    count=0;parts=[];profile=bytes.fromhex(d['profile'])
    try:
        for w in order:
            q=bytes([112,w]);key=q.hex();meta=d['roots'][key];t=phase['results'][key]
            name=gate['receipts'][str(w)]
            demand(t['closed'] and name==t['receipt'],'gate link')
            doc=archive(name);g=doc['graph'];head=g['nodes'][0]
            for obj in [doc,gate]:
                demand(obj['width']==4 and obj['max_ply']==35 and obj['scope']==mf['scope'],'scope')
            demand(bytes(g['path'])==q and len(g['nodes'])==meta['nodes']==t['checks'],'path')
            demand(group(q)==meta['path'] and group(head['order'])==meta['order'] and group([head['black']])==meta['black'],'display')
            used=ranks(g);prev=read(old+'width-v21/'+key+'-progress.json')['ranks'];new=doc['ranks']
            demand((len(prev),len(new),len(used))==(meta['before'],meta['stored'],meta['used']),'stats')
            delta=read('gate49/'+key+'-delta.json');active=dict(prev);active.update(delta)
            demand(len(delta)==meta['delta'] and len(active)==meta['active'],'driver ranks')
            demand(all(active[k][:len(a)]==a for k,a in prev.items()) and all(active[k][:len(a)]==a for k,a in new.items()) and all(new[k][:4]==a for k,a in used.items()),'order drift')
            demand(B.validate(g,used,profile,35).hex()==meta['digest'],'digest')
            branches=[]
            for a in head['order']:
                s=split(g,a)
                branches.append(dict(path=group(s['path']),nodes=len(s['nodes']),digest=B.validate(s,ranks(s),profile,35).hex()))
            demand(1+sum(x['nodes'] for x in branches)-len(g['nodes'])==meta['overlap'],'shared')
            if w==97:
                x=read('release/candidate.json');y=read('release/sliced.json')
                demand(x['graph']==g and x['ranks']==used and x['digest']==meta['digest']==y['hash'] and y['branches']==branches,'H9')
                demand(y['wrong_width_rejected'] and y['wrong_order_rejected'],'negative')
            else:demand(name==prior['phases']['4']['results'][key]['receipt'],'old root')
            parts+=branches;count+=len(g['nodes'])
            if judge:demand(V.verify_phase(r,g,q,4,new,pins,max_ply=35)==len(g['nodes']),'replay')
            print(group(q),len(g['nodes']),'nodes',len(used),'ranks',flush=True)
        demand(parts==d['shards'] and count==133257,'total')
    finally:
        if judge:r.close()
    print('dual referee' if judge else 'structural replay','width 4 / 35 only, 4 roots, 16 branches,',count,'nodes')
if __name__=='__main__':run()
