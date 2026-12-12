"""Use a few bounded tactical probes, then replay discovered prefixes at uncovered moves."""
import os,sys,json,time,fcntl,argparse,multiprocessing as mp
from collections import Counter
import coverage as C
from coverage import BASE,require,seq,scoped_room,admissible,prefixes,atomic,ask_many,V,CAP

def bits(mask):
    while mask:
        bit=mask&-mask
        yield bit.bit_length()-1
        mask-=bit

def rescue(z):
    require(scoped_room(),'STOP or disk')
    a=bytes.fromhex(z['path'])
    missing=int(z['missing'],16);inside=int(z['inside'],16)
    if not missing:return z
    before=missing;total=0
    hits={}
    def test(ws,lines=None):
        nonlocal missing,total
        req=[]
        for w in ws:
            p=a+bytes([w])
            if lines is None:
                req.append((p,dict(lines=[],search=True)))
            else:
                opts=[list(t) for t in lines if admissible(p,t,C.pins)]
                if opts:req.append((p,dict(lines=opts)))
        new=[]
        if lines is None:total+=len(req)
        for (p,opts),ans in zip(req,ask_many(C.judge,req),strict=True):
            require('error' not in ans, ('referee',seq(p),ans))
            t=ans.get('vcf')
            if not t:continue
            if lines is not None:require(t in opts['lines'],'unexpected result')
            if not admissible(p,t,C.pins) or not V.vcf_within(C.judge,p,t,CAP):continue
            bit=1<<p[-1];require(bit&missing,'hit already covered')
            missing^=bit
            t=tuple(t);hits[t]=hits.get(t,0)|bit
            if t not in new:new.append(t)
        return new
    if missing.bit_count()>16:
        ws=list(bits(missing))
        probe=list(dict.fromkeys([next(bits(missing&~inside),ws[0]),ws[len(ws)//2],ws[-1]]))
        lines=test(probe)
        if lines:test(list(bits(missing)),prefixes(lines))
    if 0<missing.bit_count()<=16:test(list(bits(missing)))
    z['stats']['rescued']=before.bit_count()-missing.bit_count()
    z['stats']['probes']=total
    z['hits'].extend([[t,hex(mask)] for t,mask in hits.items()])
    z['missing']=hex(missing)
    return z
def main():
    lock=(BASE/'rescue.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    t=time.monotonic()
    src=json.loads((BASE/'scan.json').read_text());ctx=C.scope()
    require(src['complete'] and src['scope']==ctx,'wrong scan')
    f=BASE/'extended.json'
    prev=json.loads(f.read_text()) if f.exists() else {}
    if prev:require(prev['scope']==ctx,'wrong saved scope')
    done={z['path']:z for z in prev.get('rows',[])}
    def snapshot(final):
        rows=[done[z['path']] for z in src['rows'] if z['path'] in done]
        data=dict(complete=final,scope=ctx,rows=rows,summary=C.summarize(rows))
        atomic(f,data);print(round(time.monotonic()-t,2),len(rows),data['summary']['all'],flush=True)
    pool=mp.get_context('fork').Pool(7,initializer=C.init)
    try:
        for row in pool.imap_unordered(rescue,[z for z in src['rows'] if z['path'] not in done],chunksize=2):
            done[row['path']]=row
            if len(done)%128==0:snapshot(False)
    finally:pool.close();pool.join()
    require(len(done)==len(src['rows']),'partial rescue')
    snapshot(True)
if __name__=='__main__':main()
