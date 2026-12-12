from quiet78.g11.merge import *
from quiet78.g11.search import run
def prefs():
 for s in ('I10 G8 J8','I10 F8 J8','I7 J8 G8','I7 F8 J8'):
  for b in ('G7 J10','J10 G7'):
   yield pos('H8 G11 I9 J9 I8 '+s+' '+b)
  q=pos('H8 G11 I9 J9 I8 '+s)
  for b in gate(q,15):
   a=q+bytes([b]);m=reply_mask(a)
   if m is not None and m.bit_count()==1:
    yield a+bytes(bits(m))
 for s in ('I7 J8 G8 K7 L6 G7 J10','I7 J8 G8 K7 L6 G7 F6','I7 J8 G8 K7 L6 J10 G7','I7 J8 G8 K7 L6 J10 K11'):
  yield pos('H8 G11 I9 J9 I8 '+s)
def moves():
 for q in prefs():
  for b in dict.fromkeys([*lookup(q)[:4],*gate(q,15)]):
   a=q+bytes([b]);m=reply_mask(a)
   if m is not None:yield a,m.bit_count()
if __name__=='__main__':
 if sys.argv[1]=='screen':
  acts={a for a,n in moves()if n>1 and a not in allopts()}
  screen(sorted(acts),*map(int,sys.argv[2:6]),sys.argv[6])
 else:
  d,cap,prep,width,mode=map(int,sys.argv[2:7]);seen={}
  for a,n in moves():
   if n!=1:continue
   q=a+bytes(bits(reply_mask(a)));seen[colored(q)]=(q,d,cap,prep,width,mode,-1,0)
  run(list(seen.values()),sys.argv[7])
