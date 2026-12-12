from pv import *
from transplant import mkey
root=start('I8 G10 G9 J10 K11 H10 I10 G11 J8 G13 J11 K12 F7')
def actions():
    for z in ['G8 I11 L11','G8 I11 F12','G8 I11 F12 E13 L11','G8 I11 F12 E13 L11 H14','G8 I11 F12 E13 L11 H14 G12','G8 I11 F12 E13 L11 H14 I12','G8 I11 L11 I14 F12 E13 D10','G8 I11 F12 E13 L11 I14 D10 H14 F10']:
        if len(z.split())%2==0:continue
        q=root+pos(z);yield q;yield mkey(q)
if __name__=='__main__':run(list(actions()),'shortcut')
