"""Map the legal White-10 domain immediately below I6, keeping partials separate."""
from hard45 import *
PRE=BASE[:-1]
SHELF=A/'parent'
def scan():
    C.init()
    try:
        require(reachable(PRE[:-1],C.judge,C.pins) and check_action(C.judge,PRE[:-1],PRE[-1]),'site')
        orig=read(A/'ladder.json')['proofs'][0]['graph']
        first=orig['nodes'][0];require(list(PRE)==orig['path']+[first['black']],'wrong proof')
        s={co(int(w)):orig['nodes'][i] for w,i in first['white'].items()}
        opts=[z['vcf'] for z in s.values() if 'vcf' in z]+[[b] for b in fives(PRE)]
        z=rescue.rescue(C.cover(dict(path=PRE.hex(),order=[],lines=opts)))
        print('SEED',seq(PRE),s.keys(),[co(x.get('black',0)) for x in s.values()],'gaps',int(z['missing'],16).bit_count(),flush=True)
        gaps=list(points(int(z['missing'],16)))
        for w in gaps:
            if not running():raise RuntimeError('stop')
            q=PRE+bytes([w])
            t=C.judge.ask(q,lines=[],search=True).get('vcf')
            if t and C.admissible(q,t,C.pins) and V.vcf_within(C.judge,q,t,35):
                z['hits'].append([t,hex(1<<w)]);z['missing']=hex(int(z['missing'],16)^(1<<w))
        gaps=list(points(int(z['missing'],16)))
        z['left']=[co(w) for w in gaps]
        z['root']=seq(PRE);z['direct']=225-len(PRE)-len(gaps)
        z['lead']={k:co(t['black']) for k,t in s.items() if 'black' in t}
        z['exact']=read(A/'recheck.json')['root_verified'] and co(BASE[-1]) in z['left']
        print('DIRECT',z['direct'],'EXACT',z['exact'],'LEFT',len(gaps),z['left'][:32],z['lead'])
        atomic(SHELF/'scan.json',z)
    finally:C.judge.close()
if __name__=='__main__':
    SHELF.mkdir(exist_ok=True)
    with (SHELF/'scan.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        scan()
