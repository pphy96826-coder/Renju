"""Give each unresolved parent a second pass using its remaining board budget."""
from sweep import *
import sweep
from cost.api import rank
from functools import partial
from mass import verify as check_lines
def augment(bonus,doc):
    for j,ws,cache,marks,stats,pid in doc['results']:
        for w,i in marks:bonus[j][w]=cache[i]['d']
def distances(f,h,vcf,bonus,won):
    j=f.ids[h];p=f.parents[h];dists={}
    for groups in vcf[j]:
        for i,d,m in groups:
            for w in bits(m):dists[w]=d
    dists.update(bonus.get(j,{}))
    for w in bits(ALL&~mask(p)&~mask(dists)):
        k=white_edge(p,w)
        leaf=f.leaf.get(k)
        if leaf is not None:dists[w]=f.rows[leaf][2]
        else:
            for z in f.choices.get(k,{}).values():
                if z in won:
                    dists[w]=won[z];break
    return dists
def schedule(f,v,holes,won,bonus):
    estimates={};excluded={}
    for j,left in holes.items():
        h=f.order[j];p=f.parents[h];a=p[:-1];k=colored(a)
        offers=[]
        for b,z in f.choices[k].items():
            covered=distances(f,z,v,bonus,won)
            fails={w:1 for w in bits(holes.get(f.ids[z],0))}
            offers.append(dict(b=b,covered=covered,failures=fails))
        refused={}
        options=rank(a,offers,locked=PINS.get(k,-1),current=p[-1],stalls=1,floor_slack=0,rejected=refused)
        found=next(((i,r)for i,r in enumerate(options) if r['b']==p[-1]),None)
        if found is None:
            excluded[j]=refused[p[-1]]
            continue
        idx,r=found
        need(set(r['todo'])==set(bits(left)),'ranking coverage')
        estimates[j]=[idx,r['cost'],r['missing']]
    # Preserve the full list of obligations, including other black lines, for the audit.
    tasks=taskset(f,{j:m for j,m in holes.items() if j in estimates},19,180000)
    tasks.sort(key=lambda t:(estimates[t[0]][0],estimates[t[0]][1],-len(t[1])))
    return tasks,excluded
def run_deep(n):
    f=Origin();sweep.F=f
    v=base(f);bonus=prior(f);augment(bonus,read(OUT/'sweep.json.gz'))
    first,holes,won=inventory(f,v,bonus)
    need(first['total']==read(OUT/'post.json')['total'],'wrong starting graph')
    jobs,excluded=schedule(f,v,holes,won,bonus)
    print('DEEP_QUEUE',len(jobs),sum(len(t[2])for t in jobs),len(excluded),flush=True)
    start=time.monotonic();total=Counter();pids=set();out=[]
    with mp.get_context('fork').Pool(n)as pool:
        for r in pool.imap_unordered(try_chunk,jobs,chunksize=1):
            total.update(r[4]);pids.add(r[-1]);out.append(r)
            total.update(answered=len(r[3]),requested=len(r[1]))
            if len(out)%200==0:
                print('ADVANCE',len(out),round(time.monotonic()-start,2),len(pids),dict(total),flush=True)
                need(shutil.disk_usage(HERE).free>1024**3,'disk')
        elapsed=round(time.monotonic()-start,3)
        print('REPLAY',elapsed,dict(total),flush=True)
        write(OUT/'deep.json.gz',dict(source=SOURCE,limit=19,budget=180000,results=sorted(out,key=lambda x:(x[0],x[1])),workers=len(pids),seconds=elapsed,counts=total,excluded=excluded))
        for j,wins in pool.imap_unordered(partial(sweep.check_task,limit=19),out,chunksize=1):
            bonus[j].update(wins)
    res,left,_=inventory(f,v,bonus)
    print('FINAL',dict(res['total']),flush=True)
    write(OUT/'deeper.json',res)
if __name__=='__main__':run_deep(int(sys.argv[1]))
