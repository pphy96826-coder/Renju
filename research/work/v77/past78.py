"""Open historical high-fanout lines that the narrow planner rarely visits."""
from cohort78 import *
def base78(q):
    return q.startswith(pos('H8 G9 G7 I9 F7 I8 F9')) or q.startswith(pos('H8 G9 G7 I9 F7 I8 F8 F9 H9 G8 I6')) or q.startswith(pos('H8 H9 I9 J8 G7')) or q.startswith(pos('H8 H9 I9 G7 J10')) or q.startswith(pos('H8 H9 I9 I8 G10')) or q.startswith(pos('H8 H9 I9 J8 J10')) or q.startswith(pos('H8 H9 I9 J10 G8'))
def planner(d,rk):
    roots=set(dependencies(d));act=defaultdict(list);qs={}
    for h,ws in d['gaps'].items():
        a=bytes.fromhex(h)
        if a[:4] in roots and base78(a):act[colored(a[:-1])].append((a,ws))
    def walk(q,weight):
        if len(q)>24 or weight>10:return
        if qs.get(q,100)<=weight:return
        qs[q]=weight
        opts=act.get(colored(q),[])
        def score(r):
            a,ws=r
            return sum(8 if value(rk,a+bytes([w]))<0 else 1 for w in ws)
        for i,(a,ws) in enumerate(sorted(opts,key=score)[:2]):
            if len(ws)>24:continue
            for w in ws:walk(a+bytes([w]),weight+i*3+1+int(len(ws)>4))
    for h,ws in d['gaps'].items():
        a=bytes.fromhex(h)
        if a[:4] not in roots or not base78(a):continue
        if len(a)==5 or a==pos('H8 G9 G7 I9 F7 I8 F9') or a==pos('H8 G9 G7 I9 F7 I8 F8 F9 H9 G8 I6'):
            for w in ws:walk(a+bytes([w]),0)
    return sorted(qs,key=lambda q:(qs[q],len(q),-value(rk,q)))
def run(n,count):
    ranks={}
    for path in sorted(OUT.glob('rank*.json.gz')):
        data=read(path)
        if isinstance(data,dict):ranks.update(data)
    used=set()
    start=time.monotonic()
    with mp.get_context('fork').Pool(n)as pool,mp.get_context('fork').Pool(18)as evalpool:
        for step in range(count):
            s=read(OUT/'status78.json');d=report(s['snapshot']);tag='past78%02d'%step
            if not s['remaining'] or (OUT/'pause-cohort').exists():break
            for p in sorted(OUT.glob('rankcoh*.json.gz'))[-6:]:ranks.update(read(p))
            qs=planner(d,ranks)
            update_ranks(ranks,qs,evalpool,tag,340)
            acts={};fresh=[];hits={};reopen=[]
            for q in qs:
                moves=[must(q)]if must(q)>=0 else list(dict.fromkeys(grades(ranks,q)+guided78.lookup(q)+gate(q,3)))
                if value(ranks,q)<-100:continue
                for j,b in enumerate(moves[:3 if len(q)<=10 else 2]):
                    a=q+bytes([b])
                    if a in used or a.hex() in d['gaps']:continue
                    m=reply_mask(a)
                    if m is None:continue
                    acts[a]=list(bits(m));used.add(a)
                    if j==0 or len(q)<=8:reopen.append(a)
                    if len(acts)>=155:break
                if len(acts)>=155:break
            print('START',tag,s['snapshot'],len(qs),len(acts),Counter(seq(a[3:5])for a in acts),flush=True)
            if not acts:
                time.sleep(18)
                continue
            def add(q,t):
                if not t or not guard(q,t):return False
                hits.setdefault(q,t);return True
            keep=[]
            work=set()
            for a,guide in pool.imap_unordered(probe,list(acts)):
                if guide and guide['misses']<16:
                    ex=dict(guide['exceptions'])
                    for w in acts[a]:
                        q=a+bytes([w])
                        if not add(q,ex.get(w,guide['guide'])):work.add(q)
                elif len(acts[a])<=1 or a in reopen:
                    for w in acts[a]:work.add(a+bytes([w]))
                else:continue
                keep.append(a)
            for h,t,c in pool.imap_unordered(weak,work,chunksize=3):
                if t:add(bytes.fromhex(h),t)
            def save(sfx):
                rows=[[a.hex(),None,tag] for a in keep]+[[q.hex(),t,tag]for q,t in hits.items()]
                dump(OUT/('incomingdoc'+tag+sfx+'.json.gz'),dict(claims=[],proofs=rows))
            save('a')
            groups=defaultdict(list)
            for a in keep:
                for w in acts[a]:
                    q=a+bytes([w])
                    if q not in hits:groups[a].append(q)
            rest=[q for a,ls in sorted(groups.items(),key=lambda x:len(x[1]))if len(ls)<=24 for q in ls][:245]
            update_ranks(ranks,rest,evalpool,tag+'b',250)
            for j in range(2):
                jobs=[]
                for q in rest:
                    if q in hits or value(ranks,q)<-10:continue
                    bs=grades(ranks,q)
                    b=must(q) if must(q)>=0 or j>=len(bs) else bs[j]
                    jobs.append((q,b,25,9,1800000,3))
                for h,t,r in pool.imap_unordered(search,jobs):
                    if t:add(bytes.fromhex(h),t)
            save('b')
            print('END',tag,len(keep),len(work),len(hits),len(rest),sum(q in hits for q in rest),round(time.monotonic()-start,1),flush=True)
        evalpool.close();evalpool.join()
if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]))
