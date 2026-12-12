from improve.f7 import *
from improve.family import merge
def trial_more(job):
 q,b=job
 if b in q:return None
 t,r=raw(q,19,2350000,42,b)
 return [q.hex(),t,r,0]
def recheck(row):
 h,t,s,k=row
 q=bytes.fromhex(h)
 if not t or not guard(q,t):return
 v=verify(q,token(q,t),19)
 return [h,t,s['ticks']]
def extra():
 return [(P+bytes([pt(w)]),pt(b)) for w,b in [('I12','F6'),('K9','F9'),('J12','F6'),('L10','F6'),('E6','F9'),('I5','F6'),('G10','F9'),('L5','F9')]]
if __name__=='__main__':
 r=read(BASE/'f7c.json.gz');wins={}
 with mp.get_context('fork').Pool(3)as pool:
    for z in pool.imap_unordered(recheck,r):
        if z:
            print(cell(bytes.fromhex(z[0])[-1]),cell(z[1][-1][0]),z[2],flush=True)
            if z[0]not in wins or wins[z[0]][2]>z[2]:wins[z[0]]=z
    dump(BASE/'patchg9.json.gz',list(wins.values()));merge()
    for row in pool.imap_unordered(trial_more,extra()):
        if not row:continue
        z=recheck(row);print(cell(bytes.fromhex(row[0])[-1]),bool(z),row[2]['ticks'],flush=True)
        if z:wins[z[0]]=z
 dump(BASE/'patchg9.json.gz',list(wins.values()));merge()
