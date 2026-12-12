from pv import *
path='I8 G10 H10 G7 F6 G9 G8 F10 '
def paths():
    for z in ['I7 E9','I7 D10','I7 D10 F7 E6','I7 D10 F7 E6 J11 I10','I7 D10 F7 E6 J11 I10 E11 E10','I7 F8','E11 F7','E11 F7 E7 F9','E11 F7 E7 G12','E11 F7 E7 G12 G11 F11','E11 F7 E7 F9 H11 H12','E11 F7 E7 F9 H11 H12 G11 F11']:
        yield start(path+z)
if __name__=='__main__':run(list(paths()),'sqend')
