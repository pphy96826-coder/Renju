"""Explore new White-4 continuations by joining every frozen reply, using earlier sibling solutions first."""
from engine51 import *
from many50 import chosen,stage
from continue50 import schedule
class Rich:
    def __init__(self,trees):
        self.fresh=Library({});self.frozen=Library(trees)
    def put(self,h,k,t):self.fresh.put(h,k,t)
    def proposals(self,q,order,limit=5):
        a=self.fresh.proposals(q,order,limit)
        if len(a)<limit:a+=self.frozen.proposals(q,order,limit-len(a))
        return a
TARGETS=[('E11','G13'),('F10','F11'),('H11','F11')]
def ladder(groups,slug,rounds):
    guard();f=warm();guide50.library=Rich(f.trees)
    pairs=chosen(groups)
    labels=[];base='../solver-v51/'+slug
    for j in range(rounds+1):
        guard();doc=stage(f,pairs,labels,base+'-stage'+str(j))
        require(doc['labels']==labels and doc['profile']==ident8(),'wrong history')
        if not doc['todo'] or j==rounds:break
        sec,ms,limit=[(10,1650,86),(13,2450,104),(11,2000,105),(12,2250,100),(14,2700,85),(15,3000,75),(18,3750,64)][min(j,6)]
        jobs=schedule(doc,labels,sec,ms,limit)
        if not jobs:break
        name=slug+'-work'+str(j)
        runbatch(f,name,jobs,sec,ms,10,True)
        labels.append(base+'-work'+str(j))
    print('END',slug,j,flush=True)
if __name__=='__main__':ladder(TARGETS,'early',7)
