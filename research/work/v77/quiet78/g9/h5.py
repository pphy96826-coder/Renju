from quiet78.g9.focus import *
g.ranks.update(report('rg9more'))
def collect(tag,opts,d=17,cap=95000,child=32000,prep=0):
 with mp.get_context('fork').Pool(4)as pool:
  out={}
  for h,z in pool.imap_unordered(exam,[(a,d,cap,child,prep)for a in opts]):
   if not z:continue
   out[h]=z;print('g',qkey(bytes.fromhex(h)),z['misses'],seq(holes(z)[:9]),z['cost'],flush=True)
  dump(g.directory/('opts'+tag+'.json.gz'),out)
if __name__=='__main__':
 qs=get16()
 collect('09',[q+pos('H5') for q in qs if cell(q[-1])!='E10'],17,155000,78000,0)
 jobs=[]
 for q in qs:
  b,r,*_=g.ranks[q.hex()][0]
  d=min(19,int(r[2:])if r.startswith('+M') else 19)
  jobs.append((q,d,750000,2,1,9,b,0))
 run(g.directory/'direct14.json.gz',jobs)
