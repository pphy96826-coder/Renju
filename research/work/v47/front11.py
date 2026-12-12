"""Discard saved one-gap jobs already covered by a verified ancestor or an identical board."""
from back11 import *
from rank47 import cached
def run(h):
    snap=rank47.frozen10(h);ranks=snap['ranks'];obj=read(PUB/('candidates-'+h+'.json'))
    patch=obj['pending']
    require(all(len(ranks.get(k,[]))<4 and ranks.get(k,[])==v[:len(ranks.get(k,[]))] for k,v in patch.items()),'prefix')
    ranks.update(patch)
    db=sqlite3.connect((Y/'graph.sqlite3').as_uri()+'?mode=ro',uri=True)
    try:
        db.execute('BEGIN')
        require(db.execute('select count(*) from witness where profile=? and verified=1',(rank47.corekey(),)).fetchone()[0]==read(PUB/'installed.json')['after'],'moved DB')
        cache=cached(db,{bytes.fromhex(k):v[:4] for k,v in ranks.items() if len(v)>=4})
    finally:db.close()
    r=Referee();pins=V.proof_pins(True)
    saved=read(R11/('gaps-'+h+'.json'))['rows'];remaining=[];skip=[];seen=set();other=0
    try:
        for row in sorted(saved,key=lambda t:(len(t['path'].split()),t['path'])):
            a=moves(row['path']);q=a+moves(row['missing']);k=board(q)
            require(list(map(co,ranks[board(a).hex()][:4]))==row['order'],'rank')
            ancestor=next((v for v in (q[:i] for i in range(2,len(q)+1,2)) if board(v) in cache),None)
            if ancestor:
                skip.append(dict(after=row['path'],missing=row['missing'],anchor=seq(ancestor),id=cache[board(ancestor)][1]));continue
            if k in seen or any(q[i] not in ranks.get(board(q[:i]).hex(),[])[:4] for i in range(3,len(q),2)):
                other+=1;continue
            if len(remaining)<6 and not reachable(q,r,pins):
                other+=1;continue
            seen.add(k);remaining.append(row)
        out=dict(h=h,total=len(saved),skipped=skip,other=other,remaining=remaining,missing=len(remaining))
        require(len(saved)==len(skip)+other+len(remaining),'totals')
        atomic(PUB/('front-'+h+'.json'),out)
        print(h,len(saved),len(skip),other,len(remaining),remaining[:1],flush=True)
    finally:r.close()
if __name__=='__main__':
    rank47.END=E11;stop11()
    require(read(PUB/'installed.json')['passed'],'publication')
    with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:pool.map(run,ROOTS)

