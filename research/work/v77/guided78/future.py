"""Compare suggested Black actions with later, independently selected live77 actions."""
from model import *
from guided78 import reorder
def run():
    hints=read(D/'hints.json.gz');d=report('s22');tips=set(d['frontier'])
    d23=report('s23')
    live=report('live77');ref=Counter();selected=Counter()
    gaps=defaultdict(dict)
    for h,w in d23['gaps'].items():
        a=bytes.fromhex(h)
        if h[:-2]in tips:gaps[h[:-2]][a[-1]]=len(w)
    for h,t,tag in live['proofs']:
        if t or h[:-2]not in hints:continue
        gaps[h[:-2]][bytes.fromhex(h)[-1]]=0
    rows=[]
    for h,z in gaps.items():
        if h not in tips:continue
        q=bytes.fromhex(h);b=gate(q,10)[:10]
        valid=[a for a in b if a in z]
        if len(valid)<2:continue
        r=reorder(q,valid)
        m=min(z[j]for j in valid)
        if all(z[j]==m for j in valid):continue
        for k,opts in [('gate',valid),('guided',r)]:
            ref['all']+=int(k=='gate')
            ref[k+'_near1']+=int(z[opts[0]]==m)
            ref[k+'_near3']+=int(min(z[j]for j in opts[:3])==m)
            ref[k+'_gaps']+=z[opts[0]]
            if m==0:
                selected['all']+=int(k=='gate')
                selected[k+'_top1']+=int(z[opts[0]]==0)
                selected[k+'_top3']+=int(min(z[j]for j in opts[:3])==0)
        rows.append(dict(q=seq(q),costs={cell(j):z[j]for j in valid},gate=seq(valid),learned=seq(r)))
    dump(D/'late.json',dict(measured=ref,denominator=selected));dump(D/'late_examples.json.gz',rows)
    print(ref,selected)
if __name__=='__main__':run()
