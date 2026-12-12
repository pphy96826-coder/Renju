from route48 import *
X9=U9+' J9 H10 H12';J7=U9+' J7 I7 H6'
if __name__=='__main__':
    rules()
    paths=[X9,J7,U9+' J7',U9+' J9']
    with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:rows=pool.map(check,paths)
    atomic(J/'tight48.json',dict(rows))

