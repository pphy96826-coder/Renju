from pv import *
def picks():
    actions=[]
    for h,r in report('rends78').items():
        q=bytes.fromhex(h)
        if q[1]!=pt('H9'):continue
        for b,e,d,pv in r[:2]:
            actions.append(q+bytes([b]))
    return actions
if __name__=='__main__':run(picks(),'flower')
