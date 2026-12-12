from flow import *
from improve import raw
def report(name):
    return read(OUT/(name+'.json.gz'))
def ordered(doc):
    # Group exact black-turn transpositions; retain all incoming costs.
    buckets=defaultdict(list)
    for h,paths in doc['frontier'].items():
        q=bytes.fromhex(h);k=canon(q)[0]
        buckets[k].extend((q,path) for path in paths)
    def value(entries):
        score=0
        for q,path in entries:
            gain=1.
            for branches in reversed(path):
                gain=1+gain/branches
            closing=0
            for size in reversed(path):
                if size>1:break
                closing+=1
            score+=2*closing+gain+2*int(bool(path) and max(path)==1)
        return score
    return [entries[0][0]for entries in sorted(buckets.values(),key=lambda vs:(-value(vs),-len(vs[0][0]),vs[0][0]))]
def stock(doc):
    picked=original()
    cnt=defaultdict(Counter)
    for q,bs in picked.items():
        if len(q)==4:cnt[group(q)].update(bs)
    extra={'H11':'H7 F6 I7','H10':'G8 H6 I9','G11':'I8 G9 J10','F10':'I8 I9 H7','G10':'G7 I8 J7','G9':'I9 H6 F6','H9':'G7 J10 G8'}
    old=set(bytes.fromhex(h) for h in doc['gaps'])
    for g in TAG:
        p=ROOTS[g]
        for w in doc['left'].get(p.hex(),[]):
            q=p+bytes([w])
            if must(q)>=0:continue
            count=0
            for b in dict.fromkeys([*pos(extra[g]),*(v for v,n in cnt[g].most_common())]):
                a=q+bytes([b])
                if b in q or a in old or reply_mask(a)is None:continue
                yield a;count+=1
                if count>=1:break
def wave(acts,n,name,cap=1):
    target={};total=Counter();kept=0
    start=time.monotonic()
    # Cheap failure memo, shared across all frontiers and depth instances
    memo=OUT/'attempts.idx.gz'
    if memo.is_file():prior={bytes.fromhex(h)for h in read(memo)}
    else:
        prior={canon(bytes.fromhex(h))[0] for h in read(OUT/'triangle.json.gz')}
        for path in groupfile():
            for h,t,*_ in read(path):prior.add(canon(bytes.fromhex(h))[0])
    opts=[]
    for a in dict.fromkeys(acts):
        m=reply_mask(a)
        if m is None:continue
        opts.append(a.hex())
        for w in bits(m):
            q=a+bytes([w]);k=canon(q)[0];total[group(q)]+=1
            if k in prior:continue
            target.setdefault(k,q)
    print('jobs',len(opts),dict(total),len(target),time.monotonic()-start,flush=True)
    out=[]
    with mp.get_context('fork').Pool(n)as pool:
        for r in pool.imap_unordered(do,target.values(),chunksize=4):
            out.append(r)
            if len(out)%20000==0:print('new',len(out),sum(bool(z[1])for z in out),round(time.monotonic()-start,2),flush=True)
    dump(OUT/('wave'+name+'.json.gz'),out)
    dump(OUT/('opts'+name+'.json.gz'),opts)
    dump(memo,[k.hex()for k in sorted(prior|set(target))])
    print('done',len(out),sum(bool(z[1])for z in out),time.monotonic()-start,flush=True)
if __name__=='__main__':
    doc=report(sys.argv[1])
    wave(stock(doc),int(sys.argv[2]),sys.argv[3])
