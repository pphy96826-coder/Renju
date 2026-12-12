"""Compare donor Black moves with baseline moves on the same v61 position and frozen ranks. No issuance."""
from reload61 import *
from transfer50 import move
import fastdead59 as defense
def run():
    f=resume61();locked61()
    base=read(HOME61/'current.json')['sha256']
    require(sha((HOME61/'result'/'delta.json').read_bytes()).hex()==base,'base')
    with tempfile.TemporaryDirectory(dir=HOME61) as td:
        db=Path(td)/'queue.sqlite';copy_db(DB61,db)
        repair8.STORE=seed50.stitch8.STORE=db
        by={}
        for j in (1,2):
            for x in pack(str(HOME60/('trial-'+str(j)))):
                by[x['path']]=[bytes.fromhex(g['a'])[-1] for g in x['gaps'] if len(g['a'])==len(x['path'])+2]
        rows=[]
        u=Local8(td);u.counts=Counter()
        try:
            for g in read(HOME61/'result'/'next.json')['groups']:
                for h,i,s in zip(g['paths'],g['indices'],g['single']):
                    if i<4:continue
                    p=bytes.fromhex(h);src=[(j+1,w,move(t)) for j,w,t in sources(f,p) if t]
                    original=by[h];opts=[];bad=[]
                    for b in sorted(set([z[-1] for z in src]+original)):
                        a=p+bytes([b]);d=step(u,p,b)
                        if not d or d.get('terminal'):
                            bad.append([b,'unavailable']);continue
                        miss=d['miss']
                        if defense.refutes(p,b,miss) is not None:
                            bad.append([b,'refuted']);continue
                        opts.append(dict(b=b,existing=rt(a) in f.rank,ord=list(d['ws']),miss=miss,baseline=b in original,donor=[j for j,w,m in src if m==b]))
                    opts.sort(key=lambda y:(len(y['miss']),-len(y['donor']),y['b']))
                    rows.append(dict(p=h,rank=i+1,single=s,src=src,options=opts,rejected=bad))
        finally:u.close()
        require(len(rows)==64,'remaining targets')
        locked61()
        atomic(HOME61/'priorities.json',dict(base=base,profile=ident8(),rows=rows))
        print('AUDIT',len(rows),Counter(len(x['src']) for x in rows),Counter(len(x['options']) for x in rows),flush=True)
if __name__=='__main__':run()

