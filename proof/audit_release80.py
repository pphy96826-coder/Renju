"""Audit target proof volumes in parallel and compare actual per-claim results."""
from pathlib import Path
import csv,os,json,sys,multiprocessing as mp
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'work/v77'))
from transfer78.verify import audit,need,point
def read(f):return json.loads((root/'results'/f).read_bytes())
def one(p):
    a=p.name.split('.')[0];receipt=read(a+'.verified.json')
    checked=audit(p,1)
    for k in ('sha256','claims','depths','roots','unused','absolute_bound'):
        need(receipt[k]==checked[k],a+' '+k)
    w,b=a.split('-')[1:];info=read(a+'.routes.json')
    need(checked['complete'] and checked['claims']==len(info['routes'])==len(checked['depths'])==222,'scope')
    for x,r in info['routes'].items():
        q=bytes.fromhex(r['q'])
        need(tuple(map(point,q))==('H8',w,b,x)and len(set(q))==4 and max(q)<225,'physical prefix')
        need(checked['depths'][q.hex()]==claims[w,b,x]==r['absolute_bound'] and not r['gaps'],'depth mismatch')
    return w,checked['claims'],checked['absolute_bound']
def run():
    global claims
    s=read('summary.json')
    with (root/'Targets-v80.csv').open(encoding='utf-8-sig')as f:
        table=list(csv.reader(f))[1:]
    claims={(w,b,x):int(d)for w,b,x,_,_,d,_ in table}
    need(len(claims)==len(table)==5994 and s['reviewed']==27 and s['complete'],'target scope')
    seen=set();total=0
    files=sorted((root/'results').glob('*.proof.json.gz'),key=lambda f:-f.stat().st_size)
    with mp.get_context('fork').Pool(min(27,int(os.environ.get('JOBS',4))))as pool:
        for w,n,d in pool.imap_unordered(one,files):
            need(w not in seen and n==s['roots'][w]['verified'] and d<=35,'duplicate or bad bound')
            seen.add(w);total+=n
            print(w,n,'/ 222',d,flush=True)
    need(len(seen)==27 and total==s['verified']==5994,'total')
    print('Verified',total,'of 5994')
if __name__=='__main__':run()
