from improve.f7 import *
def danger(p):
 B,W=mask(p[::2]),mask(p[1::2]);sc=Counter()
 for l,_ in LINES:
    b=(B&l).bit_count();w=(W&l).bit_count()
    if b*w or b+w<2:continue
    for v in bits(l&~(B|W)):sc[v]+=60 if w>=3 else 11 if w==2 else 4 if b>=3 else 1
 return sorted(bits(ALL&~(B|W)),key=lambda v:(-sc[v],v))
def sample(t):
 q,b,y=t
 p=q+bytes([b,y]);t,c=query(p,19,53000,10)
 return cell(q[-1]),cell(b),cell(y),t[-1][1]if t else 0,c
def items():
 for w in ('K13','I10','F5'):
    for k in ('F6','H6','G6','E9','F9','G8','E8','I8','J8'):
        q=P+bytes([pt(w)])
        b=pt(k)
        for y in danger(q+bytes([b]))[:6]+[0]:yield q,b,y
if __name__=='__main__':
 with mp.get_context('fork').Pool(3)as pool:
    for r in pool.imap_unordered(sample,items()):print(*r,flush=True)
