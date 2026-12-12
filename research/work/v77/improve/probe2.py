from improve.remaining import *
def jobs2():
    seen=set()
    for i,h,t,s,j,st in read(BASE/'remain1.json.gz'):
        if t or s['first']<0 or s['ticks']<50:continue
        q=bytes.fromhex(h);k=colored(q),s['first']
        if k in seen:continue
        seen.add(k)
        if s['cutoff']:yield i,q,s['first'],8,350000,0
        elif s['refute']>=0 and s['refute']<225:yield i,q,s['first'],40,135000,0
if __name__=='__main__':action(jobs2(),3,'remain2')
