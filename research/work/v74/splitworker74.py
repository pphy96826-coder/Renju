"""Independent alternatives at one exact Black decision. Never a publisher."""
from drive74 import *
import rapid74
import hashlib
class OneMove(Rapid):
    def solve(self,p,end):
        b=self.choice
        require(b not in p and 0<=b<225 and V.in_area(b,p),'invalid split move')
        pin=self.pins.get(board(p))
        if pin and pin[0]!=b:return
        self.counts['split_candidates']+=1
        # The first move is fixed. The normal referee, force and rank tests still apply.
        d=self.tryaction(p,b,12)
        if not d:return
        if d.get('terminal'):return ('t',b)
        a=p+bytes([b]);ws=d['ws']
        require(len(ws)==len(set(ws))==8 and set(d['miss'])<=set(ws),'split order')
        todo=[a+bytes([w]) for w in d['miss'] if not self.lookup(a+bytes([w]))]
        self.counts['split_missing']+=len(todo)
        for j,q in enumerate(todo):
            remaining=end-time.monotonic()
            if remaining<.09:break
            until=min(end,time.monotonic()+max(.09,remaining/(len(todo)-j)))
            if self.shallow:
                self.probe70(q,until)
            else:
                t=self.visit(q,until,None,[],1)
                if t:self.memo[rt(q)]=t
        kids={w:self.lookup(a+bytes([w])) for w in ws}
        if not all(kids.values()):return
        self.counts['split_win']+=1
        return ('g',b,tuple(ws),kids)
def init():
    rapid74.Rapid=OneMove
    rapid74.initworker()
def run(spec):
    h,b,seconds,shallow=spec
    w=rapid74.worker
    w.choice=b;w.shallow=shallow
    p=bytes.fromhex(h)
    doc=w.rapid(p,seconds)
    doc['split_b']=b
    require(all(not (a[:-2]==h and int(a[-2:],16)!=b) for a,ws,v,miss in doc['edges']),'wrong first move')
    for q,r in doc['records']:
        if q==h:
            require(r[0] in ('g','t') and r[1]==b,'wrong root')
    return doc

def fingerprint(d):
    # Exclude elapsed times, cache and query counters.
    raw=js([d[k] for k in ['p','split_b','closed','records','edges']])
    return hashlib.sha256(raw.encode()).hexdigest()
def bench():
    f,qs=baseline()
    current=read(D74/'deep2/scores.json')
    cases=[]
    for r in current['rows']:
        if not 8<=len(bytes.fromhex(r['p']))<=18 or len(r['opts'])<4:continue
        cases.append([(r['p'],o['b'],35,True) for o in r['opts'][:4]])
    cases=cases[:12]
    print('COMPARE_MOVES',len(cases),[c[0][0] for c in cases],flush=True)
    observed=[]
    # Block on each parent. Each timed unit is one four-way Black choice.
    # Workers stay up for all rounds. All candidates use the same node limits.
    with mp.get_context('fork').Pool(4,initializer=init) as pool:
        for mode in (1,4,4,1):
            results=[];timings=[]
            for candidates in cases:
                t=time.monotonic()
                z=pool.map(run,candidates,chunksize=4 if mode==1 else 1)
                timings.append(time.monotonic()-t);results+=z
            hashes=[fingerprint(d) for d in results]
            row=dict(workers=mode,seconds=sum(timings),timings=timings,hashes=hashes,
                candidates=len(results),closed=sum(d['closed']for d in results),
                records=sum(len(d['records'])for d in results))
            print('COMPARE_SPLIT',mode,row['seconds'],row['candidates'],row['closed'],row['records'],flush=True)
            observed.append(row)
        jobs=[(h,b,3,False) for c in cases[:2] for h,b,_,_ in c]
        deep=pool.map(run,jobs)
        print('DESCENT',len(deep),sum(len(d['edges']) for d in deep),sum(len(d['records']) for d in deep),flush=True)
    equal=[k for k in range(len(hashes)) if len(set(r['hashes'][k] for r in observed))==1]
    print('EQUAL',len(equal),len(hashes),flush=True)
    atomic(D74/'splitbench.json',dict(measurements=observed,matched=len(equal),cases=cases))
if __name__=='__main__':bench()
