"""Continue the bottom-up replay using only the immediately preceding wave as a trigger."""
from graft60 import *
import graft60 as gt
def readwave(folder):
    cfg=read(folder/'plan.json')
    require(read(folder/'summary.json')['stats']['targets']==len(cfg['boards']),'short wave')
    for a in cfg['boards']:
        v=json.loads(gzip.decompress((folder/(a+'.json.gz')).read_bytes()))
        require(v['a']==a,'mismatch')
        if v['proof']:yield v
def run():
    f=restore60();warm(f)
    path=HOME60/'graft.sqlite'
    require(path.exists() and (HOME60/'graft'/'summary.json').exists(),'unready')
    repair8.STORE=seed50.stitch8.STORE=path;supplements(f)
    roots,_,tasks=loadsource(f)
    base={h for t,h in roots.values()}
    gt.roots=roots
    gt.allhash=set(base)
    gt.marks={(rt(q),t[0]) for q,(t,h) in roots.items()}
    last=HOME60/'graft';allwaves=[];seen=set()
    for wave in range(1,18):
        fresh=set();inside=Counter();known=Counter();retained=set();reached=[]
        for x in readwave(last):
            c=x['proof'];g=c['graph'];p=bytes(g['path']);t=V.from_json(g);reg=required(V,g)
            require(c['digest']==validate8(g,reg,repair8.profile,35).hex() and c['digest']==subdigest(p,t),'bad graph')
            require(all(f.rank[(p[:2].hex(),bytes.fromhex(k))][:8]==v for k,v in reg.items()),'detached rank')
            found=set();descend(p,t,found);used=base&found
            known['solved']+=1
            if not used:continue
            retained.update(used);known['with_original']+=1
            if p.hex()==x['origin']:reached.append(x['origin'])
            fresh.add(p)
            if p not in roots or len(used)>inside[p]:
                roots[p]=(t,c['digest']);inside[p]=len(used)
        for p in fresh:
            t,h=roots[p];gt.marks.add((rt(p),t[0]));gt.allhash.add(h)
        info=dict(name=last.name,stats=known,saved=sorted(retained),frontier=reached)
        print('ROUND',last.name,known,len(retained),len(reached),flush=True)
        allwaves.append(info)
        atomic(HOME60/'ladder.json',dict(base=HASH59,waves=allwaves))
        seen.update(read(last/'plan.json')['boards'])
        rows=[]
        for p,x in tasks.items():
            for d in x['gaps']:
                a=bytes.fromhex(d['a']);ws=d['ws']
                if p==a[:-1] and a[:-1] in roots:continue
                if f.rank[rt(a)][:8]!=ws:continue
                children=[a+bytes([w]) for w in ws]
                if not fresh.intersection(children):continue
                known=[q for q in children if q in roots]
                rows.append((p,a,[w for w in d['miss'] if a+bytes([w]) not in roots],known))
        if not rows:break
        rows.sort(key=lambda r:(len(r[2]),-len(r[3]),r[1]))
        require(len({a for p,a,_,__ in rows})==len(rows),'repeated')
        gt.dest=HOME60/('climb-'+str(wave));gt.dest.mkdir(exist_ok=True);last=gt.dest
        start=time.monotonic();stats=Counter()
        spec=dict(base=HASH59,profile=ident8(),boards=[a.hex() for _,a,_,__ in rows],workers=min(len(rows),8))
        if (last/'plan.json').exists():require(read(last/'plan.json')==spec,'old plan')
        else:atomic(last/'plan.json',spec)
        if (last/'summary.json').exists():continue
        with mp.get_context('fork').Pool(spec['workers'],maxtasksperchild=5) as pool:
            for m in pool.imap_unordered(gt.one,rows,chunksize=1):stats.update(m)
        atomic(last/'summary.json',dict(stats=stats,seconds=time.monotonic()-start))
        supplements(f)
    atomic(HOME60/'climbed.json',dict(base=HASH59,waves=allwaves))
    print('END LADDER',len(allwaves),flush=True)
if __name__=='__main__':run()

