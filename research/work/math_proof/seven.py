"""Quantify the seven-ply lemma and check the second coverage layer."""
import base64
from ctypes import c_uint8, byref
from collections import Counter
from cover import ROOT,check,digest,json,hashlib,lib
from counterexamples import State,near,play
frozen='1e1a2c16e59682961cf336dd4a854363bc2402fd8d1163f61f9487e51ce9d068'
ALL=(1<<225)-1
NEAR=[sum(1<<y for y in range(225) if near(x,y)) for x in range(225)]
def outside(p):
    a=ALL
    for x in p:a&=~NEAR[x]
    while a:
        z=a&-a
        yield z.bit_length()-1
        a-=z
def geometric(q,b):
    directions=0
    for u,v in ((1,0),(0,1),(1,1),(1,-1)):
        for j in range(1,5):
            x,y=b%15-u*j,b//15-v*j
            if not(0<=x<15 and 0<=y<15 and 0<=x+5*u<15 and 0<=y+5*v<15):continue
            cells=[q.cells[y*15+x+i*(15*v+u)] for i in range(6)]
            if not (cells[0] or cells[-1]) and cells.count(1)==3 and not 2 in cells:
                directions+=1
                break
    return directions
def ends(q,side):
    result=(c_uint8*225)()
    lib.winning_points(q.cells,side,result)
    return [i for i,v in enumerate(result) if v]
def certify(p,attacks,d):
    q=State();lib.board_init(byref(q))
    for x in p:play(q,x)
    check(d+len(p)+1<=35 and q.next==2,'budget')
    q.next=1
    if ends(q,1):return 1,True # truncate before any unnecessary attack
    stable=True
    for i,b in enumerate(attacks):
        play(q,b)
        stable=stable and geometric(q,b)<=1
        b5=ends(q,1)
        check(not ends(q,2) and b5,'bad VCF')
        if len(b5)>1 or (i+1)*2+1==d:
            # With only one endpoint a forced blocker leaves no direct win.
            check(len(b5)>1 and 2*i+3<=d,'invalid distance')
            return 2*i+3,stable
        play(q,b5[0])
    raise ValueError('unfinished VCF')
def scan():
    raw=(ROOT/'coverage.json').read_bytes()
    check(hashlib.sha256(raw).hexdigest()==frozen,'wrong coverage')
    doc=json.loads(raw);check(doc['source']==digest,'wrong source')
    counts=Counter();miss=set()
    for i,r in doc['rows'].items():
        p=bytes.fromhex(r['p']);d=base64.b64decode(r['depth']);a=base64.b64decode(r['which'])
        ys=list(outside(p));missing=[w for w in ys if not d[w]]
        check(r['outer_left']==len(missing),'wrong number of gaps')
        miss.update((int(i),w) for w in missing)
        if not d[225] or d[225]>7:continue
        dist,stable=certify(p,r['pool'][a[225]],d[225])
        counts[dist,stable,'nodes']+=1
        counts[dist,stable,'edges']+=len(ys)
        if stable:check(not missing,'counterexample to lemma')
    for dist in (1,3,5,7):
        print(dist, *(counts[dist,s,t] for s in [True,False] for t in ['nodes','edges']))
    for stable in [True,False]:
        print('stable',stable, *(sum(n for (d,s,t),n in counts.items() if s==stable and t==key) for key in ['nodes','edges']))
    f=ROOT.parent/'v73/outside.json'
    if f.is_file():
        supp=json.loads(f.read_bytes());check(supp['root']==digest,'supplement source')
        rows=supp['rows'];check(len(rows)==len(miss)==6800 and {(i,w) for i,w,*_ in rows}==miss,'supplement keys')
        for i,w,token,*_ in rows:
            if token:check(token['p']==doc['rows'][str(i)]['p']+bytes([w]).hex(),'token prefix')
        left=[i for i,w,token,*_ in rows if not token]
        print('second layer, metadata only',len(rows)-len(left),'covered,',len(left),'left in',len(set(left)),'nodes')
if __name__=='__main__':scan()
