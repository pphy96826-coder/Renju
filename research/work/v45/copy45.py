"""Transport a compact strategy to another White 10. Never re-use a referee verdict.
Removing an occupied point also removes its defense. Add all newly empty points to
a candidate group. Even an unchanged VCF is submitted again at the actual board."""
from enter45 import *
def fit(q,t):
    if 'vcf' in t:
        if any(b in q for b in t['vcf']):raise ValueError('collision')
        return t
    b=t['black']
    if b in q or not V.in_area(b,q):raise ValueError('black collision')
    if 'terminal' in t:return t
    a=q+bytes([b]);m=((1<<225)-1)^bits(a);kids={};lines=[]
    for w,u in t['subs'].items():
        j=int(w)
        if m>>j&1:
            kids[w]=fit(a+bytes([j]),u);m^=1<<j
    for line,mask in t['groups']:
        v=m&int(mask,16)
        if not v:continue
        if any(b in a for b in line):raise ValueError('vcf collision')
        lines.append([line,v]);m^=v
    if m:
        if not lines:raise ValueError('no new point line')
        best=max(lines,key=lambda l:l[1].bit_count())
        best[1]|=m
    return dict(black=b,groups=[[line,hex(mask)] for line,mask in lines],subs=kids)
def worker(w):
    if not running() or exists(w) or w==BASE[-1]:return
    q=PRE+bytes([w]);errors=collections.Counter();start=time.monotonic();n=0
    for src,u in templates:
        if not running() or time.monotonic()-start>9:break
        try:t=fit(q,u)
        except ValueError as e:errors[str(e)]+=1;continue
        try:n=commit(w,t,'point '+co(src))
        except ValueError as e:errors[str(e)]+=1;continue
        break
    result=dict(w=w,coord=co(w),nodes=n,errors=dict(errors),seconds=round(time.monotonic()-start,3))
    atomic(folder/(str(w)+'.json'),result)
    return result
if __name__=='__main__':
    with (SHELF/'entry.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(read(SHELF/'scan.json')['direct']==0,'partition')
        folder=SHELF/sys.argv[1];folder.mkdir(exist_ok=False)
        donors=sorted([read(p) for p in HOUSE.glob('*.json') if read(p)['via']=='search'],key=lambda t:t['nodes'])
        templates=[(t['w'],load(t['w'])) for t in donors]
        r=Referee()
        try:available=domain(r)
        finally:r.close()
        jobs=sorted(available-set(BASE)-set(t[0] for t in templates),key=lambda w:V.rate(w,PRE),reverse=True)
        print('TEMPLATES',[(t['path'].split()[-1],t['nodes']) for t in donors],flush=True)
        start=time.monotonic();count=done=nodes=0
        with mp.get_context('fork').Pool(5,maxtasksperchild=32) as pool:
            for z in pool.imap_unordered(worker,jobs,chunksize=1):
                if not z:continue
                done+=1;count+=int(z['nodes']>0);nodes+=z['nodes']
                if done%15==0:print('COPY',done,count,nodes,round(time.monotonic()-start,2),flush=True)
        print('DONE',done,count,nodes)

