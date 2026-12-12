from pv import *
z='I8 G10 H10 G7 F6 '
def lines():
    for a in ['F10','G8','I7','F9','J8','E8','J10']:
        yield start(z+a)
if __name__=='__main__':run(list(lines()),'sqalt')
