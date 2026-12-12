"""Reconstruct the two off-area failures without reading coverage.json."""
from cover import src,digest,lib,point,check,hashlib,json
from ctypes import Structure,c_uint8,c_int,byref
class State(Structure):
    _fields_=[('cells',c_uint8*225)]+[(n,c_int) for n in 'count next last winner reason'.split()]
def cell(s):return (15-int(s[1:]))*15+ord(s[0])-65
def near(x,y):
    a=abs(x%15-y%15);b=abs(x//15-y//15)
    return max(a,b)<=3 or (max(a,b)==4 and min(a,b) in (0,4))
def play(q,x,terminal=False):
    check(lib.board_play(byref(q),x)==1,'illegal '+point(x))
    check(q.reason==(1 if terminal else 0),'unexpected result '+point(x))
def wins(q,n):
    # No winning_points or short-search code. Look through every free square.
    return [x for x in range(225) if not q.cells[x] and lib.line_wins(q.cells,x,n)]
def exercise(i,p,e,line,graph):
    k=0
    for n in range(2,len(p)-1,2):
        node=graph['nodes'][k]
        check(p[n]==node['black'],'different path')
        k=node['white'][str(p[n+1])]
    node=graph['nodes'][k]
    check(k==i and node['black']==p[-1] and graph['path']==list(p[:2]),'node')
    check(any(graph['nodes'][j].get('vcf')==line for j in node['white'].values()),'donor')
    check(e not in p and not any(near(e,s) for s in p),'point not external')
    for mode in ('pass','outside'):
        q=State();lib.board_init(byref(q));history=[]
        for m in p:play(q,m)
        check(q.next==2,'wrong color')
        if mode=='pass':q.next=1
        else:play(q,e)
        for n,b in enumerate(line):
            play(q,b);history.append(point(b))
            b5,w5=wins(q,1),wins(q,2)
            if n==len(line)-1:break
            check(len(b5)==1 and not w5,'earlier deviation')
            play(q,b5[0]);history.append(point(b5[0]))
        print(i,mode,' '.join(history),'B5',list(map(point,b5)),'W5',list(map(point,w5)))
        if mode=='pass':
            check(len(b5)==2 and not w5 and len(p)+1+len(history)+2<=35,'pass strategy')
        elif i==12427:
            check(w5==[cell('C4')] and len(b5)==2,'counterattack')
            play(q,w5[0],True)
            check(q.winner==2,'false White victory')
        else:
            check(b5==[cell('F9')] and not w5,'lost endpoint')
            play(q,b5[0]);check(not wins(q,1),'residual win')
if __name__=='__main__':
    check(hashlib.sha256(src.read_bytes()).hexdigest()==digest,'wrong input')
    g=json.loads(src.read_bytes())['graph']
    exercise(12427,bytes.fromhex('704080327e4e5c1624627f8151728c'),cell('B4'),
             list(map(cell,'E7 E5 G5 H4 H6 E3 E6 G6'.split())),g)
    exercise(30913,bytes.fromhex('704080317f5e4f137e7d6204228c018e52'),cell('K14'),
             list(map(cell,'G11 H11 K11 I11 I10 I12 G10 J13'.split())),g)
def hidden_three():
    # White J10 is deliberately a local point. Check why monotonicity fails.
    p=list(map(cell,'H8 A1 K8 C3 I7 E2 I10 F4 J6 O15 J7 J5 J9'.split()))
    for extra in [False,True]:
        q=State();lib.board_init(byref(q))
        for x in p:play(q,x)
        if extra:play(q,cell('J10'))
        else:q.next=1
        i,j,k=map(cell,('I8','J8','I9'))
        check(not lib.line_wins(q.cells,i,1),'immediate five')
        check(lib.point_foul(q.cells,i)==extra,'expected new foul')
        check(lib.board_play(byref(q),i) and bool(q.reason)==extra,'board status')
        if extra:check(q.winner==2,'black foul result')
        # Analyze hypothetical continuations of the three in the geometric position.
        check(lib.point_foul(q.cells,j)==(not extra) and not lib.point_foul(q.cells,k),'extension')
        q.cells[j]=1
        check(all(lib.line_wins(q.cells,cell(c),1) for c in ('G8','L8')),'horizontal four')
        if not extra:check(lib.line_wins(q.cells,cell('J10'),1),'vertical four')
        q.cells[j]=0;q.cells[k]=1
        check(all(lib.line_wins(q.cells,cell(c),1) for c in ('I6','I11')),'vertical three')
        print('J10' if extra else 'pass','I8 foul',extra,'J8 extension foul',not extra)
def replacement(i,e):
    from cover import ROOT
    f=ROOT.parent/'v73'/f'{i}.json'
    if not f.is_file():return
    z=json.loads(f.read_bytes());q=State();lib.board_init(byref(q))
    p=bytes.fromhex(z['p'])
    check(p[-1]==cell(e) and len(p)+5<=35,'replacement path')
    for m in p:play(q,m)
    check(q.next==1,'wrong color')
    branch=z['proof']
    play(q,branch['b']);block=wins(q,1)
    check(len(block)==1 and not wins(q,2),'not forced')
    play(q,block[0]);fork=branch['w'][str(block[0])]
    play(q,fork['b']);targets=wins(q,1)
    check(not wins(q,2) and len(targets)>1,'bad fork')
    print(i,'replacement',point(branch['b']),point(block[0]),point(fork['b']),list(map(point,targets)))
if __name__=='__main__':
    hidden_three()
    replacement(12427,'B4')
    replacement(30913,'K14')
