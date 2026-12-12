from follow import *
from probe import choices
if __name__=='__main__':
 done=known(['trial','wave','speed','last']);qs=[]
 for j,w in holes():
    if j==39504 or (j,w)in done:continue
    q=E[j][0]+bytes([w]);cs=choices(q,4)
    if len(cs)==1 and j not in [39066,39080,39097]:qs.append((j,w,cs[0],19,2400000,8))
 with mp.get_context('fork').Pool(5) as pool:
  for j,w,b,lim,cap,s,r in pool.imap_unordered(work,qs):
   print(j,cells(w),b,lim,cap,s,r['status'],r['stats']['ticks'],flush=True)
   if r.get('token'):write(HERE/('defend-'+str(j)+'-'+cells(w)+'.json.gz'),[j,w,r['token'],dict(r['stats'],lock=b,strategy=s,limit=lim,budget=cap,prepare=True)])
 write(HERE/'extra4.json.gz',[read(f)for f in sorted(HERE.glob('defend-*.json.gz'))])
