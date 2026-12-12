"""Full White continuation transfer, without treating any remote point as equivalent.
Reachable starting position and all replies are checked with the deployed referees."""
from index45 import *
import closure43 as cl,coverage as C,rescue,zlib
BASE=moves('H8 G9 G7 I9 F7 F9 H9 E6 I6 H6')
BLACK=moves('I8')[0]
AFTER=BASE+bytes([BLACK])
HOME=A/'pu'
def donors():
    key=corekey();db=frozen()
    try:
        root,=[t for t in read(SNAP/'selected-proofs.json') if t['cap']==35 and t['path']==seq(BASE)]
        z=root['graph']['nodes'][0]
        require(z['black']==BLACK,'initial action')
        good=set(read(SNAP/'closure.json')['profiles']['4']['ids'])
        def parse(h,p):
            k,kind,raw=db.execute('select pos,kind,data from witness where profile=? and id=? and verified=1',(key,h)).fetchone()
            require(sha(board(p))==k and sha(key+k+raw)==h,'digest')
            x=json.loads(raw)
            if kind!='and':return x
            require(h.hex() in good,'incomplete donor')
            a=p+bytes([x['black']])
            e,miss,groups=db.execute('select exclude,missing,lines from zone where profile=? and pos=?',(key,sha(board(a)))).fetchone()
            require(integer(e)==bits(x['order']) and not integer(miss),'gap')
            subs={};lines=json.loads(zlib.decompress(groups))
            for w,child in x['children'].items():
                t=parse(bytes.fromhex(child),a+bytes([int(w)]))
                if 'vcf' in t:lines.append([t['vcf'],hex(1<<int(w))])
                else:subs[w]=t
            return dict(black=x['black'],groups=lines,subs=subs)
        src={str(w):parse(h,AFTER+bytes([w])) for w,h in db.execute('select white,child from edge where parent=?',(bytes.fromhex(root['digest']),))}
        require(set(src)==set(map(str,z['order'])),'order')
        return src
    finally:db.close()
def compile_doc(q,t):
    nodes=[]
    def rec(p,item):
        i=len(nodes);nodes.append(None)
        if 'subs' not in item:nodes[i]=item;return i
        b=item['black'];a=p+bytes([b]);kids={}
        for w,u in item['subs'].items():
            kids[str(w)]=rec(a+bytes([int(w)]),u)
        for line,m in item['groups']:
            for w in points(int(m,16)):
                require(str(w) not in kids,'overlap')
                kids[str(w)]=len(nodes);nodes.append(dict(vcf=list(line)))
        require(set(map(int,kids))==set(range(225))-set(a),'missing White')
        nodes[i]=dict(black=b,white=kids);return i
    rec(q,t)
    return dict(path=list(q),nodes=nodes,cap=35,scope='all empty White points, no pass, 35 total plies, local continuation')
class Transfer:
    def __init__(self):
        self.memo={};self.fail=set();self.stats=collections.Counter();self.limit=0
    def attempt(self,p,t):
        k=board(p)
        if k in self.memo:return self.memo[k]
        if (p,id(t)) in self.fail or len(p)>34 or not running() or time.monotonic()>=self.limit:return
        self.fail.add((p,id(t)))
        b=t['black']
        if b in p or not V.in_area(b,p) or (C.pins.get(k) and C.pins[k][0]!=b):return
        rs=check_action(C.judge,p,b)
        if rs is None:return
        if not rs:return dict(black=b,terminal='B five')
        if len(p)>32 or 'groups' not in t:return
        self.stats['nodes']+=1
        a=p+bytes([b])
        lines=list(dict.fromkeys([tuple(row[0]) for row in t['groups']]+[(m,) for m in V.fives(a)]))
        mask=C.cover(dict(path=a.hex(),order=[],lines=list(map(list,lines))))
        mask=rescue.rescue(mask)
        gaps=list(points(int(mask['missing'],16)))
        if len(gaps)>max(8,len(t['subs'])+3):return
        sub={}
        for w in sorted(gaps,key=lambda w:str(w) in t['subs']):
            q=a+bytes([w])
            orig=t['subs'].get(str(w))
            opts=([orig] if orig else [])+[x for x in t['subs'].values() if x is not orig]
            for v in opts:
                u=self.attempt(q,v)
                if u:sub[str(w)]=u;break
            else:return
        result=dict(black=b,groups=mask['hits'],subs=sub)
        self.memo[k]=result
        return result
def pack(obj,path):
    raw=gzip.compress(js(obj).encode(),compresslevel=3,mtime=0)
    f=path.with_suffix('.tmp')
    f.write_bytes(raw);f.replace(path)
    return sha(raw).hex()
def worker(args):
    slot,count,limit=args
    C.init();start=time.monotonic()
    stat=collections.Counter();rows=[]
    try:
        for w in jobs[slot::count]:
            if not running() or time.monotonic()-start>limit:break
            q=AFTER+bytes([w])
            record=HOME/(str(w)+'.json')
            if record.exists():continue
            require(w not in AFTER and not V.extends_white_five(q),'invalid target')
            tick=time.monotonic();finder=Transfer();finder.limit=min(start+limit,time.monotonic()+7)
            t=None;origin=None
            for ref in order:
                t=finder.attempt(q,src[ref])
                if t:origin=ref;break
            stat.update(finder.stats);stat['attempted']+=1
            result=dict(w=w,white=co(w),proof=False,elapsed=None)
            if t:
                doc=compile_doc(q,t)
                n=cl.verify(doc,False)
                raw=pack(t,HOME/(str(w)+'.json.gz'))
                result.update(proof=True,donor=co(int(origin)),nodes=n,sha256=raw)
                stat['candidate']+=1
            result.update(elapsed=round(time.monotonic()-tick,4))
            atomic(record,result);rows.append(result)
            if len(rows)%10==0:print(slot,dict(stat),round(time.monotonic()-start,1),flush=True)
        return stat
    finally:C.judge.close()
def main(seconds,workers):
    global src,jobs,order
    HOME.mkdir(exist_ok=True);src=donors()
    order=sorted(src,key=lambda k:len(compile_doc(AFTER+bytes([int(k)]),src[k])['nodes']))
    r=Referee()
    try:require(reachable(BASE,r,V.proof_pins(True)) and check_action(r,BASE,BLACK),'site')
    finally:r.close()
    p=HOME/'original.json'
    if not p.exists():
        checks={co(int(k)):cl.verify(compile_doc(AFTER+bytes([int(k)]),v),True) for k,v in src.items()}
        atomic(p,dict(path=seq(AFTER),checks=checks,source=sha(js(src).encode()).hex()))
    require(read(p)['source']==sha(js(src).encode()).hex(),'stale')
    jobs=sorted(set(range(225))-set(AFTER)-set(map(int,src)),key=lambda w:(V.rate(w,AFTER),-w),reverse=True)
    print('DONORS',read(p)['checks'],'JOBS',len(jobs),flush=True)
    with mp.get_context('fork').Pool(workers) as pool:
        results=pool.map(worker,[(i,workers,seconds) for i in range(workers)])
    print('DONE',dict(sum(results,collections.Counter())))
if __name__=='__main__':
    with (A/'extend.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        main(int(sys.argv[1]),int(sys.argv[2]))

