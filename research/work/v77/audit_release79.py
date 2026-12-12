"""Replay every target after unpacking, compare every opening and claimed depth."""
from pathlib import Path
import csv,os,json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'work/v77'))
from transfer78.verify import audit,need,point
def read(f):return json.loads((root/'results'/f).read_bytes())
def run():
    s=read('summary.json')
    with (root/'Targets-v78.csv').open(encoding='utf-8-sig')as f:
        table=list(csv.reader(f))[1:]
    claims={(w,b,x):int(d)if d else None for w,b,x,_,z,d,_ in table}
    need(len(claims)==len(table)==5994 and s['reviewed']==27,'target scope')
    seen=set();total=0
    for p in sorted((root/'results').glob('*.proof.json.gz')):
        a=p.name.split('.')[0]
        receipt=read(a+'.verified.json')
        checked=audit(p,int(os.environ.get('JOBS',4)))
        for k in ('sha256','claims','depths','roots','unused','absolute_bound'):
            need(receipt[k]==checked[k],a+' '+k)
        w,b=a.split('-')[1:];info=read(a+'.routes.json')
        need(w not in seen and len(info['routes'])==222 and len(checked['depths'])==s['roots'][w]['verified'],'scope')
        seen.add(w)
        for x,r in info['routes'].items():
            q=bytes.fromhex(r['q'])
            need(tuple(map(point,q))==('H8',w,b,x)and len(set(q))==4 and max(q)<225,'physical prefix')
            need(checked['depths'].get(q.hex())==claims[w,b,x]==r['absolute_bound'],'depth mismatch')
            need(bool(r['gaps'])==(claims[w,b,x]is None),'pending')
        total+=checked['claims']
        print(w,checked['claims'],'/ 222',flush=True)
    need(len(seen)==27 and total==s['verified'],'total')
    print('Verified',total,'of 5994')
if __name__=='__main__':run()
