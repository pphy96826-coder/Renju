from front48 import *
paths=[G+' F9 I7',G+' F9 F8',GQ+' G8',V2+' E10',X1,R6+' I8',R6+' E7',Q9+' H6 F6 E5',Y9+' J10',Y9+' I8',Y9+' G7',Y9+' I7']
if __name__=='__main__':
    rules()
    with mp.get_context('fork').Pool(6,maxtasksperchild=1) as pool:r=pool.map(check,paths)
    atomic(J/'pick.json',dict(r))

