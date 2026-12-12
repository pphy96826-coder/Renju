from pv import *
from transplant import mkey
def acts():
    for z in ['E11','E11 D12 E9','E11 D12 E9 F7 E6','E11 D12 E9 F7 E6 F8 F5','E10','E10 F7 E6','E10 F7 E6 F8 F5']:
        p=start('I8 G10 H10 G7 F6 G9 G8 F10 I7 '+z)
        yield p
        yield mkey(p)
    for z in ['H12','H12 J11 K12','H12 J11 K12 I11 L11','G13','G13 K12 J11','G13 K12 J11 K10 F12']:
        yield start('I8 G10 G9 J10 K11 H10 I10 G11 J8 '+z)
if __name__=='__main__':run(list(acts()),'side8')
