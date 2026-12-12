"""Replay the exact same eight white-4 continuations under a fresh referee, serial and parallel."""
from seal48 import *
def split(g,w):
    s=g['nodes'][0];p=g['path']+[s['black'],w];mapped={};rows=[]
    def visit(i):
        if i in mapped:return mapped[i]
        j=len(rows);mapped[i]=j;u=dict(g['nodes'][i]);rows.append(u)
        if 'white' in u:u['white']={k:visit(t) for k,t in u['white'].items()}
        return j
    visit(s['white'][str(w)])
    return dict(path=p,nodes=rows)
def replay(k):
    g,ranks=inputs48[k];r=Referee();p=bytes(g['path'])
    try:
        require(ok48(),'stopped')
        n=V.verify_phase(r,g,p,4,ranks,V.proof_pins(True),max_ply=35)
        require(n==len(g['nodes']),'count')
        return dict(path=seq(p),n=n,id=validate(g,ranks,corekey(),35).hex())
    finally:r.close()
if __name__=='__main__':
    rules();inputs48=[]
    for h in files48:
        z=V.checked_bytes(SEA/read(SEA/(h+'.json'))['receipt'])
        g=z['graph']
        for w in g['nodes'][0]['order']:
            x=split(g,w);inputs48.append((x,required(V,x)))
    measures=[];ref=None
    for n in [8,1,1,8]:
        t=time.monotonic()
        with mp.get_context('fork').Pool(n) as pool:rows=pool.map(replay,range(len(inputs48)),chunksize=1)
        sec=time.monotonic()-t
        if ref is None:ref=rows
        require(ref==rows,'changed')
        measures.append(dict(workers=n,seconds=sec))
        atomic(J/'bench.json',dict(measures=measures,cases=rows,done=len(measures)==4))
        print('REPLAY',n,round(sec,3),sum(row['n'] for row in rows),flush=True)

