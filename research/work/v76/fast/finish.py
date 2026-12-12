from follow import *
from probe import danger
P=E[39476][0]+bytes([cell('C11')])
def handle(t):
 b,y=t
 p=P+bytes([cell(b),y])
 if b=='G11' and cells(y) in ('B11','D11'):
    lock=cell('B11'if cells(y)=='D11'else'D11')
    r=prepare(p,19,4000000,lock,8)
    return [b,y,r.get('token'),dict(r['stats'],lock=lock,strategy=8,prepare=True,limit=19,budget=4000000)]
 for budget,strat in ((80000,10),(400000,12),(1500000,14)):
    r=fast.search(p,19,budget,strategy=strat)
    if r['status']=='WIN':break
 return [b,y,r.get('token'),dict(r['stats'],strategy=strat,limit=19,budget=budget)]
if __name__=='__main__':
 b='G11'
 ys=danger(P+bytes([cell(b)]))
 rows=[]
 with mp.get_context('fork').Pool(5)as pool:
    for row in pool.imap_unordered(handle,[(b,y)for y in ys]):
        rows.append(row)
        if len(rows)%30==0 or not row[2]:print(len(rows),cells(row[1]),bool(row[2]),flush=True)
 rows.sort()
 print(len(rows),[cells(w)for b,w,t,s in rows if not t],flush=True)
 write(HERE/'finish.json.gz',[[w,t,s]for b,w,t,s in rows])
