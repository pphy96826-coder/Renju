from transplant import *
import verify77,hashlib
def readfull(file):
    out={}
    for c in ['F6','J7','G10']:
        q=start('J10 G8 I8 G7 '+c)
        out[c]=mask(q[::2]),mask(q[1::2]),[]
    t=time.monotonic();cnt=Counter()
    for batch in verify77.blocks(file,{},hashlib.sha256(),1024):
        for h,y,z in batch:
            p=bytes.fromhex(h)
            if p[:3]!=start(''):continue
            q=p if y else p[:-1]
            B,W=mask(q[::2]),mask(q[1::2])
            for c,(u,v,vals)in out.items():
                if B&u==u and W&v==v:vals.append([h,y,z]);cnt[c]+=1
    print('phys read',cnt,round(time.monotonic()-t,2),flush=True)
    for c,(_,_,rows)in out.items():
        if rows:
            rows.sort(key=lambda z:len(z[0]))
            dump(BASE/('full'+c+'.json.gz'),rows)
def go():
    for c,n in [('J7','J7'),('G10','G10'),('F6','K11')]:
        f=OUT/('x'+c+'full.json.gz')
        if not f.exists():continue
        q=start('G7 J10 I8 I10 '+n)
        transplant(f,'active'+n,q,pt('J7')if c=='G10'else None,False)
if __name__=='__main__':
    if len(sys.argv)>1:readfull(OUT/sys.argv[1])
    go()
