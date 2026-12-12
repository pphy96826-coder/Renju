from improve.f7d import *
from orient import reply_mask
def rankb():
 q=P+bytes([pt('I8')])
 for bs in ('E7','H7','I7','D7','F6','G8','H9','H6','F9'):
    b=pt(bs);m=reply_mask(q+bytes([b]))
    if m is None:continue
    ws=sorted(bits(m))if m.bit_count()<=3 else list(dict.fromkeys([*danger(q+bytes([b]))[:9],0,224]))
    for w in ws:yield q,b,w

def evalone(r):
 q,b,w=r
 u=q+bytes([b,w])
 t,c=query(u,19,75000,10)
 if t:return u.hex(),t,c
 if c>70000:
    t,x=query(u,19,260000,12);c+=x
 return u.hex(),t,c
if __name__=='__main__':
 out=[]
 with mp.get_context('fork').Pool(3)as pool:
    for h,t,c in pool.imap_unordered(evalone,rankb()):
        q=bytes.fromhex(h);out.append([h,t,c]);print(cell(q[-2]),cell(q[-1]),bool(t),c,flush=True)
 dump(BASE/'alternative.json.gz',out)
