"""Recompute the ledger from actual moves and proofs. Never call the solver."""
from ledger import *
import argparse,multiprocessing as mp,os,time
from functools import partial
import scan,bridge,pilot,sweep,deepen,controller,paired
from cost.api import _lib
from kill.api import verify

def pilot_one(r):
    j,w,t,attempts,pid=r
    need(len(attempts) in (3,4) and [u[0] for u in attempts]==[9,15,19,19][:len(attempts)],'pilot horizons')
    need((len(attempts)==4)==(not any(x[1]for x in attempts[:3])),'pilot ladder')
    need(bool(t)==any(x[1] for x in attempts),'pilot missing witness')
    if not t:return j,w,0
    p=sweep.F.parents[sweep.F.order[j]]+bytes([w])
    d=verify(p,t,19,sweep.PINS.get(colored(p),-1))['d']
    need(d==min(x[1]for x in attempts if x[1]),'pilot depth')
    return j,w,d

def check_partition(doc,jobs,limit,budget):
    need((doc['source'],doc['limit'],doc['budget'])==(SOURCE,limit,budget),'wrong task limits')
    expected=Counter((j,tuple(ws))for j,p,ws,l,b in jobs)
    need(expected==Counter((r[0],tuple(r[1]))for r in doc['results']),'duplicate, missing or unexpected tasks')
    counts=Counter()
    for j,ws,tokens,answered,stats,pid in doc['results']:
        counts.update(stats);counts.update(answered=len(answered),requested=len(ws))
    need(dict(counts)==doc['counts'],'batch statistics')

def compare(out,name):
    expected=read(OUT/(name+'.json'))
    actual=json.loads(json.dumps({k:v for k,v in out.items()if k!='nodes'}))
    need(actual==expected,'ledger differs from '+name)

def decision_one(item):
    offer,(r,ok)=item
    need([r['trace'][key] for key in ('rounds','width','floor_slack')]==[4,4,0],'different decision policy')
    need(type(ok) is bool and controller.check_traced(offer,r)==ok,'unverified choice')
    return int(ok),int(any(t['decision']=='backtrack' for t in r['history'])),int(any(t['b']!=r['history'][0]['b'] for t in r['history']))

