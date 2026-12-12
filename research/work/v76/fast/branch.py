from follow import *
from kill.api import verify
from probe import danger,raw
from sweep import bind
def branch(t):
 a,w=t
 p=a+bytes([w])
 for budget,s in [(85000,11),(260000,12),(950000,14)]:
    z=fast.search(p,19,budget,strategy=s)
    if z['status']=='WIN':return [w,z['token'],dict(z['stats'],budget=budget,strategy=s)]
 return [w,None,{}]
def do(a,n,name):
 ws=danger(a)
 trials=[]
 with mp.get_context('fork').Pool(n)as pool:
    for row in pool.imap_unordered(branch,[(a,w)for w in ws]):
        trials.append(row)
        if len(trials)%25==0:print(name,len(trials),sum(bool(t)for w,t,s in trials),flush=True)
 out=HERE/(name+'.json.gz');write(out,sorted(trials))
 print(name,len(trials),[(cells(w),s)for w,t,s in trials if not t],Counter(t['d']for w,t,s in trials if t),flush=True)
if __name__=='__main__':
 do(E[39066][0]+bytes([cell('G6'),cell('E8')]),5,'branch')
