from runC import *
C1={D10:['F5','I9','G6'], T9+' G9':['F8'],T9+' F12':['J8'],T+' J8 F8 I9':['G11'],T+' J8 F8 H6':['G8'],T+' F6 G8 H6':['F8'],
    Y7+' I10':['K11'], Y7+' J7':['I8'],Q9+' H6':['F6'],Q9+' I8':['H6'],Q9+' F6':['I9'],
    G+' F8 F9':['H9'],G+' F8 I7':['I6'],Y7+' I8':['K11']}
def extra(names):
    sites=gather(names);sites.update({T+' I9':['H6'],Y9+' G7':['J10'],Q9:['G7']})
    return sites
if __name__=='__main__':
    play('c',C1,20,94,1.25,['b'])
    main('cplus',extra(['b','c']))

