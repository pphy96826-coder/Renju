"""Close the remaining G11 / E9 branch, without claiming any partially solved alternatives."""
from ladder52 import *
def run():
    f=search52();grow(f);guide50.library=Rich(f.trees)
    pairs=chosen([('G11','E9')]);d=read(HOME52/'south-stage9/index.json')
    d['todo']={h:v for h,v in d['todo'].items() if h in {p.hex() for p,_ in pairs}}
    require(len(d['todo'])==1 and sum(map(len,d['todo'].values()))==8,'history')
    labels=list(d['labels']);load50(f,labels)
    for i in range(4):
        guard52()
        name='tail-work'+str(i);sec=19+i*2;ms=3860+460*i
        q=schedule(d,labels,sec,ms,36)
        if not q:break
        runbatch(f,str(HOME52/name),q,sec,ms,8,True)
        labels.append('../solver-v52/'+name)
        d=stage(f,pairs,labels,'../solver-v52/tail-stage'+str(i))
        if not d['todo']:break
    print('END TAIL',i,d['left'],flush=True)
if __name__=='__main__':run()

