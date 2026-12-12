from changes48 import *
from extract48 import export
def hx(names):
    s=extra(names);main('h10-'+names[-1],{p:bs for p,bs in s.items() if p.startswith('H8 H10')})
    d=J/'h10';d.mkdir(exist_ok=True)
    export(moves('H8 H10'),d)
if __name__=='__main__':hx(['b','c'])
