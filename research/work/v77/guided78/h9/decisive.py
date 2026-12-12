from pv import *
from transplant import mkey
def actions():
    q=start('J10 G8 I8 G7 G10 J7 H10')
    ss=(q,q+pos('F10 F6'));seen=set()
    for base in ss:
        for b,e,d,v in report('rh9last')[base.hex()][:3]:
            for i in range(1,min(len(v),9),2):
                a=base+bytes(v[:i]);z=mkey(a)
                if z is None:continue
                mirror=start('G7 J10 I8 I10')+z[7:]
                if mirror not in seen:
                    seen.add(mirror)
                    yield mirror
if __name__=='__main__':run(list(actions()),'decisive')
