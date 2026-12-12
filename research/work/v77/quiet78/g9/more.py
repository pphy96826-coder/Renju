from quiet78.g9.ranked import *
def tries(name,qs,bs,d=19,cap=820000,prep=2,mode=9):
 win,_=g.load()
 jobs=[]
 for q in qs:
  if colored(q)in win:continue
  for b in bs:
   if b in q or reply_mask(q+bytes((b,)))is None:continue
   jobs.append((q,d,cap,prep,1,mode,b,0))
 run(g.directory/('direct'+name+'.json.gz'),jobs)
if __name__=='__main__':
 tries('08',list(locked()),pos('H5 E8 D8 F6'),cap=720000)
