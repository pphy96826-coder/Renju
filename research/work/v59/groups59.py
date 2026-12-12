"""Measure the effect of sharing a search context across four siblings, strongest first."""
from paired59 import *
def run(row):
    records=[];stats=Counter();ctx=None;start=time.monotonic()
    if live59():
        with tempfile.TemporaryDirectory(dir=HOME59) as td:
            try:
                for j,h in enumerate(row['tasks']):
                    require(live59(),'stopped')
                    p=bytes.fromhex(h)
                    if ctx is None:
                        folder=Path(td)/str(j);folder.mkdir()
                        ctx=Tape(folder);ctx.suggest={}
                    donor=0
                    if shared and j:
                        for old in row['tasks'][:j]:
                            if ctx.memo.get(rt(bytes.fromhex(old))):donor+=1
                    r=ctx.task50(p,5,450);r.update(profile=ident8(),previous_in_memory=donor)
                    if not shared:ctx.close();ctx=None
                    stats.update(tasks=1,solved=int(r['closed']),queries=r['counts'].get('black',0),sibling=r['counts'].get('root_sibling',0),prior=donor,
                      certificates=len(r['proofs']),nodes=sum(x['nodes'] for x in r['proofs']))
                    records.append(r)
            finally:
                if ctx is not None:ctx.close()
    else:raise RuntimeError('stopped')
    for r in records:
        f=out/(r['path']+'.json.gz');tmp=f.with_suffix('.tmp')
        tmp.write_bytes(gzip.compress(js(r).encode(),compresslevel=3,mtime=0));tmp.replace(f)
    return dict(parent=row['a'],seconds=time.monotonic()-start,stats=stats)
def experiment(f,layout):
    global out,shared
    initials=HOME59/'initial.sqlite'
    for j,shared in enumerate([False,True,True,False]):
        guard59();part=layout['parts'][j//2]
        label='test-'+str(j);out=HOME59/label;out.mkdir(exist_ok=True)
        db=HOME59/(label+'.sqlite')
        tasks=[h for row in part for h in row['tasks']]
        spec=dict(tasks=tasks,secs=5,ms=450,workers=12,shared=shared,profile=ident8())
        if (out/'summary.json').exists():
            require(read(out/'plan.json')==spec and read(out/'summary.json')['complete'],'stale experiment');continue
        copy_db(initials,db)
        repair8.STORE=seed50.stitch8.STORE=db
        atomic(out/'plan.json',spec)
        start=time.monotonic();stats=Counter();times=[]
        with mp.get_context('fork').Pool(12) as pool:
            for r in pool.imap_unordered(run,part,chunksize=1):
                stats.update(r['stats']);times.append(r)
        require(stats['tasks']==len(tasks)==48,'coverage')
        summary=dict(stats=stats,seconds=time.monotonic()-start,process_seconds=sum(r['seconds'] for r in times),complete=True,groups=times)
        atomic(out/'summary.json',summary)
        print('CROSS',j,shared,summary['seconds'],summary['process_seconds'],stats,flush=True)
    print('FINISHED COMPARISON',flush=True)

