from gap48 import *
K7=R6+' I8 J8 K7'
paths=[K7,K7+' H6 I7',P7+' I7 I6 H6',P7+' H6 F7 I7',P7+' J7 H9 H10',R6+' I8']
if __name__=='__main__':
    rules()
    with mp.get_context('fork').Pool(6,maxtasksperchild=1) as pool:rows=pool.map(check,paths)
    atomic(J/'last48.json',dict(rows))

