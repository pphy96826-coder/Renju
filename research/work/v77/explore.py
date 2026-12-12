from order import *
def probes(a,ws):
    if len(ws)<10:return ws
    B=mask(a[::2]);W=mask(a[1::2])
    score=Counter()
    for l,_ in LINES:
        b,w=(l&B).bit_count(),(l&W).bit_count()
        if b and w:continue
        for x in bits(l&~(B|W)):
            score[x]+=(1,3,30,750,1200)[b]if b else (0,2,26,1000,1500)[w]
    return list(dict.fromkeys(sorted(ws,key=lambda x:-score[x])[:9]+[ws[0],ws[-1]]))
def scorejob(a):
    ws=list(bits(reply_mask(a)));z=[];cost=0
    for w in probes(a,ws):
        q=a+bytes([w]);t,c=query(q,17,41000,9,must(q));cost+=c
        z.append([q.hex(),t,c])
    return a,z,cost
def screen(qs,n,name,count=5):
    begin=time.monotonic();jobs=[];ch=defaultdict(list)
    for q in qs:
        opts=gate(q,count)[:count+1]
        if len(q)==6 and group(q)=='H9' and cell(q[3])=='G7':
            opts=list(dict.fromkeys([*opts,*pos('G8 J10 I10 I8')]))
        for b in opts:
            a=q+bytes([b])
            if reply_mask(a)is not None:jobs.append(a)
    print('screen',len(qs),len(jobs),flush=True)
    examples={}
    with mp.get_context('fork').Pool(n)as pool:
        for a,z,c in pool.imap_unordered(scorejob,jobs,chunksize=1):
            m=reply_mask(a)
            score=(sum(not e[1] for e in z),m.bit_count()if m.bit_count()<3 else 4,c,a)
            for h,t,ticks in z:
                if t:examples[h]=[h,t,ticks]
            ch[a[:-1]].append(score)
    ops=[];data={}
    for q in qs:
        v=sorted(ch[q]);data[q.hex()]=[[e[0],e[1],e[2],e[3][-1]] for e in v]
        if v:
            ops.append(v[0][-1])
    print('picked',len(ops),Counter(min(v)[0]for v in ch.values()if v),len(examples),round(time.monotonic()-begin,2),flush=True)
    dump(OUT/('screen'+name+'.json.gz'),data)
    dump(OUT/('patch-sample'+name+'.json.gz'),list(examples.values()))
    return ops
if __name__=='__main__':
    doc=report(sys.argv[1]);n=int(sys.argv[2]);name=sys.argv[3]
    qs=ordered(doc)
    moves=screen(qs,n,name)
    wave(moves,n,name)
