"""Optional tests against local Renju mate10 library. Python3 -B edges70.py ../v70/libmate10.so."""
import ctypes as C
import json,sys
from pathlib import Path
class Board(C.Structure):
 _fields_=[('stones',C.c_uint8*225)]+[(x,C.c_int) for x in 'count next last winner reason'.split()]
def cell(x):return ord(x[0])-65+15*(15-int(x[1:]))
def setup(bs,ws):
 b=bs.split();w=ws.split()
 assert len(b)==len(w)
 return bytes(cell(m) for pair in zip(b,w) for m in pair)
def board(p,kind=0):
 b=Board();lib.board_init(C.byref(b))
 for i,m in enumerate(p):
  assert lib.board_play(C.byref(b),m) and b.reason==(kind if i==len(p)-1 else 0),(p.hex(),i,b.reason)
 return b
def wins(p,who):
 mask=(C.c_uint8*225)()
 lib.winning_points(board(p).stones,who,mask)
 return {m for m,v in enumerate(mask) if v}
def status(p,d,expected,cap=10000,mode=3):
 z=json.loads(lib.mate10(p,len(p),d,cap,mode,-1,0))
 assert z['status']==expected,(p.hex(),d,z)
 return z
def run():
 # One real path from the 28-ply aggregate, ending in an open four on 33.
 q=bytes.fromhex('7040802462324e2f7e8c6e5e817f311608907271524254465664555365574563')
 assert len(q)==32 and wins(q+b'\x35',1)=={0x25,0x75}
 for d in (1,2):status(q,d,'NO_WIN')
 for d in (3,4,9,10):assert status(q,d,'WIN')['d']==3
 assert status(q+b'\x35\x25',10,'WIN')['d']==1
 assert status(q+b'\x35\x75',10,'WIN')['d']==1
 assert status(q,3,'UNKNOWN',cap=1)['stats']['cutoff']==1
 # A quiet strategy must not be rejected as a loss by a fours-only probe.
 a=bytes.fromhex('70408060713072205000106f62538e9c45337e51')
 status(a,5,'UNKNOWN',mode=0)
 assert status(a,5,'WIN',mode=2)['d']==5
 x=bytes([cell('I8')]);j=bytes([cell('J8')])
 # The rest are synthetic, legal pre-move positions. White overline beats Black open four.
 p=setup('H8 G8 F8 K13 C14','A1 B1 C1 D1 F1')
 assert wins(p+x,1)=={cell('E8'),cell('J8')} and wins(p+x,2)=={cell('E1')}
 assert board(p+x+bytes([cell('E1')]),1).winner==2
 status(p,3,'NO_WIN')
 # Forced block creates a counter-open-four for White.
 p=setup('H8 G8 F8 C14','E8 J7 J6 J5')
 assert wins(p+x,1)=={cell('J8')} and not wins(p+x,2)
 assert wins(p+x+j,2)=={cell('J4'),cell('J9')}
 status(p+x+j,10,'NO_WIN')
 # Crossing fours are a foul, never a valid win marker.
 p=setup('H8 G8 F8 I5 I6 I7','A1 C1 E1 G1 I1 K1')
 assert board(p+x,2).winner==2
 # Without exact five, the black I-file overline is illegal.
 p=setup('H8 G8 F8 I5 I6 I7 I9 I10','A1 C1 E1 G1 I1 K1 M1 O1')
 assert cell('I8') not in wins(p,1) and board(p+x,2).winner==2
 # Add J8 so the simultaneous exact horizontal five takes priority.
 p+=bytes([cell('J8'),cell('A3')])
 assert cell('I8') in wins(p,1) and board(p+x,1).winner==1
 assert status(p,1,'WIN')['b']==cell('I8')
 print('PASS: horizon, exact finish, cutoff, quiet, white overline, counter, double-four, overline, simultaneous five')
if __name__=='__main__':
 lib=C.CDLL(str(Path(sys.argv[1]).resolve()))
 lib.mate10.argtypes=[C.c_char_p,C.c_int,C.c_int,C.c_uint64,C.c_int,C.c_int,C.c_int];lib.mate10.restype=C.c_char_p
 run()
