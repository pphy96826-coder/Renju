"""Try all in-zone responses after a mandatory block. Independent of the partial native order."""
from force52 import *
def run():
    f=search52();grow(f);q=P12;b=moves('J11')[0];a=q+bytes([b])
    with tempfile.TemporaryDirectory(dir=HOME52) as td:
        u=Local8(td);u.counts=Counter()
        try:
            legal=[w for w in check_action(u.r,q,b) if V.in_area(w,a)]
            require(len(legal)==142 and rt(a) not in f.rank,'unexpected prior')
            lines=[];missing=[]
            for w in legal:
                p=a+bytes([w]);t=u.direct(p)
                if t:lines.append(u.issue(p,t))
                else:missing.append(p)
            print('FULL CHECK',len(lines),len(missing),seq([p[-1] for p in missing]),flush=True)
            blob=gzip.compress(js(lines).encode(),compresslevel=4,mtime=0)
            (HOME52/'all-lines.json.gz').write_bytes(blob)
            atomic(HOME52/'all.json',dict(profile=ident8(),base=BASE,a=a.hex(),legal=legal,missing=[p.hex() for p in missing],hash=sha(blob).hex()))
        finally:u.close()
    if missing and len(missing)<=18:
        guide50.library=Rich(f.trees);runbatch(f,str(HOME52/'all-hard'),missing,25,4600,6,True)
if __name__=='__main__':run()

