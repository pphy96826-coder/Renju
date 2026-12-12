"""Candidate and evidence layer for a fixed width-eight reference. No v74 writes."""
from ledger import *
from pilot import summarize
from kill.api import search,verify,_digest
from reference import FIVE_AT
import time,sys,os,multiprocessing as mp,shutil
PINS={bytes.fromhex(k):v for k,v in read(HERE/'pins.json').items()}
def bind(p,token):
    r=dict(token,p=p.hex());r['sha256']=_digest(r);return r
def finished(p,w):
    W=mask(p[1::2])|(1<<w)
    return any(s&W==s for s,_ in FIVE_AT[w])
def prior(f):
    """Rollouts may plan using replayed intermediate files. Release must use audit.py."""
    bonus=defaultdict(dict)
    transfer=read(OUT/'transfer.json.gz')
    for j,groups in transfer['groups']:
        for s,m in groups:
            for w in bits(m):bonus[j][w]=f.st[s][1]
    pilot=read(OUT/'pilot.json.gz')
    for j,w,t,attempts,pid in pilot['results']:
        if t:bonus[j][w]=min(bonus[j].get(w,36),t['d'])
    return bonus
def try_chunk(task):
    j,p,ws,limit,budget=task
    cache=[];answered=[];stats=Counter()
    for w in ws:
        a=p+bytes([w]);locked=PINS.get(colored(a),-1)
        if finished(p,w):
            stats['white_win']+=1;continue
        # A copied template is only a hint. The replay walks the actual new prefix.
        for i,t in enumerate(cache):
            if locked>=0 and t['b']!=locked:continue
            if t['b']==w:continue
            candidate=bind(a,t)
            try:verify(a,candidate,limit,locked)
            except ValueError:continue
            stats['reused']+=1;answered.append([w,i]);break
        else:
            z=search(a,limit,budget,locked)
            need(not z['stats'].get('resource_error'),'internal solver error')
            stats.update(calls=1,ticks=z['stats']['ticks'],cutoff=int(z['stats']['cutoff']))
            if z['status']=='WIN':
                answered.append([w,len(cache)]);cache.append(z['token'])
    return [j,ws,cache,answered,dict(stats),os.getpid()]
def taskset(f,holes,limit=15,budget=50000):
    jobs=[]
    for j,m in holes.items():
        h=f.order[j];p=f.parents[h];frozen=f.ranks[h]
        todo=sorted(bits(m),key=lambda w:(frozen.index(w)if w in frozen else 9,w))
        # Fair across parents. A conclusive proof at a short list can unlock a parent.
        for n in range(0,len(todo),32):
            jobs.append((n,len(todo),-len(p),j,p,todo[n:n+32],limit,budget))
    return [r[3:]for r in sorted(jobs)]
def check_task(r,limit=15):
    j,ws,tokens,answered,stats,pid=r
    p=F.parents[F.order[j]];wins={}
    need(len(ws)==len(set(ws)) and not set(ws)&set(p) and all(type(w)==int and 0<=w<225 for w in ws),'points')
    refs=set()
    for w,i in answered:
        need(w in ws and w not in wins and 0<=i<len(tokens),'proof mapping')
        a=p+bytes([w]);t=tokens[i]
        if i not in refs:
            need(t['p']==a.hex() and _digest(t)==t['sha256'],'unbound donor')
            refs.add(i)
        wins[w]=verify(a,bind(a,t),limit,PINS.get(colored(a),-1))['d']
    need(len(refs)==len(tokens) and stats.get('reused',0)+len(tokens)==len(wins)
         and stats.get('white_win',0)+stats.get('calls',0)+stats.get('reused',0)==len(ws),'incomplete receipts')
    return j,wins
def run(n):
    global F
    F=Origin()
    v=base(F);initial=prior(F);first,holes,_=inventory(F,v,initial)
    jobs=taskset(F,holes)
    print('QUEUE',len(jobs),first['total']['remaining'],flush=True)
    start=time.monotonic();total=Counter();pids=set();out=[]
    with mp.get_context('fork').Pool(n)as pool:
        for r in pool.imap_unordered(try_chunk,jobs,chunksize=1):
            total.update(r[4]);pids.add(r[-1]);out.append(r)
            total.update(answered=len(r[3]),requested=len(r[1]))
            if len(out)%1000==0:
                print('SWEPT',len(out),round(time.monotonic()-start,2),len(pids),dict(total),flush=True)
                need(shutil.disk_usage(HERE).free>1024**3,'disk')
        seconds=time.monotonic()-start
        print('REPLAY',len(out),round(seconds,2),len(pids),dict(total),flush=True)
        write(OUT/'sweep.json.gz',dict(source=SOURCE,limit=15,budget=50000,results=sorted(out,key=lambda x:(x[0],x[1])),workers=len(pids),seconds=round(seconds,3),counts=total))
        for j,wins in pool.imap_unordered(check_task,out,chunksize=2):
            initial[j].update(wins)
    res,left,_=inventory(F,v,initial)
    print('FINAL',dict(res['total']),flush=True)
    write(OUT/'post.json',res)
if __name__=='__main__':run(int(sys.argv[1]))
