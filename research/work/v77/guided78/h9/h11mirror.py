"""Use the full H10-F9 source to repair G9-H11 only for outstanding white replies."""
from inspect_donor import *
s=start('I8 G10 H10 F9');a=start('I8 G10 G9 H11')
need(mkey(s)==a,'source mismatch')
def partition(path,replies):
    parts={reflect(w):[]for w in replies if reflect(w)>=0}
    for h,t,tag in read(path):
        p=bytes.fromhex(h)
        q=p if t else p[:-1]
        if len(q)<8:continue
        for old in q[1::2]:
            if old in parts:parts[old].append([h,t,tag])
    paths={}
    for w,rows in parts.items():
        if not rows:continue
        rows.sort(key=lambda r:len(r[0]))
        f=BASE/('fromF9'+cell(w)+'.json.gz');dump(f,rows)
        paths[reflect(w)]=f
    return paths
def main(cells):
    if cells:replies=pos(' '.join(cells))
    else:
        snap=sorted(OUT.glob('coh*.json.gz'))[-1]
        replies=read(snap)['gaps'].get(a.hex(),[])
    if not replies:
        print('No listed gaps for this action.');return
    source=OUT/'xF9H10full.json.gz'
    paths=partition(source,replies);rows=[]
    for w in sorted(replies,key=lambda r:0 if r not in paths else paths[r].stat().st_size):
        q=a+bytes([w]);n='toH11'+cell(w);out=BASE/(n+'.json.gz')
        if w not in paths:print('missing source',seq(q),flush=True);continue
        if not out.exists():transplant(paths[w],n,q,siblings=True)
        if not out.exists():
            holes=read(BASE/(n+'-holes.json.gz'))
            if len(holes)<=6:
                repair_all(n,paths[w]);more=[n+'-secondary']if (BASE/(n+'-secondary.json.gz')).exists()else []
                tidy(n,more,True)
        if out.exists():
            h,t,_=read(out)[0];need(bytes.fromhex(h)==q,'wrong destination')
            rows.append([h,t,0]);dump(BASE/'h11ready.json.gz',rows)
            print('verified branch',seq(q),t[-1][:3],flush=True)
    print('verified',len(rows),'of',len(replies))
if __name__=='__main__':main(sys.argv[1:])
