from pv import *
sq='I8 J10 K11 G10'
def actions():
    rr=[sq+' H10 H11',sq+' H10 H11 F9 J9',sq+' H10 H11 F9 J9 I10 G9',sq+' H10 H11 F9 J9 I10 G9 G8 J11',
        sq+' H10 H11 I12 G12',sq+' H10 H11 I12 G12 G11 F10',sq+' H10 H11 I12 G12 G11 F10 G9 F13',
        sq+' G9 H10',sq+' G9 J7',sq+' H10 G9',sq+' J7 H10',sq+' G11 H10',sq+' J8 H10',sq+' I10 H10']
    return [start(t)for t in rr]
if __name__=='__main__':run(actions(),'sq')
