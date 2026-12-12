from pilot49 import *
from collections import defaultdict
priornames=names+['n','o','p','q']
def check49():
    rules()
    require(import47.driver.allowed() and read(HOME48/'smoke13.json')['ok'],'protected')
    require(read(J/'import49.json')['staged']>=read(J/'import49.json')['base'],'profile')
def run49(picks,name,workers=17,seconds=55,scale=1.6):
    check49();jobs=[];best={}
    with mp.get_context('fork').Pool(6,maxtasksperchild=2) as pool:
        for x,(opts,qs) in zip(picks,pool.map(prepare,picks.items(),chunksize=1),strict=True):
            if opts:best[x]=opts
            jobs.extend(qs)
    tasks=list(dict.fromkeys(jobs))
    atomic(J/('actions-'+name+'.json'),best);atomic(J/('jobs-'+name+'.json'),list(map(seq,tasks)))
    print(name,len(tasks),best,flush=True)
    if tasks:batch(name,tasks,min(workers,len(tasks)),seconds,scale)
    check49()
def complete49(name,prior):
    check49()
    h,t=front48.front((priornames+prior+[name],'7061'))
    atomic(J/('front-'+name+'.json'),{h:t})

