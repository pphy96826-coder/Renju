from quiet78.g11.search import *
from guided78 import lookup
def run1(depth,cap,prep,mode,name):
 plans={'I8 G7 F6':'J10 K11 G9 H7 H9 I7 J9', 'I8 H9 G9':'G7 H10 H7 J10', 'I8 F6 G7':'J10 K11 G9 H7 H9', 'I8 J10 K11':'G9 G7 H9 H7 K9','J9 I8 I10':'J8 G7 G8 I7 J10','J9 I8 I7':'J8 G7 G8 J10 K11', 'J9 J10 G7':'K11 L12 I11 I10 I7 I8','J9 G7 J10':'G8 F6 J8 E5 H7 J12'}
 jobs=[]
 for s,bgs in plans.items():
  q=pos('H8 G11 I9 '+s)
  for b in pos(bgs):jobs.append((q,depth,cap,prep,1,mode,b,0))
 run(jobs,name)
if __name__=='__main__':run1(*map(int,sys.argv[1:5]),sys.argv[5])
