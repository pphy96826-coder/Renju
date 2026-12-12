from pv import *
def actions():
    for root,ws in [('I8 G10 H10 G7 F6 G9',{'G11':'I7 J10 F10 G8','G8':'F10 I7 J10'}),('I8 G10 H10 J10 K11 G9',{'G11':'G7 I7 F9','G8':'I7 F7 H11','G7':'F10 G12'})]:
        for w,bs in ws.items():
            for b in bs.split():yield start(root+' '+w+' '+b)
if __name__=='__main__':run(list(actions()),'h10_probe')
