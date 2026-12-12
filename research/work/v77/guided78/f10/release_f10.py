from target import *
from fastverify78.run import audit
import prune
def submit(line,name,books):
    q=p(line);actions=[q];evidence={}
    for nm in books:
        for h,t,*_ in read(D/(nm+'.json.gz')):
            if t:
                a=bytes.fromhex(h)
                if not a.startswith(q):continue
                if t=='action':actions.append(a)
                else:evidence[a]=t
    proofs=[[a.hex(),None,'f10-local']for a in actions]
    proofs+=[[a.hex(),t,'f10-local']for a,t in evidence.items()]
    doc=dict(format='seven-v77',roots=[ROOTS[g].hex()for g in TAG],claims=[q[:-1].hex()],proofs=proofs)
    draft=D/(name+'-draft.json.gz')
    dump(draft,cut(doc))
    dest=D/(name+'-cert.json.gz')
    prune.run(draft,dest)
    audited=audit(3,dest,D/(name+'-audit.json'))
    print('AUDIT',audited['depths'],audited['decisions'],audited['tactical']['nodes'])
if __name__=='__main__':submit(sys.argv[1],sys.argv[2],sys.argv[3:])
