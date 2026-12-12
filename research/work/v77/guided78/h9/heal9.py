from transplant import *
from recover import searchone
def heal(names):
    obs=[bytes.fromhex(h)for nm in names for h in read(BASE/(nm+'-holes.json.gz'))]
    with mp.get_context('fork').Pool(3)as pool:
        results=[]
        for h,t,c in pool.imap_unordered(searchone,obs):
            results.append([h,t,c])
            print('repair',seq(bytes.fromhex(h)),len(t)if t else '-',c)
            dump(BASE/'healed.json.gz',results)
def merge(nm,files):
    byq=load_data([nm+'-rows',*files])
    actions=set();obs=[bytes.fromhex(h)for h in read(BASE/(nm+'-holes.json.gz'))]
    for o in obs:
        for i in range(7,len(o),2):actions.add(o[:i])
    for a in sorted(actions,key=len,reverse=True):closed(byq,seq(a[3:]))
    q=obs[0][:6]
    if q in byq:
        t=byq[q];print('verified',check(q.hex(),t));dump(BASE/(nm+'.json.gz'),[[q.hex(),t,0]])
if __name__=='__main__':
    names=['i10','k7'];heal(names)
    for n in names:merge(n,['healed'])
