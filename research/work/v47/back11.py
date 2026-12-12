"""Compute replayable joins from the immutable end-11 database with the original search scope."""
import fixed47,rank47
from next47 import *
from graph43 import required
E11=HOME47/'end-11'
PUB=HOME47/'recovered'
def stop11():
    m=read(MAIN/'manifest.json')
    require(go() and next43.can_resume(read(import47.driver.STATE),m,11),'not at frozen round eleven')
    require(read(R11/'completed.json')==read(Y/'round-11.json') and not read(Y/'round-11.json')['after']['error'],'report')
    require(read(E11/'audit.json')['round']==11 and read(E11/'audit.json')['state']=='paused','moving checkpoint')
    for tag in ROOTS:
        require(read(MAIN/(tag+'-progress.json'))==rank47.frozen10(tag),'rank moved')
def run_one(h):
    fixed47.produce(h)
    doc=read(PUB/('fixed-'+h+'.json'));ranks=rank47.frozen10(h)['ranks']
    copied=[];rejected=[];pending={};seen=set()
    for line in read(HOME47/'focus'/(h+'.json'))['proofs']:
        if line['digest'] in seen:continue
        seen.add(line['digest'])
        z=read(HOME47/'focus'/h/(line['digest']+'.json'));graph=z['graph'];p=bytes(graph['path'])
        require(z['profile']==doc['profile'] and z['path']==seq(p) and p[:2].hex()==h,'focus identity')
        req=required(V,graph)
        require(req==z['ranks'] and validate(graph,req,bytes.fromhex(z['profile']),35).hex()==line['digest']==z['digest'],'proof identity')
        if not all(ranks.get(k,[])[:4]==v[:len(ranks.get(k,[]))] and pending.get(k,v)==v for k,v in req.items()):
            rejected.append(z['digest']);continue
        pending.update({k:v for k,v in req.items() if len(ranks.get(k,[]))<4})
        copied.append(dict(path=z['path'],digest=z['digest'],nodes=z['nodes'],graph=graph))
    doc.update(compatible=copied,unconfirmed=rejected,pending=pending)
    atomic(PUB/('candidates-'+h+'.json'),doc)
    print('READY',h,len(doc['items']),len(copied),len(rejected),flush=True)
if __name__=='__main__':
    rank47.END=E11;fixed47.HOME47=PUB
    stop11();PUB.mkdir(exist_ok=True)
    with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:pool.map(run_one,ROOTS)



