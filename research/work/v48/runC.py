from wave48 import *
from depth48 import check
D10=F+' G7 H9 I8 F7';T9=T+' I9 H6';Y7=Y9+' G7 J10'
Q9='H8 G9 G7'
def launch():
    rules()
    paths=[D10,T9+' F12',Y7+' I10',Y7+' J7',Q9+' F6',Q9+' H6',Q9+' I8',F+' G7 H9']
    with mp.get_context('fork').Pool(8,maxtasksperchild=1) as pool:res=pool.map(check,paths)
    atomic(J/'longc.json',dict(res))
if __name__=='__main__':launch()

