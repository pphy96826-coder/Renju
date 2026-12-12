from shortcut import *
from compact import *
p=root+pos('G8 I11 L11 I14')
def candidate(job):
    q,b,c=job
    t,s=query(q,35-len(q),c,14,b)
    if not t:t,stats=solve(q,b=b,d=35-len(q),cap=c,mode=5,prep=2,width=10)
    return q,b,t
def test_all():
    mirror=mkey(p);r=report('rankL11x')[p.hex()]
    jobs=[(q,b if q==p else reflect(b),400000)for b,e,d,v in r[:3]for q in [p,mirror]]
    db={};done=[]
    with mp.get_context('fork').Pool(3)as pool:
        for q,b,t in pool.imap_unordered(candidate,jobs):
            print(seq(q[9:]),cell(b),len(t)if t else '-',flush=True)
            if t and test(q,t):db[q]=t
    for q,t in db.items():
        done.append([q.hex(),t,0])
    dump(BASE/'20short.json.gz',done)
if __name__=='__main__':test_all()
