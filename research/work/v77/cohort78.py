"""Search upper actions in batches using a pass only to predict physical continuations."""
from resident78 import *
from long78.strong import safegrade,search
import ctypes as C, subprocess, os, shutil
from pathlib import Path

@lru_cache(None)
def native():
    f=C.CDLL(str(HERE/'quiet78/g11/probe.so')).probe
    f.argtypes=[C.c_char_p]+[C.c_int]*5
    f.restype=C.c_char_p
    return f
def probe(a):
    x=native()(a,len(a),25,350000,54000,2)
    if not x:return a,None
    return a,json.loads(x)
def weak(q):
    t,c=query(q,min(17,35-len(q)),58000,9,must(q))
    if not t:
        t,z=query(q,min(19,35-len(q)),260000,12,must(q));c+=z
    return q.hex(),t,c
def start_worker(job):
    global ready
    try:
        if not globals().get('ready'):begin();ready=True
        return safegrade(job)
    except Exception:return job[0].hex(),[]
def evaluation(v):
    try:return int(v)
    except (TypeError,ValueError):
        if str(v).startswith('+M'):return 9000-int(v[2:])
        if str(v).startswith('-M'):return -9000+int(v[2:])
        return 0
def grades(rk,q):
    return [r[0] for r in rk.get(q.hex(),[]) if len(r)>=2]
def value(rk,q):
    rows=rk.get(q.hex())
    if not rows:return 340
    return max(evaluation(r[1]) for r in rows)
def load_add(g,name):
    for h,t,*_ in report(name):
        if t:g.add(bytes.fromhex(h),t,name)
def import_doc(g,name):
    data=report(name)
    for h,t,k in data['proofs']:
        p=bytes.fromhex(h)
        if t:g.add(p,t,k)
        else:g.opt(p,k)
    return {bytes.fromhex(h) for h in data['claims']}
def pick(g,ranks,roots,turn,skip):
    # Pick shallow alternatives as well as the strongest reply of each selected line.
    choices={};seen={}
    def walk(q,pressure):
        key=colored(q)
        if pressure>13 or seen.get(key,100)<=pressure or g.proof(q):return
        seen[key]=pressure
        actions=g.choices(q)
        choices[q]=pressure
        if not actions:return
        def children(a):return [a+bytes([w])for w in g.gaps[a]]
        def rate(a):
            ch=children(a)
            score=sum(12 if value(ranks,p)<0 else 3 if value(ranks,p)<180 else .25 if value(ranks,p)>2000 else 1 for p in ch)
            return (score,len(ch),a)
        ordered=sorted(actions,key=rate)
        for i,a in enumerate(ordered[:4 if len(q)<8 else 2]):
            ch=children(a)
            cost=pressure+2*i+(1 if len(ch)>1 else 0)+(2 if len(ch)>5 else 0)
            if len(ch)>21 and must(q)<0:continue
            for p in ch:walk(p,cost)
    for q in sorted(roots):walk(q,0)
    def rate(q):
        v=value(ranks,q);n=skip.get(colored(q),0)
        return (choices[q]+min(n,8)*2+(-4 if v>1200 else 18 if v<0 else 6 if v<200 else 0)+int(group(q)in ('H9','G9'))*3+(2 if len(q)>14 else 0),-v,q)
    return sorted(choices,key=rate)
def update_ranks(ranks,qs,evalpool,tag,n):
    jobs=[(q,4,900,140000)for q in qs if q.hex()not in ranks and must(q)<0 and len(q)<=26][:n]
    if not jobs:return
    result=dict(evalpool.imap_unordered(start_worker,jobs));ranks.update(result)
    dump(OUT/('rank'+tag+'.json.gz'),result)
    print('RANK',tag,len(result),sum(bool(z) for z in result.values()),flush=True)
