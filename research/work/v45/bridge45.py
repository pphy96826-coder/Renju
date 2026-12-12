"""Repair close defenses via a larger donor pool and direct all-reply proofs of inner gaps."""
from attest45 import *
from shape45 import fives,shapes
BRIDGE=A/'bridge'
def count(t):return 1+sum(count(v) for v in t.get('subs',{}).values())
def collect(t,p,nodes):
    k=bytes(sorted(p[::2]))
    if 'black' not in t:return
    nodes[k][t['black']].append(t)
    for w,z in t.get('subs',{}).items():collect(z,p+bytes([t['black'],int(w)]),nodes)
class Wide:
    def __init__(self,q):
        self.memo={};self.failed=set();self.hist=[];self.root=q;self.count=collections.Counter();self.dead=time.monotonic()+47
    def probe(self,p):
        if len(p)>34:return
        line=C.judge.ask(p,lines=[],search=True).get('vcf')
        if line and C.admissible(p,line,C.pins) and V.vcf_within(C.judge,p,line,35):
            return dict(vcf=line)
    def solve(self,p,inherited,level):
        k=board(p)
        if k in self.memo:return self.memo[k]
        if len(p)>34 or V.extends_white_five(p) or time.monotonic()>self.dead or not running():return
        t=self.probe(p) if not level else None
        if t:return t
        buckets=nodes.get(bytes(sorted(p[::2])),{})
        core=list(dict.fromkeys([x['black'] for x in inherited]+sorted(buckets,key=lambda b:min(count(x) for x in buckets[b]))))
        ops=[b for b,_,_ in shapes(p+bytes([225]))]
        opts=list(dict.fromkeys(fives(p)+ops+core))
        # If White threatens five, also test the forced defense.
        white=p[1::2];black=p[::2]
        swapped=bytes(y for pair in zip(white,black) for y in pair)
        threat=fives(swapped)
        if threat:opts=list(dict.fromkeys(threat+opts))
        pin=C.pins.get(k)
        for b in opts:
            if b in p or not V.in_area(b,p) or (pin and pin[0]!=b) or (k,b) in self.failed:continue
            if not running() or time.monotonic()>self.dead:break
            self.failed.add((k,b));rs=check_action(C.judge,p,b)
            if rs is None:continue
            if not rs:return dict(black=b,terminal='B five')
            if len(p)>32:continue
            a=p+bytes([b]);self.count['expanded']+=1
            templates=[x for x in inherited if x['black']==b]+buckets.get(b,[])
            lines=[[m] for m in fives(a)]
            active=collections.defaultdict(list)
            for tpl in templates:
                for t,v in tpl.get('groups',[]):
                    if t not in lines:lines.append(t)
                for w,v in tpl.get('subs',{}).items():
                    active[int(w)].append(v)
            if not lines and not templates and level>1:continue
            z=rescue.rescue(C.cover(dict(path=a.hex(),order=[],lines=lines[:25])))
            gaps=list(points(int(z['missing'],16)))
            if not level:self.hist.append(dict(black=co(b),count=len(gaps),first=[co(m) for m in gaps[:15]]))
            if len(gaps)>10:continue
            child={}
            for w in sorted(gaps,key=lambda w:w in active):
                u=self.solve(a+bytes([w]),active[w],level+1)
                if not u:break
                child[str(w)]=u
            if len(child)!=len(gaps):continue
            t=dict(black=b,groups=z['hits'],subs=child)
            self.memo[k]=t;return t
def one(w):
    fn=BRIDGE/(str(w)+'.json')
    if fn.exists():return
    C.init()
    try:
        q=AFTER+bytes([w]);solver=Wide(q)
        t=solver.solve(q,[],0)
        result=dict(w=w,white=co(w),proved=False,elapsed=round(time.monotonic()+47-solver.dead,3),stats=dict(solver.count),trace=solver.hist)
        if t:
            doc=compile_doc(q,t);n=cl.verify(doc,True)
            raw=pack(t,BRIDGE/(str(w)+'.json.gz'))
            result.update(nodes=n,sha256=raw,graph=sha(cl.js(doc)).hex(),proved=True)
        atomic(fn,result);print(co(w),result['proved'],result.get('nodes',0),result['stats'],result['elapsed'],flush=True)
    finally:C.judge.close()
def main2():
    global nodes
    nodes=collections.defaultdict(lambda:collections.defaultdict(list))
    seeds=donors()
    for w,t in seeds.items():collect(t,AFTER+bytes([int(w)]),nodes)
    used=set()
    for p in sorted(PROVEN.glob('*.json')):
        w=int(p.stem);r=read(p)
        token=(r['first'],r['nodes'])
        if token in used or len(used)>42:continue
        doc,rec=decode(w)
        require(sha(cl.js(doc)).hex()==r['graph'],'receipt')
        used.add(token)
        collect(json.loads(gzip.decompress((HOME/(p.stem+'.json.gz')).read_bytes())),AFTER+bytes([w]),nodes)
    BRIDGE.mkdir(exist_ok=True)
    todo=sorted(int(p.stem) for p in HOME.glob('[0-9]*.json') if not read(p)['proof'] and not (BRIDGE/p.name).exists())
    print(len(used),len(nodes),list(map(co,todo)),flush=True)
    with mp.get_context('fork').Pool(3,maxtasksperchild=1) as pool:pool.map(one,todo,chunksize=1)
    print('DONE')
if __name__=='__main__':
    with (A/'bridge.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);main2()
