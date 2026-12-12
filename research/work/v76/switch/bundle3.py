from complete import *
def make3(extra=()):
    docs=[]
    trials=read(ROOT/'trials3.json.gz')
    for file in extra:trials.extend(read(ROOT/file))
    for j,w,b,items,h,s in read(ROOT/'three.json.gz'):
        if not items:continue
        m=int(h,16)
        for jj,ww,bb,x,tok,cost in trials:
            if (j,w,b)==(jj,ww,bb) and tok and (m>>x)&1:
                m^=1<<x;items.append([tok,[x]])
        if m:continue
        d=max(t['d']for t,_ in items)+2
        docs.append([j,w,b,items,d])
        print(j,cells(w),cells(b),d,len(items),flush=True)
    need(docs,'no complete action')
    print('verified',check_complete(docs))
    write(ROOT/'full2.json.gz',docs)
if __name__=='__main__':make3(sys.argv[1:])
