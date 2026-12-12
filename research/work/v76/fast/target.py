from follow import *
j=39066;w=cell('G6')
p=E[j][0]+bytes([w]);print(seq(p),flush=True)
def find(t):
 b,s,lim,budget,prep=t
 fn=prepare if prep else fast.search
 r=fn(p,lim,budget,b,s)
 z=[j,w,r.get('token'),dict(r['stats'],lock=b,budget=budget,limit=lim,strategy=s,prepare=prep)]
 if z[2]:write(HERE/('target%d_%d_%d_%d.json.gz'%(b,s,lim,prep)),z)
 return cells(b),bool(prep),s,lim,r['status'],z[3]['ticks']
if __name__=='__main__':
 tasks=[(cell(b),10,19,4500000,False)for b in ('G7','J7','H6','H9','F7','K7')]
 tasks +=[(cell(b),8,19,1800000,True) for b in ('E9','E8','G7','H9','I8','G9','J6','J7','H6')]
 tasks +=[(cell(b),8,19,2900000,False) for b in ('H5','H10','F7','K7','H9','G7','J7','H6')]
 with mp.get_context('fork').Pool(6) as pool:
  for z in pool.imap_unordered(find,tasks):print(*z,flush=True)
