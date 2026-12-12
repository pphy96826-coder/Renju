from follow import *
from probe import danger,raw
from final3 import pairs
def test(row):
 j,w,b,y=row
 q=E[j][0]+bytes([cell(w),cell(b),y]);nodes,c=raw(q,19,80000,10)
 return j,w,b,cells(y),nodes[-1][1]if nodes else 0,c
if __name__=='__main__':
 jobs=[]
 for j,w,b in [pairs[i]for i in [0,1,2,5]]:
    p=E[j][0]+bytes([cell(w),cell(b)])
    jobs.extend((j,w,b,y)for y in danger(p)[:19])
 with mp.get_context('fork').Pool(4)as pool:
    for r in pool.imap_unordered(test,jobs):print(*r,flush=True)
