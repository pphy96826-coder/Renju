from long78.locked import *
def safegrade(arg):
    try:return grade(arg)
    except (RuntimeError,TimeoutError,ValueError):
        try:begin()
        except Exception:pass
        return arg[0].hex(),[]
def choose(d):
    roots=set(dependencies(d)); near=shortlist(d,2)
    qs={k:q for k,q in near.items()if len(q)<=10}
    for h,ws in d['gaps'].items():
        a=bytes.fromhex(h)
        if len(a)==5 and a[:-1] in roots and (len(ws)<=4 or must(a[:-1])>=0 or seq(a[3:]) in ['F6 H7','F6 H6']):
            for w in ws:
                q=a+bytes([w]);qs[canon(q)[0]]=q
    return qs
def main(name,tag,n):
    start=time.monotonic();d=report(name);qs=choose(d)
    print('qs',len(qs),Counter(group(q) for q in qs.values()),flush=True)
    with mp.get_context('fork').Pool(min(n,30),initializer=begin)as pool:
        ranks=dict(pool.imap_unordered(safegrade,[(q,4,1750,260000)for q in qs.values()if must(q)<0]))
        pool.close();pool.join()
    dump(OUT/('ranks'+tag+'.json.gz'),ranks)
    print('ranks',len(ranks),time.monotonic()-start,flush=True)
    out=[];fails=[]
    with mp.get_context('fork').Pool(n)as pool:
        for stage,(idx,depth,mode,cap,p) in enumerate([(0,25,9,2400000,3),(1,25,9,2200000,3),(2,25,9,1900000,3),(0,29,1,4700000,3)]):
            jobs=[]
            for k,q in qs.items():
                pri=list(dict.fromkeys([r[0]for r in ranks.get(q.hex(),[])]+lookup(q)+gate(q,4)))
                if must(q)>=0:pri=[must(q)]
                if idx<len(pri):jobs.append((q,pri[idx],depth,mode,cap,p))
            for h,t,r in pool.imap_unordered(search,jobs):
                if t:out.append([h,t,r['ticks']]);qs.pop(canon(bytes.fromhex(h))[0])
                else:fails.append((stage,h,r['first'],r['refute'],r['cutoff']))
            dump(OUT/(tag+'.json.gz'),out);dump(OUT/(tag+'f.json.gz'),fails)
            print(stage,len(jobs),len(out),Counter(group(bytes.fromhex(x[0]))for x in out),time.monotonic()-start,flush=True)
if __name__=='__main__':main(sys.argv[1],sys.argv[2],int(sys.argv[3]))
