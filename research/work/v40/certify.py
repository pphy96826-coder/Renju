"""Replay the full bitmap as individual witnesses before enabling any lookup."""
import multiprocessing as mp, json, time, hashlib, fcntl
from collections import Counter
import coverage as C
from coverage import require, BASE, V, board, seq, ask_many, CAP, scoped_room

def verify(z):
    require(scoped_room(),'STOP or disk')
    a=bytes.fromhex(z['path']);missing=int(z['missing'],16)
    want=sum(1<<m for m in range(225) if m not in a and m not in z['order'])
    inside=sum(1<<m for m in range(225) if want>>m&1 and V.in_area(m,a))
    require(inside==int(z['inside'],16) and want^inside==int(z['outside'],16),'scope')
    unused=want;req=[]
    for line,mask in z['hits']:
        h=int(mask,16)
        require(h>0 and not h&~unused,'overlap or illegal white')
        unused^=h
        for w in range(225):
            if not (h>>w&1):continue
            q=a+bytes([w])
            require(C.admissible(q,line,C.pins),'invalid candidate')
            req.append((q,dict(lines=[line])))
    require(unused==missing,'gap mismatch')
    for (q,o),ans in zip(req,ask_many(C.judge,req),strict=True):
        t=o['lines'][0]
        require(ans.get('vcf')==t and V.vcf_within(C.judge,q,t,CAP),('witness',seq(q),t,ans))
    return len(req)

def main():
    lock=(BASE/'verify.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    t=time.monotonic();f=BASE/'extended.json'
    raw=f.read_bytes();doc=json.loads(raw)
    require(doc['complete'] and doc['scope']==C.scope(),'scope mismatch')
    rows=doc['rows'];src=list(C.inventory())
    require(len(src)==len(rows) and len(src)>0,'count')
    for z,ref in zip(rows,src,strict=True):
        require(all(z[k]==v for k,v in ref.items()),'original position or order changed')
    require(doc['summary']==C.summarize(rows),'summary')
    count=0;pool=mp.get_context('fork').Pool(7,initializer=C.init)
    try:
        for i,n in enumerate(pool.imap(verify,rows,chunksize=3),1):
            count+=n
            if not i%256:print('checked',i,count,round(time.monotonic()-t,2),flush=True)
    finally:pool.close();pool.join()
    summary=doc['summary']['all']
    require(count==summary['inside_hit']+summary['outside_hit'],'count mismatch')
    require(f.read_bytes()==raw,'file changed')
    status=dict(scope=doc['scope'],sha256=hashlib.sha256(raw).hexdigest(),positions=len(rows),replayed=count,elapsed=round(time.monotonic()-t,2))
    C.atomic(BASE/'verified.json',status);print(status)
if __name__=='__main__':main()
