"""Bounded independent probe of H9 alone. Never applies a private rank to a changed main prefix."""
import front48
from front48 import *
if __name__=='__main__':
    front48.active=('7061',)
    rules();require(read(J/'deck/7061.json')['key']=='i','wrong input')
    advance(base+['h','i'],'m',17,71)

