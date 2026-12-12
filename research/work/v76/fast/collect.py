from follow import *
from kill.api import verify
def collect():
 groups={}
 for log in ['last3.log']:
    if not (HERE/log).exists(): continue
    for line in (HERE/log).read_text().splitlines():
        if 'WIN' not in line:continue
        j,key,b,h,n,s,_,ticks=line.split()
        file=HERE/(j+'-'+key+'-'+b+'.json.gz')
        j,w,t=read(file);q=E[j][0]+bytes([w])
        verify(q,t,19)
        old=groups.get((j,w))
        if not old or int(ticks)<old[3]['ticks']:
            groups[j,w]=[j,w,t,dict(ticks=int(ticks),strategy=int(s),lock=int(b),limit=int(h),budget=int(n))]
 print(len(groups),[(j,cells(w),t['d'])for j,w,t,s in groups.values()])
 write(HERE/'extra2.json.gz',list(groups.values()))
if __name__=='__main__':collect()
