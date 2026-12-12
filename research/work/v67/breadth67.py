"""Test all remaining joint top-scoring moves without introducing a lower floor."""
from wave67 import *
def run():
    f=begin()
    labels=['retry','safety']
    loadlabels(f,labels)
    bag,active,extra=parents()
    omitted={rt(bytes.fromhex(q)) for n in labels for q in read(D67/n/'plan.json')['tasks']}
    candidates={};ranks={}
    for p,opts in covered(f):
        for n,rank,b,missing,o in opts:
            for q in missing:
                k=rt(q)
                if k in omitted or k in active or k in extra:continue
                ranks[k]=min(ranks.get(k,(999,)),(rank[0],n,rank[1],-score(seed[k]),q))
                candidates.setdefault(k,q)
    paths=[candidates[k] for k in sorted(candidates,key=lambda k:ranks[k])]
    print('REMAINING',len(paths),flush=True)
    runbatch(f,'breadth',paths,10,10)
    replay(f,labels+['breadth']);details(f,'ties')
    print('END TIES',flush=True)
if __name__=='__main__':run()
