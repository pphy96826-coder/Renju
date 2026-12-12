"""Extract first Black moves as ranking examples only; never propagate a proof."""
from pathlib import Path
import sys,gc
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from order import *
from reach import release as release74
def sample():
    data={}
    def offer(p,b,dist,name):
        if not 4<=len(p)<=24 or group(p)not in TAG or b in p:return
        key=(colored(p),b)
        row=[p.hex(),b,dist,name]
        if key not in data or name>data[key][-1]:data[key]=row
    # Archived width-8 reference decisions. Separate true two-sided decisions from leaves.
    f=release74();seen=set()
    def walk(q,i):
        if i in seen:return
        seen.add(i)
        node=f['rows'][i];k,b=node[:2]
        if k not in (0,5):
            if node[2]>=7:offer(q,b,node[2],1)
            return
        offer(q,b,35-len(q),2)
        if len(q)>=24:return
        for w,j in zip(node[3],node[4]):walk(q+bytes((b,w)),j)
    for root in f['roots']:
        if group(bytes(root['p']))in TAG:walk(bytes(root['p']),root['id'])
    print('archive',len(data),Counter(x[3]for x in data.values()),flush=True)
    del f;gc.collect()
    for nm in ('sweep','deep','paired','pilot'):
        p=HERE.parent/'v75/results'/(nm+'.json.gz')
        for item in read(p)['results']:
            for t in item[2]if nm!='pilot'else [item[2]]:
                if t and t['d']>=7:offer(bytes.fromhex(t['p']),t['b'],t['d'],3)
    print('v75',len(data),flush=True)
    for g in TAG:
        for h,t,_ in read(OUT/f'pass-{g}.json.gz'):
            if t:offer(bytes.fromhex(h),t[-1][0],t[-1][1],4)
    for nm in ('clean77','add77','end77','focus77','h1177','g1177'):
        for h,t,tag in read(OUT/(nm+'.json.gz'))['proofs']:
            if t:
                if t[-1][1]>=11:offer(bytes.fromhex(h),t[-1][0],t[-1][1],5)
            elif len(h)%4==2:
                a=bytes.fromhex(h)
                offer(a[:-1],a[-1],35-len(a)+1,6)
        print(nm,len(data),flush=True)
    print('total',len(data),Counter(x[3]for x in data.values()),Counter(len(h)//2 for h,b,d,g in data.values()))
    dump(D/'samples.json.gz',list(data.values()))
if __name__=='__main__':sample()
