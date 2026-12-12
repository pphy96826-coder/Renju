"""Incremental AND/OR stitching for difficult subtrees. Retain exact winning suffixes and update only dirty edges."""
from base53 import *
from and50 import Waves
import repair51
from layers50 import consume
def prior_labels():
    d=read(HOME52/'repair5.json')
    return ['../solver-v51/'+s for s in read(M/'delta.json')['labels']]+['../solver-v52/'+s for s in d['inputs']+d['labels']]
def updates(w,f,names):
    rows,_=consume(f,names)
    for k,choices in rows.items():
        for b,o in choices.items():
            if b not in w.actions[k] or w.actions[k][b]['v']>o['v']:w.actions[k][b]=o
    for label in names:w.used.update(rt(bytes.fromhex(h)) for h in read(U/label/'plan.json')['tasks'])
    w.arms.clear()
def run():
    f=warm53();history=prior_labels();labels=[]
    tasks={rt(bytes.fromhex(x)):bytes.fromhex(x) for x in read(HOME52/'repair5.json')['todo']}
    score={}
    for g in impacts(f):
        for i,h in enumerate(g['paths']):
            k=rt(bytes.fromhex(h))
            if k in tasks:score[k]=1+g['gain']/len(g['paths'])+1.5*g['single'][i]+.1*g['links']+.06*g['depth']
    require(len(score)==156,'wrong carry')
    claims={};repair51.HOME51=HOME53
    with tempfile.TemporaryDirectory(dir=HOME53) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=Waves(f,u,history)
            for i in range(5):
                guard53();todo={};rank={}
                for k in sorted(score,key=lambda j:-len(tasks[j])):
                    p=tasks[k]
                    if k in claims:continue
                    left=w.expand(p)
                    if left:
                        if max(map(len,left))<34:
                            todo[p]=left;rank[p]=score[k]/(1+len(left))
                    else:
                        t=u.lookup(p);claims[k]=u.issue(p,t);f.trees[k]=t
                print('PASS',i,len(claims),len(todo),sum(map(len,todo.values())),flush=True)
                batchname='stitch-issued'+str(i)
                repair51.receipt(claims,batchname)
                atomic(HOME53/'stitch.json',dict(profile=ident8(),base=HASH52,history=history,labels=labels+[batchname],todo={p.hex():[q.hex() for q in left] for p,left in todo.items()}))
                if i==4:break
                jobs={};attempt=[];sec,ms,cap=[(14,2500,84),(15,2700,72),(14,2600,68),(16,3200,60)][i]
                for p in sorted(todo,key=lambda p:(-rank[p],-len(p),p)):
                    sub=todo[p]
                    if len(sub)>10 or any(rt(q) in w.used for q in sub) or len(jobs)+len(sub)>cap:continue
                    for q in sub:jobs.setdefault(rt(q),q)
                    attempt.append(p)
                if not jobs:break
                tag='stitch-work'+str(i);print('SETS',len(attempt),len(jobs),flush=True)
                batch(f,tag,list(jobs.values()),sec,ms,8)
                labels.append(tag);updates(w,f,[name53(tag)])
            print('END STITCH',len(claims),flush=True)
        finally:u.close()
if __name__=='__main__':run()

