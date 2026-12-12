from transfer78 import transfer as tr
from transfer78.verify import audit
from library79 import DATA,unresolved,key,name,pt
from snapshot78 import require,readfile
import json,gzip,sys,time,multiprocessing as mp
from collections import Counter
P=DATA/'plan80'
BASE=DATA/'checked79'
def load(path):return json.loads(gzip.decompress(path.read_bytes()))
def check(w):
    rows=doc['proofs'][w]
    q=[h for h in doc['claims']if bytes.fromhex(h)[1]==pt(w)]
    stem='patch'+tag+'-'+w
    f=P/(stem+'.json.gz')
    tr.write(f,dict(format=tr.PROFILE,roots=[q[0][:6]],claims=q,proofs=rows))
    result=audit(f)
    require(result['depths'].keys()==set(q)and not result['unused'],'incomplete')
    tr.write(P/(stem+'.json'),result)
    return w,len(q),len(rows),max(result['depths'].values())
def run(t):
    global doc,tag
    tag=t
    doc=load(P/('draft'+tag+'.json.gz'))
    missing=unresolved(BASE)
    require(set(doc['claims'])<={q.hex()for q in missing},'baseline')
    require(set(doc['proofs'])=={name(bytes.fromhex(h)[1])for h in doc['claims']},'missing group')
    with mp.get_context('fork').Pool(24)as pool:
        ans=list(pool.imap_unordered(check,sorted(doc['proofs'],key=lambda w:-len(doc['proofs'][w])))
        )
    require(sum(r[1]for r in ans)==len(set(doc['claims']))==len(doc['claims']),'missing audit')
    print('ACCEPT',tag,sum(r[1]for r in ans),sum(r[2]for r in ans),max(r[3]for r in ans),flush=True)
    tr.write(P/('receipt'+tag+'.json'),dict(claims=doc['claims'],tally=ans))
if __name__=='__main__':run(sys.argv[1])
