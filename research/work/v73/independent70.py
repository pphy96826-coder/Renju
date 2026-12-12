"""Replay every explicit move and every implied one-ply win with rules.c.
A pass is a virtual White turn. Distance counts plies including the winning move.
No solver, transposition cache, ranking or search statistics are trusted.
"""
import argparse, ctypes as C, json, re
from pathlib import Path
from functools import lru_cache

EMPTY, BLACK, WHITE, FIVE, PASS = 0, 1, 2, 1, 225

class Board(C.Structure):
    _fields_ = [('stones', C.c_uint8*225)] + [(k,C.c_int) for k in ('count','next','last','winner','reason')]

def require(ok, why):
    if not ok:
        raise ValueError(why)

@lru_cache(maxsize=4)
def rules(path):
    lib=C.CDLL(path)
    lib.board_init.argtypes=[C.POINTER(Board)]
    lib.board_init.restype=None
    lib.board_play.argtypes=[C.POINTER(Board),C.c_int]
    lib.board_play.restype=C.c_int
    return lib

def near(b, stones):
    for m in stones:
        x,y=abs(m%15-b%15),abs(m//15-b//15)
        if max(x,y)<=3 or (max(x,y)==4 and min(x,y) in (0,4)):
            return True
    return False

# Independent exact-five geometry. board_play gives an exact five precedence
# over a simultaneous foul, so an overline alone is never a winning point.
def windows():
    for y in range(15):
        for x in range(15):
            for dx,dy in ((0,1),(1,0),(1,1),(1,-1)):
                def point(i):
                    u,v=x+i*dx,y+i*dy
                    return (1<<(15*v+u)) if 0<=u<15 and 0<=v<15 else 0
                if point(4):
                    yield sum(point(i) for i in range(5)),point(-1)|point(5)

LINES=tuple(windows())
def wins(B,W):
    hit=0
    for span,ends in LINES:
        if B&ends or W&span:continue
        gap=span&~B
        if gap and not gap&(gap-1):hit|=gap
    return {i for i in range(225) if hit>>i&1}

def verify(doc,libpath):
    require(type(doc) is dict and type(doc.get('p')) is str and
            re.fullmatch(r'(?:[a-fA-F0-9]{2}){2,34}',doc['p']),'invalid prefix encoding')
    p=bytes.fromhex(doc['p'])
    require(p[0]==112 and len(p)%2==0 and max(p)<225,'expected H8 and an even prefix')
    limit=doc.get('limit')
    require(type(limit) is int and 1<=limit<=10,'invalid ply limit')
    lib=rules(str(Path(libpath).resolve()))
    state=Board()
    lib.board_init(C.byref(state))
    for i,b in enumerate(p):
        require(state.next==1+i%2 and lib.board_play(C.byref(state),b)==1
                and not state.reason and not state.winner,'illegal or terminal prefix at ply '+str(i+1))
    count=dict(nodes=0,white=0,passes=0,immediate=0,forced=0,double=0,full=0,implicit=0)
    def visit(old,node,B,W,stones,left):
        require(type(node) is dict and {'b','d','f','w','wins'}<=node.keys(),'incomplete node')
        b,d,f,children,claimed=(node[k] for k in ('b','d','f','w','wins'))
        require(type(b) is int and 0<=b<225 and near(b,stones) and old.next==BLACK,'invalid Black move or area')
        require(type(d) is int and 1<=d<=left and d%2==1,'invalid distance or horizon')
        require(type(f) is int and -3<=f<225 and type(children) is dict and
                type(claimed) is list and all(type(x) is int and 0<=x<225 for x in claimed)
                and len(set(claimed))==len(claimed),'invalid branch or winning point encoding')
        count['nodes']+=1
        a=Board.from_buffer_copy(old)
        require(lib.board_play(C.byref(a),b)==1,'illegal Black placement')
        if a.reason:
            require(a.reason==FIVE and a.winner==BLACK and f==-2 and d==1 and not children and not claimed,
                    'foul or incorrect winning leaf')
            count['immediate']+=1
            return 1
        require(f!=-2 and d>=3,'false instant win')
        B=B|(1<<b);stones=stones+(b,)
        ends=wins(B,W)
        require(ends==set(claimed),'wrong or incomplete immediate wins')
        whites=[w for w in range(225) if not a.stones[w]]+[PASS]
        if len(ends)>=2:
            require(f==-1 and not children and d==3,'wrong double-threat leaf')
            count['double']+=1
        elif ends:
            require(f in ends and set(children)=={str(f)},'wrong forced reply')
            count['forced']+=1
        else:
            require(f==-3 and set(children)==set(map(str,whites)),'incomplete White coverage including pass')
            count['full']+=1
        worst=0
        for w in whites:
            q=Board.from_buffer_copy(a)
            count['white']+=1
            if w==PASS:
                q.next=BLACK
                count['passes']+=1
            else:
                require(lib.board_play(C.byref(q),w)==1 and not q.reason and not q.winner,
                        'White can end the game at '+str(w))
            if f==-3 or w==f:
                sub=visit(q,children[str(w)],B,W if w==PASS else W|(1<<w),
                          stones if w==PASS else stones+(w,),left-2)
            else:
                m=next((x for x in ends if x!=w),None)
                require(m is not None and near(m,stones) and q.next==BLACK and
                        lib.board_play(C.byref(q),m)==1 and q.reason==FIVE and q.winner==BLACK,
                        'unproved non-blocking reply '+str(w))
                count['implicit']+=1
                sub=1
            worst=max(worst,sub)
        require(d==2+worst,'inconsistent worst-case distance')
        return d
    count['d']=visit(state,doc.get('proof'),sum(1<<x for x in p[::2]),sum(1<<x for x in p[1::2]),
                     tuple(p),min(limit,10,35-len(p)))
    require(doc.get('status','WIN')=='WIN','incompatible result status')
    for field in ('b','d'):
        if field in doc:
            require(type(doc[field]) is int and doc[field]==doc['proof'][field],'wrong root '+field)
    return count

def unique(items):
    result=dict(items)
    require(len(result)==len(items),'duplicate JSON key')
    return result

def selftest(libpath):
    from copy import deepcopy
    def case(p,node):return {'p':bytes(p).hex(),'limit':10,'proof':node,'stats':{}}
    def double(v=False):
        return dict(b=157 if v else 115,f=-1,d=3,w={},wins=[97,172] if v else [111,116])
    one=case([112,0,113,15,114,30,115,45],dict(b=116,f=-2,d=1,w={},wins=[]))
    two=case([112,0,113,15,114,30],double())
    forced=case([112,111,113,0,114,15,127,30,142,48],
                dict(b=115,f=116,d=5,w={'116':double(True)},wins=[116]))
    pre=[112,0,113,5,114,15,127,48,142,4]
    full=case(pre,dict(b=159,f=-3,d=5,w={str(w):double(w in (111,115,116))
                    for w in range(226) if w not in pre+[159]},wins=[]))
    late=[112,0,113,15,114,30]+[v for u in range(2,45,2) if u<16 or u>=32 for v in (u,u+150)]
    for doc in (one,two,forced,full,case(late[:32],double())):verify(doc,libpath)
    bad=[case(late,double())]
    for doc,attrs in [(one,dict(b=117)),(one,dict(b=112)),(one,dict(b=224)),(one,dict(d=True)),
                      (two,dict(f=-2,d=1,wins=[])),(two,dict(wins=[116])),(two,dict(wins=[111,116,116])),
                      (forced,dict(w={})),(forced,dict(f=111)),(forced,dict(d=3)),(forced,dict(d=7))]:
        bad.append(dict(doc,proof=dict(doc['proof'],**attrs)))
    bad += [dict(two,limit=2),dict(one,limit=11),dict(two,p='0001'),dict(two,p='7070'),
            dict(two,p='70'),dict(two,p='7000710f721e7f2d'),dict(one,p=one['p']+'743c')]
    bad += [dict(one,b=112),dict(one,d=5),dict(two,status='NO_WIN'),
            case([112,0,113,1,114,2,116,3,117,16],dict(b=115,f=-2,d=1,w={},wins=[]))]
    for w in ('225','1'):
        alt=deepcopy(full);del alt['proof']['w'][w];bad.append(alt)
    alt=deepcopy(full);alt['proof']['w']['225']['b']=112;bad.append(alt)
    for i,doc in enumerate(bad):
        try:verify(doc,libpath)
        except ValueError:continue
        raise RuntimeError('accepted negative control '+str(i))
    return {'positive':5,'rejected':len(bad)}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file',nargs='?',type=Path)
    ap.add_argument('--lib',default=Path(__file__).resolve().parent/'libmate10.so',type=Path)
    ap.add_argument('--selftest',action='store_true')
    args=ap.parse_args()
    if args.selftest:print(json.dumps(selftest(args.lib)))
    if args.file:print(json.dumps(verify(json.loads(args.file.read_bytes(),object_pairs_hook=unique),args.lib)))
    if not (args.file or args.selftest):ap.error('provide a file or --selftest')
