"""Build a closed E11 policy independent of v75 status flags."""
from rules76 import *
import gc
gc.disable()
def assemble():
    doc=read(OUT/'cert.json.gz')
    proofs=doc['proofs']
    for path in sorted(OUT.glob('patch[2-9].json.gz')):
        for h,t,*x in read(path):
            if t:proofs.append([h,t,path.stem])
    seen={key(bytes.fromhex(h) if t else bytes.fromhex(h)[:-1])for h,t,_ in proofs}
    need(len(seen)==len(proofs),'duplicate')
    PRIOR.clear()
    targets={bytes.fromhex(h)for h,t,_ in proofs if not t}|{p for p,m in E.values()}
    left=set()
    for p in targets:
        for w in bits(required(p)):
            q=p+bytes([w])
            if key(q)not in seen:left.add(q)
    print('standalone',len(proofs),'targets',len(targets),'unmet',len(left))
    for q in sorted(left):print(seq(q))
    if not left:write(OUT/'proof76.json.gz',doc)
if __name__=='__main__':assemble()
