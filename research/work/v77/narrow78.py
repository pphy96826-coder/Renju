from cohort78 import *
def run(first,spec,tag,n):
    rank={}
    start=time.monotonic()
    doc=report(first);roots=[pos("H8 H9 I9 "+s)for s in spec];candidates={};old={}
    for h,ws in doc['gaps'].items():
        a=bytes.fromhex(h)
        if any(a.startswith(r)for r in roots):old[a]=ws
    def add(q,t):
        if t and guard(q,t):candidates.setdefault(colored(q),[q.hex(),t,tag])
    def save(i):
        dump(OUT/('incomingdoc'+tag+'%02d.json.gz'%i),dict(claims=[],proofs=list(candidates.values())))
        candidates.clear()
    with mp.get_context('fork').Pool(n)as pool,mp.get_context('fork').Pool(14)as evalpool:
        todo={r+bytes([w])for r in roots for w in old.get(r,[])}
        for i in range(10):
            if not todo:break
            latest=report(read(OUT/'status78.json')['snapshot'])
            if not any(a[:4]in dependencies(latest)for a in roots):break
            update_ranks(rank,todo,evalpool,tag+'%02d'%i,180)
            print(i,'pending',len(todo),[(seq(q[3:]),value(rank,q)) for q in sorted(todo)[:8]],flush=True)
            jobs=[]
            for q in sorted(todo,key=lambda p:-value(rank,p)):
                if value(rank,q)<10:continue
                picks=grades(rank,q)
                if not picks:picks=gate(q,3)
                if must(q)>=0:picks=[must(q)]
                for b in list(dict.fromkeys(picks))[:(3 if len(todo)<25 else 2)]:
                    a=q+bytes([b]);m=reply_mask(a)
                    if m is None:continue
                    jobs.append((a,list(bits(m))))
                if len(jobs)>=90:break
            targets={a+bytes([w])for a,ws in jobs for w in old.get(a,ws)}
            for a,ws in jobs:candidates.setdefault(colored(a[:-1])+bytes([a[-1]]),[a.hex(),None,tag])
            for h,t,c in pool.imap_unordered(weak,targets,chunksize=2):add(bytes.fromhex(h),t)
            rest=[p for p in targets if colored(p)not in candidates]
            update_ranks(rank,rest,evalpool,tag+'%02db'%i,180)
            for j in range(2):
                probes=[]
                for p in rest[:230]:
                    if colored(p) in candidates or value(rank,p)<0:continue
                    bs=grades(rank,p);b=must(p)if must(p)>=0 or j>=len(bs)else bs[j]
                    probes.append((p,b,23,9,2200000,3))
                for h,t,c in pool.imap_unordered(search,probes):
                    add(bytes.fromhex(h),t)
            todo=set();by=defaultdict(list)
            for a,ws in jobs:
                missing=[a+bytes([w]) for w in old.get(a,ws) if colored(a+bytes([w]))not in candidates]
                if len(a)<=11:print(seq(a[3:]),len(missing),seq(p[-1] for p in missing[:8]),flush=True)
                by[a[:-1]].append(missing)
            for q,plans in by.items():
                if not min(plans,key=len):continue
                for line in plans:
                    if len(line)<=8:todo.update(line)
            print('wave',len(targets),len(rest),len(todo),time.monotonic()-start,flush=True)
            save(i)
        evalpool.close();evalpool.join()
if __name__=='__main__':
 run('coh051',['I8 G10 H10 G7 F6 G9 G8 F10','I8 G10 H10 G7 F6 G9','I8 G10 G9 J10 K11 H10','I8 G10 G9 G7 F6 H10 F10 G11','I8 G10 G9 G7 F6 H10 I10 G11','I8 G10 G9 G7 F6 H10 J10 G11','I8 G10 H10 J10 K11 G9 G11 E8','I8 G10 H10 J10 K11 G9 G8 F10','I8 G10 H10 J10 K11 G9 G7 G12','I8 G10 H10 J10 K11 G9 G7 E11','I8 G10 H10 J10 K11 G9 G7 F10'],'narrow78',100)
