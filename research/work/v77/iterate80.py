from net80 import *
from collections import defaultdict
def select(g,turn):
    choices={};pressure={};seen={};use=Counter()
    def walk(k,q,cost):
        if cost>20 or k in g.reach or len(q)>=32:return
        if k in seen and seen[k]<=cost:return
        seen[k]=cost
        options=g.choices.get(k,[])
        def rate(a):
            arc,holes=a
            v=[g.val(i)for i in holes]
            conflict=sum(s<50 for s in v)
            gain=sum(1 for i in holes if i in g.choices and min([len(v)for _,v in g.choices[i]]+[20])==1)
            return (conflict*12+len(v)+.3*sum(min(g.trials[i],5)for i in holes)-.25*gain-.65*sum(s>1400 for s in v),-sum(v)/max(1,len(v)))
        ordered=sorted(options,key=rate)
        if options and len(q)==4 and rate(ordered[0])[0]<6:costQ=cost+9
        else:costQ=cost+(3 if options and len(q)>4 else 0)
        choices[k]=q;pressure[k]=costQ
        for i,(arc,holes)in enumerate(ordered[:(4 if len(q)==4 else 2)]):
            if len(holes)>11 and i:continue
            c=cost+1.6*i+min(9,max(0,len(holes)-1)*1.15)+int(any(g.val(j)<0 for j in holes))*7
            for z,v in holes.items():use[z]+=1;walk(z,v,c)
    for k,q in g.open.items():walk(k,q,-min(2,g.weights[k]-1))
    def score(k):
        val=g.val(k);n=g.trials[k]
        return (pressure[k]+min(8,n)*2.8+(-2 if val>2500 else 20 if val<0 else 7 if val<240 else 0)-min(use[k]/2,2),-val,k)
    return [choices[k] for k in sorted(choices,key=score)]
def grade_many(g,pool,rec,qs,limit,b=115000):
    jobs=[(q,5,1000,b)for q in qs if code(q)not in g.rk and len(q)<26][:limit]
    rows=dict(pool.imap_unordered(start_worker,jobs))
    rec['rk'].update(rows);g.rate(rows)
def direct(job):
    q,b,d,budget,mode=job
    t,r=deep(q,min(35-len(q),d),budget,lock=b,width=9,quiet=8,prep=3,mode=mode,replay=4000000)
    return q.hex(),t if t and guard(q,t)else None,0
def one(g,pp,ev,i,scope=480):
    tag='turn%03d'%i;start=time.monotonic()
    rec=dict(tag=tag,visits=[],edges=[],witnesses=[],rk={})
    def log(*a):print(tag,round(time.monotonic()-start,1),*a,flush=True)
    qs=select(g,i)
    grade_many(g,ev,rec,qs,scope)
    qs=select(g,i)
    log('choice',len(qs),len(rec['rk']),Counter(len(q)for q in qs))
    opts=[];forced=[];short=[];seen=set();tests=[]
    for q in qs:
        k=code(q)
        if g.val(k)<-80 and i%6!=5:continue
        bsr=g.ranking(q)
        if len(q)>4 and g.trials[k]==0 and g.val(k)>=150 and not g.choices.get(k)and len(tests)<scope:
            tests.append((q,bsr[0]if bsr else -1,25,980000,9))
        bs=list(dict.fromkeys(bsr+gate(q,11)))
        if must(q)>=0:bs=[must(q)]
        n=0
        for b in bs:
            if b in q:continue
            a=q+bytes([b]);j=code(a)
            if (k,j)in g.scanned or (k,j)in seen:continue
            seen.add((k,j))
            m=legal(a)
            if m is None:continue
            if m.bit_count()<=1:forced.append(a)
            elif len(a)<=29:opts.append(a)
            n+=1
            if n>=(2 if not g.trials[k] else 1):break
        if n or not g.trials[k]:
            rec['visits'].append(q.hex());g.trials[k]+=1
        if len(opts)+len(forced)>=scope:break
    log('options',len(opts),len(forced),len(tests))
    def edge(a,z,f=False):
        rec['edges'].append((a.hex(),z,f));g.op(a,z,tag,f)
    def include(h,t,c):
        q=bytes.fromhex(h);g.add(q,t,tag);g.tried.add(code(q));rec['witnesses'].append((h,t,0))
    pending={}
    forced_exp=[]
    for a in forced:edge(a,None,True)
    for a,z in pp.imap_unordered(widen,opts):
        # Failed guesses are remembered but never considered closed.
        if (not z or z['misses']>=14):
            bs=g.ranking(a[:-1])
            if len(forced_exp)<24 and bs and a[-1]==bs[0] and g.val(code(a[:-1]))>=400:
                forced_exp.append(a);edge(a,None,True)
            else:edge(a,None)
        else:edge(a,z)
    for h,t,c in pp.imap_unordered(direct,tests):include(h,t,c)
    g.refresh()
    log('after-probe',len(forced_exp),sum(bool(t)for _,t,_ in rec['witnesses']),g.stats()[:2])
    for a in forced_exp+forced+opts:
        k=code(a[:-1]);e=g.edges[k].get(code(a))
        if k in g.reach or not e:continue
        for v,q in e.holes.items():
            if v not in g.reach and v not in g.tried and v not in g.choices:pending[v]=q
    for h,t,c in pp.imap_unordered(patch,pending.values(),chunksize=3):include(h,t,c)
    g.refresh()
    log('quick',len(pending),sum(bool(t)for _,t,_ in rec['witnesses']),g.stats()[:2])
    qs=select(g,i)
    repair=[q for q in qs if len(q)>4 and code(q)not in g.choices and g.trials[code(q)]==0]
    grade_many(g,ev,rec,repair,scope)
    tests=[]
    for q in repair[:scope]:
        k=code(q);bs=g.ranking(q)
        if g.val(k)<0:continue
        tests.append((q,bs[0]if bs else -1,25,1370000,9))
    for h,t,c in pp.imap_unordered(direct,tests):include(h,t,c)
    g.refresh()
    save(tag,rec)
    log('done',len(tests),g.stats())
    return rec
def main(start,end,n,size):
    s=time.monotonic()
    with mp.get_context('fork').Pool(n)as pp,mp.get_context('fork').Pool(22)as ev:
        g=Graph().load()
        print('loaded',g.stats(),flush=True)
        claimed=set()
        for f in P.glob('receipt*.json'):
            claimed.update(bytes.fromhex(h)for h in read(f)['claims'])
        for i in range(start,end):
            if (P/'pause').exists() or not g.open or shutil.disk_usage(P).free<4*1024**3:break
            if (P/('turn%03d.json.gz'%i)).exists():continue
            for f in sorted(P.glob('addon*.json.gz')):
                if f.name not in g.access:g.update(read(f));g.access[f.name]=1;g.refresh()
            one(g,pp,ev,i,size)
            new=[q for q in g.d if code(q)in g.reach and q not in claimed]
            if new:
                label='t%03d'%i
                g.export(label,new);claimed.update(new)
                with open('check80-'+label+'.log','w')as out:subprocess.Popen([sys.executable,'-Bu','check80.py',label],stdout=out,stderr=out,start_new_session=True)
            print('TIME',round(time.monotonic()-s,1),flush=True)
        ev.close();ev.join()
if __name__=='__main__':main(*map(int,sys.argv[1:]))
