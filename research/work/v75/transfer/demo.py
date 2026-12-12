from pathlib import Path
from .api import reduce,verify,from_v74,compile_proof,ref,prefix,ALL,ZONE
from .verify import replay,digest
import re,json,gzip,base64,time,hashlib,collections
HERE=Path(__file__).resolve().parent
OUTPUT=HERE.parents[2]/'outputs'
def load_html():
    blob=(OUTPUT/'Tree-v74.html').read_bytes()
    assert hashlib.sha256(blob).hexdigest()==json.loads((OUTPUT/'Viewer-v74.json').read_bytes())['html']
    return json.loads(gzip.decompress(base64.b64decode(re.search(rb"atob\('([^']+)'",blob)[1])))
def source(data,k):
    r=data['rows'][k];q=bytes.fromhex(r[4])
    proof=from_v74(data['rows'],data['strategies'],k,q)
    return q,proof
def measure(data,k):
    q,proof=source(data,k)
    p=q[:-1];t=time.perf_counter()
    result=reduce(p,proof)
    dt=time.perf_counter()-t
    token=result['token']
    assert token and q[-1] in result['covered']
    free=sorted(set(range(225))-set(p))
    t=time.perf_counter()
    direct,stat=replay(p,token['rows'],19,free)
    solo=time.perf_counter()-t
    assert result['covered']==direct
    verified=verify(p,token)
    assert verified['depths']==result['depths']
    print(k,p.hex(),dt,solo,len(direct),'/',len(free),proof['d'],len(token['rows']),result['stats'],stat,flush=True)
    return result
if __name__=='__main__':
    data=load_html()
    for x in data['short']:measure(data,int(x))
