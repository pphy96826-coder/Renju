"""Binding to the v73 C referee. Coordinates include column I."""
import ctypes as C
from pathlib import Path

ROOT=Path(__file__).resolve().parent
BLACK,WHITE,FIVE,FOUL=1,2,1,2
MOVES='H8 D8 I5 I3 H4 F1 E5 D6 B10 F8 F4 C5 J12 K1 I8 G9 F6 C7 N2 B4 G5 M11 D7 O9 I6 O11 H7 N13'.split()
ALL=tuple(chr(65+i%15)+str(15-i//15) for i in range(225))
INDEX={s:i for i,s in enumerate(ALL)}

def require(cond,why):
    if not cond:raise ValueError(why)

class Board(C.Structure):
    _fields_=[('stones',C.c_ubyte*225)]+[(k,C.c_int) for k in 'count next last winner reason'.split()]

lib=C.CDLL(str(ROOT/'libproof.so'))
lib.board_init.argtypes=[C.POINTER(Board)]
lib.board_init.restype=None
for f in (lib.board_play,lib.explain):
    f.argtypes=[C.POINTER(Board),C.c_int]
    f.restype=C.c_int
lib.winning_points.argtypes=[C.POINTER(C.c_ubyte),C.c_int,C.POINTER(C.c_ubyte)]
lib.winning_points.restype=None

def play(b,m):
    n=Board.from_buffer_copy(b)
    require(m in INDEX and lib.board_play(C.byref(n),INDEX[m])==1, 'illegal placement '+str(m))
    return n

def start():
    b=Board()
    lib.board_init(C.byref(b))
    for m in MOVES:
        b=play(b,m)
        require(not b.reason,'terminal prefix at '+m)
    require(b.count==28 and b.next==BLACK,'bad turn')
    return b

def moves(b):
    return [ALL[p] for p,x in enumerate(b.stones) if not x]

def reason(b,m):
    flags=lib.explain(C.byref(b),INDEX[m])
    require(0<flags<=7,'unexplained foul '+m)
    return '+'.join(label for bit,label in ((1,'长连'),(2,'四四'),(4,'三三')) if flags&bit)

def near(m,prior):
    for p in prior:
        x=abs(INDEX[m]%15-INDEX[p]%15)
        y=abs(INDEX[m]//15-INDEX[p]//15)
        if max(x,y)<=3 or (max(x,y)==4 and min(x,y) in (0,4)):return True
    return False
