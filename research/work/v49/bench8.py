"""ABBA, fixed stride over verified width-eight samples. Measure the verifier only, including pool setup."""
from cascade49 import *
def check_samples(batch):
    r=Referee();out=[]
    try:
        for i in batch:
            require(live8(),'stopped')
            x=cases[i];g=x['graph'];p=bytes(g['path']);rank=required(V,g)
            n=verify(r,p,g,8,rank,book,35)
            h=validate8(g,rank,digest8,35).hex()
            require(h==x['digest'] and n==x['nodes'],'changed')
            out.append([i,h,n])
    finally:r.close()
    return out
if __name__=='__main__':
    guard8();book=V.proof_pins(True);digest8=bytes.fromhex(ident8())
    folder=J8/'base';allrows=[]
    for part in read(folder/'index.json')['parts']:
        blob=(folder/part['file']).read_bytes()
        require(sha(blob).hex()+'.json.gz'==part['file'],'hash')
        allrows+=json.loads(gzip.decompress(blob))
    cases=allrows[::12];batches=[[] for _ in range(32)];sizes=[0]*32
    for i in sorted(range(len(cases)),key=lambda j:-cases[j]['nodes']):
        j=sizes.index(min(sizes));batches[j].append(i);sizes[j]+=cases[i]['nodes']
    times=[];ref=None;print('SAMPLE',len(cases),sum(sizes),flush=True)
    for n in [8,1,1,8]:
        start=time.monotonic()
        with mp.get_context('fork').Pool(n) as pool:res=sorted(sum(pool.map(check_samples,batches,chunksize=1),[]))
        dt=time.monotonic()-start
        if ref is None:ref=res
        require(ref==res and len(res)==len(cases),'different replay')
        times.append(dict(workers=n,seconds=dt))
        atomic(J8/'bench.json',dict(times=times,rows=ref,stride=12,nodes=sum(sizes),complete=len(times)==4))
        print('REPLAY',n,round(dt,4),flush=True)
