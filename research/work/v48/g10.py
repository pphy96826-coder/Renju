from changes48 import *
from extract48 import export
if __name__=='__main__':
    s=extra(['b','c'])
    main('g10',{p:bs for p,bs in s.items() if p.startswith('H8 G10')})
    d=J/'g10';d.mkdir(exist_ok=True)
    export(moves('H8 G10'),d)

