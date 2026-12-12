from repair8 import *
if __name__=='__main__':
    f=load_forest();todo=f.frontier()
    require([q.hex() for q in todo[:72]]==read(J8/'probe/plan.json')['paths'] and read(J8/'probe/summary.json')['complete'],'probe')
    work8(f,todo[72:],'sweep',16,1.8,160,6)
