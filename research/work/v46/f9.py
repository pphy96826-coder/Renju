"""F9 at ply 6. Isolated non-pass workspace. Keep the deployed rules and rank graph unchanged."""
from pathlib import Path
import sys
OUT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(OUT.parent/'solver-v45/src'))
from copy45 import *
from second45 import Adapt
P7=PRE[:-2]
ANCHOR=P7[:-1]
F8=D/'sealed-6/nopass-from-4.json.gz'
F8HASH='06171b215ee6e8ae8761f75555b4edd11bd848ce28c8410dc5bdb1cc1f08ea01'
E6=A/'parent'
PROOFS=OUT/'children';PROOFS.mkdir(exist_ok=True)
def live():
    return running() and not (OUT/'STOP').exists()
def root(r):
    require(live(),'guard')
    pins=V.proof_pins(True);pin=pins.get(board(ANCHOR))
    require(seq(P7)=='H8 G9 G7 I9 F7 F9 H9' and reachable(ANCHOR,r,pins),'pre')
    require(V.in_area(P7[-1],ANCHOR) and (not pin or pin[0]==P7[-1]),'H9')
    replies=check_action(r,ANCHOR,P7[-1])
    require(replies and len(replies)==219 and set(replies)==set(range(226))-set(P7),'white')
    return set(replies)-{225}
def reduce_doc(doc):
    def walk(i):
        z=doc['nodes'][i]
        if 'white' not in z:return z
        masks={};subs={}
        for w,j in z['white'].items():
            v=walk(j)
            if 'vcf' in v:
                k=tuple(v['vcf']);masks[k]=masks.get(k,0)|(1<<int(w))
            else:subs[w]=v
        return dict(black=z['black'],groups=[[list(k),hex(v)] for k,v in sorted(masks.items())],subs=subs)
    return walk(0)
def store(w,t,method,judge=True):
    require(live() and w not in P7 and w<225,'invalid W8')
    q=P7+bytes([w]);t=json.loads(js(t));doc=compile_doc(q,t)
    n=cl.verify(doc,judge)
    require(n>0,'empty proof')
    p=PROOFS/(str(w)+'.json')
    require(not p.exists(),'duplicate')
    h=pack(t,PROOFS/(str(w)+'.json.gz'))
    z=dict(w=w,coord=co(w),path=seq(q),first=co(t['black']) if 'black' in t else 'VCF',n=n,via=method,
           raw=h,digest=sha(cl.js(doc)).hex(),checked=judge)
    atomic(p,z);return n
def readproof(w):
    z=read(PROOFS/(str(w)+'.json'))
    if z.get('via')=='E6 v45':raw=(E6/'I6-compact.json.gz').read_bytes()
    else:raw=(PROOFS/(str(w)+'.json.gz')).read_bytes()
    require(z['w']==w and sha(raw).hex()==z['raw'] and z['checked'],'source')
    return json.loads(gzip.decompress(raw))
def scan():
    C.init()
    try:
        keys=root(C.judge)
        src=read(A/'ladder.json')['proofs'][-1]
        graph=src['graph'];z=graph['nodes'][0]
        require(graph['path']==list(ANCHOR) and z['black']==P7[-1],'wrong line')
        order=z['order']
        out=dict(after=seq(P7),count=len(keys),inside=[w for w in sorted(keys) if V.in_area(w,P7)],outside=[w for w in sorted(keys) if not V.in_area(w,P7)],ranked={co(w):co(graph['nodes'][z['white'][str(w)]]['black']) for w in order},
                 judge=spec(4,35)['scope']['referee'],direct=[])
        require(out['judge']==sha(Path('course-proof').read_bytes()).hex(),'judge')
        for w in sorted(keys):
            q=P7+bytes([w]);line=C.judge.ask(q,lines=[],search=True).get('vcf')
            if line and C.admissible(q,line,C.pins) and V.vcf_within(C.judge,q,line,35):
                store(w,dict(vcf=line),'direct');out['direct'].append(w)
        atomic(OUT/'scan.json',out)
        print('DOMAIN',len(keys),len(out['inside']),len(out['outside']),len(out['direct']),out['ranked'],flush=True)
        e=read(E6/'complete.json')
        require(e['after']==seq(PRE) and e['judge']==out['judge'] and e['nodes']==1318449 and e['children']==216 and e['cap']==35 and e['pass_allowed']==False,'E6')
        raw=(E6/'I6-compact.json.gz').read_bytes();full=(E6/e['file']).read_bytes()
        require(sha(raw).hex()==e['compact'] and sha(full).hex()+'.json.gz'==e['file'] and sha(gzip.decompress(full)).hex()==e['sha256'],'E6 digests')
        require(all(len(k)==214 for k in e['split'].values()) and len(e['split'])==3,'split')
        w=PRE[-2]
        atomic(PROOFS/(str(w)+'.json'),dict(w=w,coord=co(w),path=seq(P7+bytes([w])),first='I6',n=e['nodes'],via='E6 v45',raw=e['compact'],digest=e['sha256'],checked=True))
        blob=F8.read_bytes()
        require(sha(blob).hex()==F8HASH,'F8')
        doc=json.loads(gzip.decompress(blob));w=moves('F8')[0]
        require(bytes(doc['path'])==P7+bytes([w]) and cl.verify(doc,False)==7861,'F8 root')
        t=reduce_doc(doc)
        n=store(w,t,'F8 v44')
        print('SEEDS',n,e['nodes'],flush=True)
    finally:C.judge.close()
if __name__=='__main__':
    with (OUT/'scan.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        scan()