def solve_round(g,ranks,roots,pool,evalpool,skip,turn,tag):
    start=time.monotonic()
    qs=pick(g,ranks,roots,turn,skip)
    update_ranks(ranks,qs,evalpool,tag,380)
    qs=pick(g,ranks,roots,turn,skip)
    selected=[];seen=set();forced=[];immediate=[]
    for q in qs:
        key=colored(q);index=skip.get(key,0)
        if len(q)>30 or value(ranks,q)<-100 and turn%5!=4:continue
        candidates=grades(ranks,q)+guided78.lookup(q)+gate(q,10)
        if must(q)>=0:candidates=[must(q)]
        picks=0
        for b in dict.fromkeys(candidates):
            a=q+bytes([b])
            if a in g.gaps or a in seen:continue
            m=reply_mask(a)
            if m is None:continue
            seen.add(a)
            if not m:immediate.append(a)
            elif m.bit_count()==1:forced.append(a)
            elif len(a)<=29:selected.append(a)
            picks+=1
            if picks>=(2 if len(q)<=8 and index==0 else 1):break
        skip[key]=index+1
        if len(selected)+len(forced)>=435:break
    print('PROBE',tag,len(qs),len(selected),len(forced),len(immediate),Counter(group(a) for a in selected),flush=True)
    live=[];data={};trials={};pending={}
    def cover(q,t):
        if t and guard(q,t):
            k=quickcanon(q)[0]
            data.setdefault(k,(q.hex(),t,0));g.add(q,t,tag)
    for a,z in pool.imap_unordered(probe,selected):
        if not z or z['misses']>10:continue
        live.append(a);ex=dict(z['exceptions']);gd=z['guide']
        for w in bits(reply_mask(a)):
            q=a+bytes([w])
            if not g.proof(q):cover(q,ex.get(w,gd))
    # A failed guide search is not a refutation. Force expansion of highly rated moves.
    for a in selected:
        if len(pending)>=9600:break
        if a in live:continue
        q=a[:-1];bs=grades(ranks,q)
        if (bs and a[-1]==bs[0] and value(ranks,q)>400) or len(q)==4 and turn%2==1:
            live.append(a)
            for w in bits(reply_mask(a)):
                p=a+bytes([w]);k=quickcanon(p)[0]
                if k not in g.trials and not g.proof(p):pending[k]=p
    for a in forced:
        for w in bits(reply_mask(a)):
            p=a+bytes([w]);k=quickcanon(p)[0]
            if k not in g.trials and not g.proof(p):pending[k]=p
    for h,t,c in pool.imap_unordered(weak,pending.values(),chunksize=2):
        p=bytes.fromhex(h)
        if not t:g.trials.add(quickcanon(p)[0])
        else:cover(p,t)
    acts=live+forced+immediate
    for a in acts:g.opt(a,tag)
    refresh(g)
    print('GUIDES',tag,len(live),len(pending),len(data),round(time.monotonic()-start,1),flush=True)
    fix={}
    for a in sorted(acts,key=lambda a:(len(g.gaps[a]),group(a)in ('H9','G9'),len(a))):
        if len(g.gaps[a])>5 or g.proof(a[:-1]):continue
        for w in g.gaps[a]:
            p=a+bytes([w]);fix.setdefault(quickcanon(p)[0],p)
        if len(fix)>=340:break
    update_ranks(ranks,list(fix.values()),evalpool,tag+'b',340)
    jobs=[]
    for p in fix.values():
        if value(ranks,p)<0:continue
        bs=grades(ranks,p)
        lock=must(p) if must(p)>=0 or not bs else bs[0]
        jobs.append((p,lock,25,9,1550000,3))
    success=0
    for h,t,r in pool.imap_unordered(search,jobs):
        if t:cover(bytes.fromhex(h),t);success+=1
    dump(OUT/('wave'+tag+'.json.gz'),list(data.values()))
    dump(OUT/('opts'+tag+'.json.gz'),[a.hex()for a in acts])
    refresh(g)
    print('CLOSE',tag,len(jobs),success,len(data),len(acts),round(time.monotonic()-start,1),flush=True)

def main(n,max_rounds):
    import resident78
    resident78.begin_at=time.monotonic()
    install()
    with mp.get_context('fork').Pool(n)as pool,mp.get_context('fork').Pool(24)as evalpool:
        g=load()
        ranks={}
        for key in ('ranks78','ranks78b','ranks78c','rankst78f'):ranks.update(report(key))
        for path in sorted(OUT.glob('rankcoh*.json.gz')):ranks.update(read(path))
        for key in ['t78','t78b','t78c','t78d','t78e','t78f','solg11i8','solg11j9']:load_add(g,key)
        roots=set(dependencies(report('apply788')))-import_doc(g,'proof78f10a')
        for path in sorted(OUT.glob('audit78coh*.json')):
            roots.difference_update(bytes.fromhex(h)for h in read(path)['depths'])
        skip={};imported=set()
        for turn in range(max_rounds):
            if (OUT/'pause-cohort').exists() or shutil.disk_usage('.').free<4*1024**3:break
            tag='coh%03d'%turn
            if (OUT/(tag+'.json.gz')).exists():continue
            for path in sorted(OUT.glob('incoming*.json.gz')):
                if path.name in imported:continue
                name=path.name.split('.')[0]
                if name.startswith('incomingdoc'):import_doc(g,name)
                else:load_add(g,name)
                imported.add(path.name)
            refresh(g)
            targets={q for q in roots if not g.proof(q)}
            if targets==roots and turn>0:solve_round(g,ranks,targets,pool,evalpool,skip,turn,tag)
            doc=mark(g,tag)
            left=set(dependencies(doc))
            need(left<=roots,'missing input')
            new=roots-left
            if new:
                build(g,'claim78'+tag,new)
                subprocess.run(['bash','long78/audit.sh',tag,'80'],check=True)
                got=read(OUT/('audit78'+tag+'.json'))
                need(set(got['depths'])=={q.hex()for q in new} and got['unused']==0,'receipt mismatch')
            dump(OUT/('status78.json'),dict(snapshot=tag,remaining=len(left),complete=not left,verified=1554-len(left),groups=Counter(map(group,left))))
            print('VALIDATED',tag,1554-len(left),dict(Counter(map(group,left))),flush=True)
            roots=left
            if not left:break
        evalpool.close();evalpool.join()
if __name__=='__main__':main(int(sys.argv[1]),int(sys.argv[2]))