def jobs_pool(n):return mp.get_context('fork').Pool(n)
def audit(n):
    t=time.monotonic()
    def progress(*x):print('REPLAY',round(time.monotonic()-t,2),*x,flush=True)
    os.environ.setdefault('RENJU_RULES75',str(HERE/'cover75.so'))
    _lib()
    f=Origin();v=base(f);scan.F=sweep.F=f
    report={'source':SOURCE,'stages':{},'batches':{}}
    with jobs_pool(n)as pool:
        count=sum(pool.imap_unordered(scan.check,enumerate(v),chunksize=16))
    first,holes,won=inventory(f,v)
    need(count==first['total']['vcf'],'wrong VCF union')
    compare(first,'baseline')
    report['stages']['initial']=first['total']
    progress('VCF',count)
    bonus=defaultdict(dict)
    transfer=read(OUT/'transfer.json.gz')
    bridge.accept(f,transfer,bonus,n)
    need(sum(map(len,bonus.values()))==transfer['stats']['accepted'] and
         all(mask(ws)&~holes.get(j,0)==0 for j,ws in bonus.items()),'transfer overlaps prior evidence')
    second,holes,won=inventory(f,v,bonus)
    report['stages']['transfer']=second['total']
    progress('branching',transfer['stats']['accepted'])
    sample=read(OUT/'pilot.json.gz')
    need(sample['source']==SOURCE,'wrong E11 source')
    expected={(j,w)for j,ws in cases(f).items()for w in ws}
    with jobs_pool(n)as pool:
        for j,w,d in pool.imap_unordered(pilot_one,sample['results'],chunksize=1):
            expected.remove((j,w))
            if d:bonus[j][w]=min(bonus[j].get(w,36),d)
    need(not expected,'incomplete E11')
    current,holes,won=inventory(f,v,bonus)
    report['stages']['pilot']=current['total']
    report['sample']=pilot.summarize(sample)
    progress('pilot',current['total']['remaining'])
    for name,limit,budget,stage in [('sweep',15,50000,'post'),('deep',19,180000,'deeper')]:
        doc=read(OUT/(name+'.json.gz'))
        if limit==15:jobs=sweep.taskset(f,holes,limit,budget)
        else:
            jobs,excluded=deepen.schedule(f,v,holes,won,bonus)
            need({str(k):s for k,s in excluded.items()}==doc['excluded'],'unexpected exclusions')
        check_partition(doc,jobs,limit,budget)
        distances=Counter()
        with jobs_pool(n)as pool:
            for j,replies in pool.imap_unordered(partial(sweep.check_task,limit=limit),doc['results'],chunksize=1):
                need(not set(replies)&set(bonus[j]) and not mask(replies)&~holes[j],'already proved')
                bonus[j].update(replies);distances.update(replies.values())
        out,holes,won=inventory(f,v,bonus,record=limit==19)
        compare(out,stage)
        need(sum(distances.values())==doc['counts']['answered'],'direct total')
        lifted=current['total']['remaining']-out['total']['remaining']-sum(distances.values())
        need(lifted>=0,'lost an earlier solution')
        report['stages'][name]=out['total']
        report['batches'][name]=dict(direct=doc['counts']['answered'],depths=distances,propagated=lifted)
        progress(name,dict(distances),'propagated',lifted,'residual',out['total']['remaining'])
        current=out
    # Use the same pre-deep partition. Independent attempts may find different lines.
    control=read(OUT/'paired.json.gz')
    check_partition(control,jobs,15,180000)
    contrast=paired.contrast(control,doc)
    distances=Counter();increment=0
    with jobs_pool(n)as pool:
        for j,replies in pool.imap_unordered(partial(sweep.check_task,limit=15),control['results'],chunksize=1):
            distances.update(replies.values())
            for w,d in replies.items():
                if (holes.get(j,0)>>w)&1:increment+=1
                bonus[j][w]=min(d,bonus[j].get(w,36))
    combined,holes,won=inventory(f,v,bonus,record=True)
    lifted=current['total']['remaining']-combined['total']['remaining']-increment
    need(sum(distances.values())==control['counts']['answered'] and 0<=increment<=contrast['only15'] and lifted>=0,'control union')
    report['stages']['combined']=combined['total']
    report['batches']['paired']=dict(depths=distances,direct=increment,propagated=lifted,**contrast)
    progress('paired',contrast,'direct',increment,'lifted',lifted)
    current=combined
    offers=read(OUT/'offers.json.gz');decisions=read(OUT/'decisions.json.gz')
    need(offers==controller.historical_candidates(),'different scores or missing candidates')
    need(decisions['source']==SOURCE and len(offers)==len(decisions['results'])==122,'decisions')
    with jobs_pool(n)as pool:
        a,b,c=map(sum,zip(*pool.imap_unordered(decision_one,zip(offers,decisions['results']))))
    report['choices']=dict(tested=len(offers),full=a,backtrack=b,changed=c)
    progress('decisions',report['choices'])
    from leafcheck import audit as check_leaf
    report['leaves']=check_leaf(f,n)
    progress('original leaves',report['leaves'])
    from pincheck import audit as check_pins
    report['pins']=check_pins(f)
    progress('pins',report['pins'])
    report['roots']=current['roots']
    write(OUT/'frontier.json.gz',dict(source=SOURCE,nodes=current['nodes']))
    write(OUT/'combined.json',{k:v for k,v in current.items()if k!='nodes'})
    write(OUT/'audit.json',report)
    progress('PASS',dict(current['total']))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('-j',type=int,default=4)
    audit(p.parse_args().j)
