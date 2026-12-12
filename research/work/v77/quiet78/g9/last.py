from quiet78.g9.more import *
def qa(s):return g.own(anchor+' '+s)
if __name__=='__main__':
 goals=['I11 I10 G8','K10 E9 H6','K10 H5 I10 I11 E8','J9 I10 G8','J9 E9 H6','E7 H5 I10 I11 H6','E9 F6 I10 I11 D9 C9 G5']
 for line,b in zip(goals,['H5','E8','H6','H5','E8','E6','D7']):g.ranks[qa(line).hex()]=[[pt(b),0,0,[]]]
 g.probe('06',list(map(qa,goals)),9,15,54000,21000)
 g.direct('10',[q for q in g.pending(['F7 '+anchor+' '+s for s in goals],2)],cap=540000,mode=11)
 acts=[qa('E9 '+b)for b in ['F6','E7','G6','G8','D8','E8','H5']]
 with mp.get_context('fork').Pool(4)as pool:
  opts={}
  for h,z in pool.imap_unordered(exam,[(a,19,180000,110000,2)for a in acts]):
   if not z:continue
   opts[h]=z;print('E9',cell(bytes.fromhex(h)[-1]),z['misses'],seq(holes(z)[:8]),flush=True)
  dump(g.directory/'opts07.json.gz',opts)
